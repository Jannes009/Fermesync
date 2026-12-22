from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps
import logging
import os
from flask import abort, current_app, render_template, request, jsonify, url_for
from flask_login import current_user
from Core.auth import create_db_connection, close_db_connection
from Core.block_season_rules import block_season_availability_sql
from Core.sdk_connection import EvolutionConnection
from Instance.local_settings import UDF_SalesLinesId

from Market.routes import market_bp
import pyodbc as odbc
import System
from System import DateTime as NetDateTime
import Pastel.Evolution as Evo
from Instance.local_settings import EVOLUTION_MARKET_COMMISSION_ITEM_ID, EVOLUTION_AGENT_COMMISSION_ITEM_ID, EVOLUTION_OTHER_COST_ITEM_ID

logger = logging.getLogger(__name__)


def _market_access_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.has_feature("MARKET"):
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@market_bp.route('/create_sales_order')
@_market_access_required
def invoice_page():
    return render_template('Invoice page/create_sales_order.html')

def get_delivery_note_details(note_number):
    conn = create_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        HEA.DelNoteNo,
        AGENT.Name AS AgentName,
        PROD.ProductDescription,
        PRJ.ProjectName AS BlockSeasonName,
        SALLIN.SalesQty,
        SALLIN.SalesPrice,
        SALLIN.DiscountPercent,
        SALLIN.DiscountAmnt,
        SALLIN.SalesAmnt,
        LIN.DelLineIndex,
        LIN.DelLineStockId,
        HEA.DeliClientId,
        SALLIN.SalesLineIndex,
        SALLIN.SalesDate,
        SALLIN.SalesOrderNo,
        SALLIN.SalesInvNumber,
        AGENT.iDefTaxTypeID
    FROM [mkt].DeliveryNoteHeader HEA
    JOIN [mkt]._uvMarketAgent AGENT
        ON AGENT.DCLink = HEA.DeliClientId
    JOIN [mkt].DeliveryNoteLines LIN
        ON LIN.DelHeaderId = HEA.DelIndex
    JOIN [mkt]._uvMarketStockItem PROD
        ON PROD.StockLink = LIN.DelLineStockId
    LEFT JOIN [agr].[BlockSeasons] BS
        ON BS.IdBlockSeason = LIN.DelLineBlockSeasonId
    LEFT JOIN [cmn]._uvProject PRJ
        ON PRJ.ProjectLink = BS.BSProjectId
    LEFT JOIN [mkt].SalesLines SALLIN
        ON SALLIN.SalesDelLineId = LIN.DelLineIndex
    WHERE HEA.DelNoteNo = ?
    """, (note_number,))
    rows = cursor.fetchall()

    if not rows:
        close_db_connection(conn, cursor)
        return None

    # Header info from first row
    del_note_no = rows[0][0]
    agent_name = rows[0][1]
    del_client_id = rows[0][11]

    # Commissions
    cursor.execute("""
        SELECT MarketComm, AgentComm
        FROM [mkt]._uvMarketAgent
        WHERE DCLink = ?
    """, (del_client_id,))
    commissions = cursor.fetchone() or (0, 0)
    market_comm, agent_comm = commissions

    result = {
        "note_number": del_note_no,
        "market_id": agent_name,
        "production_units": list({r[3] for r in rows if r[3]}),  # ProjectName
        "market_comm": market_comm,
        "agent_comm": agent_comm,
        "iDefTaxTypeID": int(rows[0][16]) if rows[0][16] is not None else None,
        "lines": []
    }

    # Group by delivery line
    lines_dict = {}
    for row in rows:
        product_desc = row[2]
        prod_unit = row[3]
        qty = row[4]
        price = row[5]
        discount = row[6]
        discount_amount = row[7]
        amount = row[8]
        line_id = row[9]
        stock_id = row[10]
        sales_line_id = row[12]
        sales_date = row[13]
        sales_order_no = row[14]
        sales_inv_no = row[15]

        if line_id not in lines_dict:
            lines_dict[line_id] = {
                "line_id": line_id,
                "stock": product_desc,
                "prod_unit": prod_unit,
                "sales_lines": []
            }

        if qty is not None:
            lines_dict[line_id]["sales_lines"].append({
                "sales_line_id": sales_line_id,
                "date": sales_date,
                "quantity": qty,
                "price": price,
                "discount": discount,
                "discount_amount": discount_amount,
                "amount": amount,
                "sales_order_no": sales_order_no,
                "sales_inv_no": sales_inv_no,
                "assigned": sales_order_no is not None
            })

    result["lines"] = list(lines_dict.values())

    close_db_connection(conn, cursor)
    return result



@market_bp.route('/get_delivery_note_lines', methods=['POST'])
@_market_access_required
def get_delivery_note_lines():
    # Get the delivery note number from the POST request
    data = request.get_json()  # For handling JSON data
    note_number = data.get('note_number')

    # Fetch delivery note details and associated lines
    delivery_note_details = get_delivery_note_details(note_number)

    if delivery_note_details is None:
        return "No delivery header found with that number", 400
    elif isinstance(delivery_note_details, tuple) and delivery_note_details[1] == 310:
        return jsonify(delivery_note_details[0]), 310
    else:
        return jsonify(delivery_note_details)

    

def _decimal_text(value):
    if value is None:
        return None
    try:
        return str(Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)


def _quantity_text(value):
    return format(Decimal(str(value)), 'f') if value is not None else None


def _sales_date_sort_key(value):
    return (value is None or value == '', str(value or ''))


def _money(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise InvalidOperation
        return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError('A sales line contains an invalid monetary value.') from exc


def _evolution_discount_amount(value, line_id):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f'Sales line {line_id} has an invalid discount amount.') from exc
    if not amount.is_finite() or amount < 0:
        logger.error(
            'Refusing negative or invalid Evolution discount for SalesLineIndex %s: %s',
            line_id,
            value,
        )
        raise ValueError(f'Sales line {line_id} has a negative or invalid discount amount.')
    return 0.0 if amount.is_zero() else float(amount)


def _validate_sales_line_amounts(row):
    line_id = row.SalesLineIndex

    def decimal_field(name, default=None):
        value = getattr(row, name, None)
        if value is None:
            if default is not None:
                return default
            raise ValueError(f'Sales line {line_id} is missing {name}.')
        try:
            result = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError(f'Sales line {line_id} has invalid {name}.') from exc
        if not result.is_finite():
            raise ValueError(f'Sales line {line_id} has invalid {name}.')
        return result

    quantity = decimal_field('SalesQty')
    unit_price = decimal_field('SalesPrice')
    sales_amount = decimal_field('SalesAmnt')
    discount_percent = decimal_field('DiscountPercent', Decimal('0'))
    discount_amount = decimal_field('DiscountAmnt', Decimal('0'))
    negative_quantity = quantity < 0
    if discount_percent.is_zero():
        discount_percent = Decimal('0')
    elif discount_percent < 0:
        if negative_quantity:
            discount_percent = abs(discount_percent)
        else:
            raise ValueError(f'Sales line {line_id} has a negative source discount percentage.')
    if discount_amount.is_zero():
        discount_amount = Decimal('0')
    elif discount_amount < 0:
        if negative_quantity:
            discount_amount = abs(discount_amount)
        else:
            raise ValueError(f'Sales line {line_id} has a negative source discount amount.')
    if discount_percent > Decimal('100'):
        raise ValueError(f'Sales line {line_id} has a discount percentage greater than 100.')

    stored_gross = getattr(row, 'GrossSalesAmnt', None)
    gross_amount = unit_price * quantity if stored_gross is None else decimal_field('GrossSalesAmnt')
    if _money(unit_price * quantity) != _money(gross_amount):
        raise ValueError(f'Sales line {line_id} gross amount does not match unit price times quantity.')

    discount_base = abs(gross_amount) if negative_quantity else gross_amount
    expected_discount = _money(discount_base * discount_percent / Decimal('100'))
    if expected_discount != _money(discount_amount):
        raise ValueError(f'Sales line {line_id} discount amount does not match its discount percentage.')
    if negative_quantity and (gross_amount > 0 or sales_amount > 0):
        raise ValueError(f'Sales line {line_id} has inconsistent negative-quantity amounts.')
    expected_sales_amount = (
        gross_amount + discount_amount
        if negative_quantity
        else gross_amount - discount_amount
    )
    if _money(expected_sales_amount) != _money(sales_amount):
        raise ValueError(f'Sales line {line_id} discounted amount does not match SalesAmnt.')
    if negative_quantity:
        unit_price = sales_amount / quantity
        if unit_price < 0:
            raise ValueError(f'Sales line {line_id} has an invalid net unit price for a negative quantity.')

    return {
        'quantity': quantity,
        'unit_price': unit_price,
        'gross_amount': gross_amount,
        'discount_percent': discount_percent,
        'discount_amount': discount_amount,
        'sales_amount': sales_amount,
        'apply_discount': quantity > 0,
    }


def _sum_line_values(lines, key, absolute=False):
    if not lines:
        return Decimal('0.00')
    values = [line.get(key) for line in lines]
    if any(value is None for value in values):
        return None
    if absolute:
        values = [abs(value) for value in values]
    return sum(values, Decimal('0')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _decimal_difference(left, right):
    if left is None or right is None:
        return None
    return (left - right).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _get_saved_sales_order_preview(cursor, order_number):
    if not order_number:
        raise ValueError('A Sales Order number is required.')
    cursor.execute("""
        SELECT O.AutoIndex, O.OrderNum, O.Description, O.InvDate, O.InvNumber,
               O.OrdTotExcl, O.OrdTotIncl, O.SupplierName, O.cDescription,
               O.iStockCodeID, O.fQuantity, O.fUnitPriceExcl, O.fUnitPriceIncl,
               O.DiscountPercentage, O.iLineID, O.fQuantityLineTotIncl,
               O.fQuantityLineTotExcl, O.uiIDSOrdTxSTSalesLineId, H.DelNoteNo,
               O.ProjectId, O.ProjectName, S.SalesDate
        FROM [stk]._uvSalesOrders O
        LEFT JOIN [mkt].SalesLines S
            ON S.SalesLineIndex = O.uiIDSOrdTxSTSalesLineId
        LEFT JOIN [mkt].DeliveryNoteLines L
            ON L.DelLineIndex = S.SalesDelLineId
        LEFT JOIN [mkt].DeliveryNoteHeader H
            ON H.DelIndex = L.DelHeaderId
        WHERE O.OrderNum = ?
        ORDER BY O.iLineID
    """, (str(order_number),))
    rows = cursor.fetchall()
    if not rows:
        return None

    cost_categories = {
        int(EVOLUTION_AGENT_COMMISSION_ITEM_ID): ('agent_commission', 'Agent commission'),
        int(EVOLUTION_MARKET_COMMISSION_ITEM_ID): ('market_commission', 'Market commission'),
        int(EVOLUTION_OTHER_COST_ITEM_ID): ('other_costs', 'Other costs'),
    }
    all_lines = []
    sales_lines = []
    deduction_lines = {key: [] for key, _ in cost_categories.values()}
    unclassified_lines = []
    delivery_notes = set()
    for row in rows:
        quantity = Decimal(str(row.fQuantity)) if row.fQuantity is not None else None
        unit_exclusive = Decimal(str(row.fUnitPriceExcl)) if row.fUnitPriceExcl is not None else None
        unit_inclusive = Decimal(str(row.fUnitPriceIncl)) if row.fUnitPriceIncl is not None else None
        exclusive = Decimal(str(row.fQuantityLineTotExcl)) if row.fQuantityLineTotExcl is not None else None
        inclusive = Decimal(str(row.fQuantityLineTotIncl)) if row.fQuantityLineTotIncl is not None else None
        vat_amount = inclusive - exclusive if inclusive is not None and exclusive is not None else None
        gross_exclusive = quantity * unit_exclusive if quantity is not None and unit_exclusive is not None else None
        discount_amount = (
            abs(_money(gross_exclusive - exclusive))
            if gross_exclusive is not None and exclusive is not None
            else None
        )
        tax_rate = None
        if unit_exclusive not in (None, Decimal('0')) and unit_inclusive is not None:
            tax_rate = ((unit_inclusive / unit_exclusive - 1) * Decimal('100')).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )

        try:
            item_id = int(row.iStockCodeID) if row.iStockCodeID is not None else None
            sales_line_id = int(row.uiIDSOrdTxSTSalesLineId) if row.uiIDSOrdTxSTSalesLineId else None
        except (TypeError, ValueError):
            item_id = None
            sales_line_id = None

        if sales_line_id is not None and sales_line_id > 0:
            category = 'sales'
        elif item_id in cost_categories:
            category = cost_categories[item_id][0]
        else:
            category = 'unclassified'

        line = {
            'description': str(row.cDescription or ''),
            'project': str(
                getattr(row, 'ProjectName', None)
                or getattr(row, 'ProjectId', None)
                or ''
            ),
            'quantity': _quantity_text(quantity),
            'unit_selling_price': _decimal_text(unit_exclusive),
            'discount_amount': _decimal_text(discount_amount),
            'discount_percentage': _decimal_text(row.DiscountPercentage),
            'tax_type': '',
            'tax_rate': _decimal_text(tax_rate),
            'exclusive_amount': _decimal_text(exclusive),
            'vat_amount': _decimal_text(vat_amount),
            'inclusive_amount': _decimal_text(inclusive),
            'presentation_exclusive_amount': _decimal_text(abs(exclusive)) if exclusive is not None else None,
            'presentation_vat_amount': _decimal_text(abs(vat_amount)) if vat_amount is not None else None,
            'presentation_inclusive_amount': _decimal_text(abs(inclusive)) if inclusive is not None else None,
            'item_id': item_id,
            'sales_line_id': sales_line_id,
            'sale_date': str(getattr(row, 'SalesDate', None) or '')[:10],
            'category': category,
        }
        all_lines.append({
            **line,
            'exclusive_value': exclusive,
            'vat_value': vat_amount,
            'inclusive_value': inclusive,
            'quantity_value': quantity,
        })
        if row.DelNoteNo:
            delivery_notes.add(str(row.DelNoteNo))
        if category == 'sales':
            sales_lines.append(line)
        elif category in deduction_lines:
            deduction_lines[category].append(line)
        else:
            logger.warning(
                'Unclassified line in Evolution Sales Order %s: line=%s item=%s sales_line=%s description=%s',
                order_number, row.iLineID, item_id, sales_line_id, row.cDescription
            )
            unclassified_lines.append(line)

    sales_lines.sort(key=lambda line: (
        str(line['description']).casefold(),
        _sales_date_sort_key(line['sale_date']),
        line['item_id'] if line['item_id'] is not None else -1,
    ))

    raw_sales_lines = [row for row in all_lines if row['category'] == 'sales']
    sales_exclusive = _sum_line_values(raw_sales_lines, 'exclusive_value')
    sales_vat = _sum_line_values(raw_sales_lines, 'vat_value')
    sales_inclusive = _sum_line_values(raw_sales_lines, 'inclusive_value')
    sales_quantity_values = [row['quantity_value'] for row in raw_sales_lines]
    sales_quantity = (
        sum(sales_quantity_values, Decimal('0'))
        if all(value is not None for value in sales_quantity_values)
        else None
    )
    sales = {
        'lines': sales_lines,
        'transaction_count': len(sales_lines),
        'quantity': _quantity_text(sales_quantity),
        'excluding_vat': _decimal_text(sales_exclusive),
        'vat': _decimal_text(sales_vat),
        'including_vat': _decimal_text(sales_inclusive),
    }

    deduction_labels = {
        'agent_commission': 'Agent commission',
        'market_commission': 'Market commission',
        'other_costs': 'Other costs',
    }
    deductions = {}
    for key, lines in deduction_lines.items():
        category_lines = [row for row in all_lines if row['category'] == key]
        deductions[key] = {
            'label': deduction_labels[key],
            'lines': lines,
            'excluding_vat': _decimal_text(_sum_line_values(category_lines, 'exclusive_value', absolute=True)),
            'vat': _decimal_text(_sum_line_values(category_lines, 'vat_value', absolute=True)),
            'including_vat': _decimal_text(_sum_line_values(category_lines, 'inclusive_value', absolute=True)),
            'signed_excluding_vat': _decimal_text(_sum_line_values(category_lines, 'exclusive_value')),
            'signed_vat': _decimal_text(_sum_line_values(category_lines, 'vat_value')),
            'signed_including_vat': _decimal_text(_sum_line_values(category_lines, 'inclusive_value')),
        }
    for total_key, line_key in (
        ('total_excluding_vat', 'excluding_vat'),
        ('total_vat', 'vat'),
        ('total_including_vat', 'including_vat'),
    ):
        totals = [deductions[key][line_key] for key in deduction_lines]
        deductions[total_key] = (
            _decimal_text(sum((Decimal(value) for value in totals), Decimal('0')))
            if all(value is not None for value in totals)
            else None
        )
    signed_inclusive_totals = [
        deductions[key]['signed_including_vat']
        for key in deduction_lines
    ]
    deductions['total_signed_including_vat'] = (
        _decimal_text(sum((Decimal(value) for value in signed_inclusive_totals), Decimal('0')))
        if all(value is not None for value in signed_inclusive_totals)
        else None
    )

    raw_unclassified_lines = [row for row in all_lines if row['category'] == 'unclassified']
    unclassified_lines_totals = {
        'excluding_vat': _sum_line_values(raw_unclassified_lines, 'exclusive_value'),
        'vat': _sum_line_values(raw_unclassified_lines, 'vat_value'),
        'including_vat': _sum_line_values(raw_unclassified_lines, 'inclusive_value'),
    }
    unclassified = {
        'lines': unclassified_lines,
        **{key: _decimal_text(value) for key, value in unclassified_lines_totals.items()},
    }

    total_excluding_vat = Decimal(str(rows[0].OrdTotExcl)) if rows[0].OrdTotExcl is not None else None
    total_including_vat = Decimal(str(rows[0].OrdTotIncl)) if rows[0].OrdTotIncl is not None else None
    vat_total = total_including_vat - total_excluding_vat if total_including_vat is not None and total_excluding_vat is not None else None
    line_exclusive = _sum_line_values(all_lines, 'exclusive_value')
    line_vat = _sum_line_values(all_lines, 'vat_value')
    line_inclusive = _sum_line_values(all_lines, 'inclusive_value')

    cursor.execute("""
        SELECT COUNT(*) AS LinkedLines,
               SUM(CASE WHEN NULLIF(LTRIM(RTRIM(SalesInvNumber)), '') IS NOT NULL THEN 1 ELSE 0 END) AS InvoicedLines,
               COUNT(DISTINCT NULLIF(LTRIM(RTRIM(SalesInvNumber)), '')) AS InvoiceNumbers,
               MIN(NULLIF(LTRIM(RTRIM(SalesInvNumber)), '')) AS InvoiceNumber
        FROM [mkt].SalesLines
        WHERE SalesOrderNo = ?
    """, (str(order_number),))
    completion_row = cursor.fetchone()
    linked_line_count = int(completion_row[0] or 0) if completion_row else 0
    invoiced_line_count = int(completion_row[1] or 0) if completion_row else 0
    invoice_number_count = int(completion_row[2] or 0) if completion_row else 0
    line_invoice_number = str(completion_row[3]).strip() if completion_row and completion_row[3] else None
    header_invoice_number = str(rows[0].InvNumber).strip() if rows[0].InvNumber else None
    if invoice_number_count > 1 or (
        header_invoice_number and line_invoice_number and header_invoice_number != line_invoice_number
    ):
        completion_status = 'inconsistent'
    elif (linked_line_count > 0 and invoiced_line_count == linked_line_count) or header_invoice_number:
        completion_status = 'completed'
    elif invoiced_line_count:
        completion_status = 'partial'
    elif linked_line_count:
        completion_status = 'pending'
    else:
        completion_status = 'no_linked_lines'

    nett_amount = (
        sales_exclusive + Decimal(deductions['total_signed_including_vat'])
        if raw_sales_lines
        and sales_exclusive is not None
        and deductions['total_signed_including_vat'] is not None
        else None
    )
    return {
        'order': {
            'order_number': str(rows[0].OrderNum or ''),
            'long_id': str(rows[0].AutoIndex or ''),
            'external_order_number': str(rows[0].Description or ''),
            'customer': str(rows[0].SupplierName or ''),
            'order_date': str(rows[0].InvDate or ''),
            'description': str(rows[0].Description or ''),
            'delivery_note': ', '.join(sorted(delivery_notes)),
            'invoice_number': header_invoice_number or line_invoice_number,
            'totals': {
                'excluding_vat': _decimal_text(total_excluding_vat),
                'vat': _decimal_text(vat_total),
                'including_vat': _decimal_text(total_including_vat),
            },
        },
        'sales': sales,
        'deductions': deductions,
        'unclassified': unclassified,
        'reconciliation': {
            'line_totals': {
                'excluding_vat': _decimal_text(line_exclusive),
                'vat': _decimal_text(line_vat),
                'including_vat': _decimal_text(line_inclusive),
            },
            'header_differences': {
                'excluding_vat': _decimal_text(_decimal_difference(line_exclusive, total_excluding_vat)),
                'vat': _decimal_text(_decimal_difference(line_vat, vat_total)),
                'including_vat': _decimal_text(_decimal_difference(line_inclusive, total_including_vat)),
            },
        },
        'nett_amount': _decimal_text(nett_amount),
        'completion': {
            'status': completion_status,
            'invoice_number': header_invoice_number or line_invoice_number,
            'linked_line_count': linked_line_count,
            'invoiced_line_count': invoiced_line_count,
        },
    }



def _allocate_amount_by_project(amount, project_amounts):
    amount = amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if amount == 0:
        return []
    if not project_amounts or any(project_id is None or sales_amount <= 0 for project_id, sales_amount in project_amounts.items()):
        raise ValueError('Selected sales lines must have positive amounts and a project to allocate costs.')

    total_sales = sum(project_amounts.values(), Decimal('0'))
    sign = -1 if amount < 0 else 1
    total_cents = int(abs(amount) * 100)
    shares = []
    allocated_cents = 0
    for project_id, sales_amount in project_amounts.items():
        exact_cents = Decimal(total_cents) * sales_amount / total_sales
        cents = int(exact_cents)
        shares.append([project_id, cents, exact_cents - cents])
        allocated_cents += cents

    remaining_cents = total_cents - allocated_cents
    shares.sort(key=lambda share: (-share[2], share[0]))
    for index in range(remaining_cents):
        shares[index][1] += 1

    return [
        (project_id, Decimal(cents * sign) / Decimal('100'))
        for project_id, cents, _ in sorted(shares, key=lambda share: share[0])
        if cents
    ]


def _evolution_cost_line_values(amount):
    return (1.0 if amount < 0 else -1.0, float(abs(amount)))


@market_bp.route('/submit_invoice', methods=['POST'])
@_market_access_required
def submit_invoice():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({'success': False, 'error': 'Invoice data must be a JSON object.'}), 400

    invoice_date = str(data.get('InvoiceDate') or '')[:10]
    invoice_no = str(data.get('InvoiceNo') or '').strip()
    delivery_note_no = str(data.get('InvoiceDelNoteNo') or '').strip()
    selected = data.get('tickedLines')
    if not invoice_date or not invoice_no or not delivery_note_no:
        return jsonify({'success': False, 'error': 'Invoice date, number and delivery note are required.'}), 400
    if not isinstance(selected, list) or not selected:
        return jsonify({'success': False, 'error': 'Select at least one sales line.'}), 400

    try:
        parsed_date = datetime.strptime(invoice_date, '%Y-%m-%d').date()
        sales_line_ids = [int(line['salesLineId']) for line in selected]
    except (KeyError, TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Invoice date or sales line data is invalid.'}), 400
    if len(set(sales_line_ids)) != len(sales_line_ids):
        return jsonify({'success': False, 'error': 'Duplicate sales lines were submitted.'}), 400

    external_order_no = f"{delivery_note_no}-{invoice_no}"
    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        placeholders = ','.join('?' for _ in sales_line_ids)
        cursor.execute(f"""
            SELECT S.SalesLineIndex, S.SalesDelLineId, S.SalesQty, S.SalesPrice,
                   S.DiscountPercent, S.SalesAmnt, S.GrossSalesAmnt, S.DiscountAmnt,
                   S.SalesOrderNo, S.SalesStockId,
                   H.DelIndex, H.DeliClientId,
                   L.DelLineBlockSeasonId, L.DelLineIndex,
                   PRJ.ProjectLink AS DelFarmId
            FROM [mkt].SalesLines S
            JOIN [mkt].DeliveryNoteLines L ON L.DelLineIndex = S.SalesDelLineId
            JOIN [mkt].DeliveryNoteHeader H ON H.DelIndex = L.DelHeaderId
            LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE S.SalesLineIndex IN ({placeholders})
              AND H.DelNoteNo = ?
            ORDER BY S.SalesLineIndex
        """, tuple(sales_line_ids) + (delivery_note_no,))
        rows = cursor.fetchall()
        if len(rows) != len(sales_line_ids):
            return jsonify({'success': False, 'error': 'One or more sales lines do not belong to the selected delivery note.'}), 400

        financials = {}
        for row in rows:
            sales_line_id = int(row.SalesLineIndex)
            try:
                financials[sales_line_id] = _validate_sales_line_amounts(row)
            except ValueError as exc:
                logger.warning('Rejected invalid source values for sales line %s: %s', sales_line_id, exc)
                return jsonify({'success': False, 'error': str(exc)}), 400
            if row.SalesOrderNo is not None:
                return jsonify({'success': False, 'error': f'Sales line {row.SalesLineIndex} is already assigned to Sales Order {row.SalesOrderNo}.'}), 409

        cursor.execute("""
            SELECT MarketComm, AgentComm, iDefTaxTypeID
            FROM [mkt]._uvMarketAgent
            WHERE DCLink = ?
        """, (rows[0].DeliClientId,))
        commission_row = cursor.fetchone()
        if not commission_row or commission_row[2] is None or Decimal(str(commission_row[2])) != 0:
            return jsonify({
                'success': False,
                'error': "The market agent's iDefTaxTypeID must be 0 to create a Sales Order."
            }), 409
        market_comm_percent = Decimal(str(commission_row[0] or 0))
        agent_comm_percent = Decimal(str(commission_row[1] or 0))

        cursor.execute("""
            SELECT TOP 1 TaxRate FROM [mkt].[TaxRates]
            WHERE EffectiveDate <= ? ORDER BY EffectiveDate DESC
        """, (invoice_date,))
        tax_row = cursor.fetchone()
        tax_rate = Decimal(str(tax_row[0] if tax_row else data.get('TaxRate') or 15))
        if tax_rate < 0:
            return jsonify({'success': False, 'error': 'Tax rate cannot be negative.'}), 400

        hundred = Decimal('100')
        sales_amount = sum((Decimal(str(row.SalesAmnt or 0)) for row in rows), Decimal('0')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        sales_qty = sum((Decimal(str(row.SalesQty or 0)) for row in rows), Decimal('0'))
        market_comm_excl = (sales_amount * market_comm_percent / hundred).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        agent_comm_excl = (sales_amount * agent_comm_percent / hundred).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        def incl_from_excl(value):
            return (value * (hundred + tax_rate) / hundred).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        market_comm_incl = incl_from_excl(market_comm_excl)
        agent_comm_incl = incl_from_excl(agent_comm_excl)

        submitted_market = data.get('InvoiceMarketCommIncl')
        submitted_agent = data.get('InvoiceAgentCommIncl')
        submitted_other = data.get('InvoiceOtherCostsIncl')
        if submitted_market is not None:
            market_comm_incl = Decimal(str(submitted_market)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if submitted_agent is not None:
            agent_comm_incl = Decimal(str(submitted_agent)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        market_comm_excl = (market_comm_incl * hundred / (hundred + tax_rate)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        agent_comm_excl = (agent_comm_incl * hundred / (hundred + tax_rate)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        total_deductions_incl = market_comm_incl + agent_comm_incl
        if submitted_other is not None:
            other_costs_incl = Decimal(str(submitted_other)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        else:
            submitted_total = data.get('InvoiceTotalDeducted')
            if submitted_total is not None:
                total_deductions_incl = Decimal(str(submitted_total)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            other_costs_incl = (total_deductions_incl - market_comm_incl - agent_comm_incl).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        if market_comm_incl < 0 or agent_comm_incl < 0:
            return jsonify({'success': False, 'error': 'Commission values cannot be negative.'}), 400
        other_costs_excl = (other_costs_incl * hundred / (hundred + tax_rate)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        nett_amount = (
            sales_amount - market_comm_incl - agent_comm_incl - other_costs_incl
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        project_amounts = {}
        for row in rows:
            if financials[int(row.SalesLineIndex)]['quantity'] == 0:
                continue
            project_id = int(row.DelFarmId) if row.DelFarmId is not None else None
            project_amounts[project_id] = project_amounts.get(project_id, Decimal('0')) + Decimal(str(row.SalesAmnt or 0))
        try:
            cost_allocations = {
                'agent': _allocate_amount_by_project(agent_comm_excl, project_amounts),
                'market': _allocate_amount_by_project(market_comm_excl, project_amounts),
                'other': _allocate_amount_by_project(other_costs_excl, project_amounts),
            }
        except ValueError as exc:
            return jsonify({'success': False, 'error': str(exc)}), 400

        cursor.execute("""
            SELECT DelMarketId
            FROM [mkt].DeliveryNoteHeader
            WHERE DelNoteNo = ?
        """, (delivery_note_no,))
        warehouse_row = cursor.fetchone()
        if not warehouse_row or not warehouse_row[0]:
            return jsonify({'success': False, 'error': 'The delivery note does not have a market warehouse.'}), 400
        warehouse_id = int(warehouse_row[0])

        cost_item_ids = {
            'market': EVOLUTION_MARKET_COMMISSION_ITEM_ID,
            'agent': EVOLUTION_AGENT_COMMISSION_ITEM_ID,
            'other': EVOLUTION_OTHER_COST_ITEM_ID,
        }
        if any(not value for value in cost_item_ids.values()):
            return jsonify({
                'success': False,
                'error': 'Evolution cost item mappings are not configured. Set EVOLUTION_MARKET_COMMISSION_ITEM_ID, EVOLUTION_AGENT_COMMISSION_ITEM_ID and EVOLUTION_OTHER_COST_ITEM_ID.'
            }), 409

        existing_order = None
        cursor.execute("""
            SELECT TOP 1 AutoIndex, OrderNum
            FROM [stk]._uvSalesOrders
            WHERE Description = ?
            ORDER BY AutoIndex DESC
        """, (external_order_no,))
        recovered = cursor.fetchone()
        if not recovered and not any(values['quantity'] != 0 for values in financials.values()):
            return jsonify({
                'success': False,
                'error': 'At least one non-zero quantity line is required to create a new Evolution Sales Order. Zero-quantity lines can be linked when submitted with a non-zero line.',
            }), 409

        with EvolutionConnection():
            if recovered:
                order_number = recovered.OrderNum
            else:
                sales_order = Evo.SalesOrder()
                sales_order.Customer = Evo.Customer(int(rows[0].DeliClientId))
                sales_order.Description = external_order_no
                sales_order.ExternalOrderNo = external_order_no
                sales_order.OrderDate = NetDateTime(parsed_date.year, parsed_date.month, parsed_date.day)
                sales_order.DueDate = NetDateTime(parsed_date.year, parsed_date.month, parsed_date.day)
                sales_order.InvoiceDate = NetDateTime(parsed_date.year, parsed_date.month, parsed_date.day)
                sales_order.TaxMode = Evo.TaxMode.Exclusive

                for row in rows:
                    values = financials[int(row.SalesLineIndex)]
                    quantity = values['quantity']
                    if quantity == 0:
                        continue
                    detail = Evo.OrderDetail()
                    sales_order.Detail.Add(detail)
                    detail.InventoryItem = Evo.InventoryItem(int(row.SalesStockId))
                    detail.Quantity = float(quantity)
                    detail.ToProcess = float(quantity)
                    detail.Warehouse = Evo.Warehouse(warehouse_id)
                    if row.DelFarmId is not None:
                        detail.Project = Evo.Project(int(row.DelFarmId))
                    detail.UnitSellingPrice = float(values['unit_price'])
                    if values['apply_discount']:
                        try:
                            evolution_discount = _evolution_discount_amount(
                                values['discount_amount'],
                                row.SalesLineIndex,
                            )
                        except ValueError as exc:
                            return jsonify({'success': False, 'error': str(exc)}), 400
                        try:
                            detail.Discount = evolution_discount
                        except Exception as exc:
                            logger.exception(
                                'Evolution rejected discount for SalesLineIndex %s: %s',
                                row.SalesLineIndex,
                                evolution_discount,
                            )
                            raise RuntimeError(
                                f'Evolution rejected the discount for Sales line {row.SalesLineIndex}. '
                                'Confirm the source discount amount before retrying.'
                            ) from exc
                    detail.SetUserField(UDF_SalesLinesId, System.Int32(int(row.SalesLineIndex)))

                cost_lines = [
                    ('Agent commission', cost_item_ids['agent'], cost_allocations['agent']),
                    ('Market commission', cost_item_ids['market'], cost_allocations['market']),
                    ('Other costs', cost_item_ids['other'], cost_allocations['other']),
                ]
                for label, item_id, allocations in cost_lines:
                    for project_id, value in allocations:
                        detail = Evo.OrderDetail()
                        sales_order.Detail.Add(detail)
                        detail.InventoryItem = Evo.InventoryItem(int(item_id))
                        quantity, unit_price = _evolution_cost_line_values(value)
                        detail.Quantity = quantity
                        detail.ToProcess = quantity
                        detail.Warehouse = Evo.Warehouse(warehouse_id)
                        detail.Project = Evo.Project(project_id)
                        detail.UnitSellingPrice = unit_price
                        detail.Description = label

                sales_order.Save()
                order_number = sales_order.OrderNo

        preview = _get_saved_sales_order_preview(
            cursor,
            order_number,
        )
        if preview is None:
            raise RuntimeError(f'Saved Sales Order {order_number} was not found in [stk]._uvSalesOrders.')

        saved_sales_lines = {
            line['sales_line_id']: line
            for line in preview['sales']['lines']
            if line['sales_line_id'] is not None
        }
        for sales_line_id, values in financials.items():
            if values['quantity'] == 0:
                continue
            saved_line = saved_sales_lines.get(sales_line_id)
            saved_amount = _money(saved_line['exclusive_amount']) if saved_line and saved_line['exclusive_amount'] is not None else None
            if saved_amount is None or saved_amount != _money(values['sales_amount']):
                logger.error(
                    'Evolution Sales Order %s line for SalesLineIndex %s does not reconcile: source=%s saved=%s',
                    order_number, sales_line_id, values['sales_amount'], saved_amount
                )
                return jsonify({
                    'success': False,
                    'error': f'Sales line {sales_line_id} saved with a different amount in Evolution. No sales line was linked; contact support before retrying.'
                }), 409

        cursor.execute("""
            SELECT SalesLineIndex
            FROM [mkt].SalesLines WITH (UPDLOCK, HOLDLOCK)
            WHERE SalesLineIndex IN ({placeholders})
              AND SalesOrderNo IS NULL
        """.format(placeholders=placeholders), tuple(sales_line_ids))
        locked_ids = {int(row.SalesLineIndex) for row in cursor.fetchall()}
        if locked_ids != set(sales_line_ids):
            conn.rollback()
            return jsonify({'success': False, 'error': 'A selected sales line was assigned concurrently. No duplicate order was created.'}), 409
        for sales_line_id in sales_line_ids:
            cursor.execute("""
                UPDATE [mkt].SalesLines
                SET SalesOrderNo = ?
                WHERE SalesLineIndex = ?
                  AND SalesOrderNo IS NULL
            """, (str(order_number), sales_line_id))
        conn.commit()

        return jsonify({
            'success': True,
            'recovered': bool(recovered),
            'order_number': str(order_number),
            'redirect_url': url_for('market.sales_order_preview_page', order_number=str(order_number)),
        })
    except InvalidOperation:
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'error': 'One or more monetary values are invalid.'}), 400
    except Exception as exc:
        if conn:
            conn.rollback()
        current_app.logger.exception("Unable to create market Sales Order %s", external_order_no)
        return jsonify({'success': False, 'error': str(exc)}), 500
    finally:
        if cursor is not None or conn is not None:
            close_db_connection(conn, cursor)


@market_bp.route('/api/sales-order-preview', methods=['GET'])
@_market_access_required
def sales_order_preview():
    order_number = request.args.get('order_number', '').strip()
    if not order_number:
        return jsonify({'success': False, 'error': 'A Sales Order number is required.'}), 400

    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        preview = _get_saved_sales_order_preview(cursor, order_number)
        if preview is None:
            return jsonify({'success': False, 'error': 'The saved Sales Order could not be found in [stk]._uvSalesOrders.'}), 404
        return jsonify({'success': True, 'preview': preview})
    except Exception as exc:
        current_app.logger.exception("Unable to retrieve Sales Order preview")
        return jsonify({'success': False, 'error': str(exc)}), 500
    finally:
        if cursor is not None or conn is not None:
            close_db_connection(conn, cursor)


@market_bp.route('/api/complete-sales-order', methods=['POST'])
@_market_access_required
def complete_sales_order():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({'success': False, 'error': 'Completion data must be a JSON object.'}), 400
    order_number = str(data.get('order_number') or '').strip()
    if not order_number:
        return jsonify({'success': False, 'error': 'A Sales Order number is required.'}), 400

    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        preview = _get_saved_sales_order_preview(cursor, order_number)
        if preview is None:
            return jsonify({'success': False, 'error': 'The Sales Order was not found in [stk]._uvSalesOrders.'}), 404

        cursor.execute("""
            SELECT SalesLineIndex, SalesInvNumber
            FROM [mkt].SalesLines WITH (UPDLOCK, HOLDLOCK)
            WHERE SalesOrderNo = ?
            ORDER BY SalesLineIndex
        """, (order_number,))
        rows = cursor.fetchall()
        if not rows:
            return jsonify({'success': False, 'error': 'No sales transactions are linked to this Sales Order.'}), 409

        completion = preview['completion']
        expected_invoice_number = completion['invoice_number']
        stored_invoice_numbers = {
            str(row.SalesInvNumber).strip()
            for row in rows
            if row.SalesInvNumber and str(row.SalesInvNumber).strip()
        }
        if completion['status'] == 'inconsistent' or len(stored_invoice_numbers) > 1:
            current_app.logger.error('Inconsistent invoice status for Sales Order %s', order_number)
            return jsonify({'success': False, 'error': 'The invoice status for this Sales Order is inconsistent. Contact support.'}), 409
        if completion['status'] == 'partial':
            return jsonify({'success': False, 'error': 'This Sales Order has a partially recorded invoice. Contact support.'}), 409
        if completion['status'] == 'completed':
            if not expected_invoice_number:
                return jsonify({'success': False, 'error': 'The completed Sales Order has no recorded invoice number.'}), 409
            if stored_invoice_numbers and stored_invoice_numbers != {expected_invoice_number}:
                return jsonify({'success': False, 'error': 'The saved invoice number does not match the Sales Order record.'}), 409
            cursor.execute("""
                UPDATE [mkt].SalesLines
                SET SalesInvNumber = ?
                WHERE SalesOrderNo = ?
                  AND (SalesInvNumber IS NULL OR LTRIM(RTRIM(SalesInvNumber)) = '')
            """, (expected_invoice_number, order_number))
            conn.commit()
            return jsonify({
                'success': True,
                'already_completed': True,
                'invoice_number': expected_invoice_number,
            })
        if completion['status'] != 'pending':
            return jsonify({'success': False, 'error': 'This Sales Order has no linked sales transactions to process.'}), 409

        with EvolutionConnection():
            sales_order = Evo.SalesOrder(int(preview['order']['long_id']))
            invoice_number = sales_order.Complete()
        if invoice_number is None or not str(invoice_number).strip():
            raise RuntimeError(f'Evolution did not return an invoice number for Sales Order {order_number}.')
        invoice_number = str(invoice_number).strip()

        cursor.execute("""
            UPDATE [mkt].SalesLines
            SET SalesInvNumber = ?
            WHERE SalesOrderNo = ?
              AND (SalesInvNumber IS NULL OR LTRIM(RTRIM(SalesInvNumber)) = '')
        """, (invoice_number, order_number))
        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN SalesInvNumber = ? THEN 1 ELSE 0 END)
            FROM [mkt].SalesLines
            WHERE SalesOrderNo = ?
        """, (invoice_number, order_number))
        sync_row = cursor.fetchone()
        total_count, synced_count = int(sync_row[0] or 0), int(sync_row[1] or 0)
        if synced_count != total_count:
            raise RuntimeError(f'Invoice {invoice_number} was created, but its number could not be synchronized to every linked sales line.')
        conn.commit()
        return jsonify({
            'success': True,
            'already_completed': False,
            'invoice_number': invoice_number,
        })
    except Exception as exc:
        if conn:
            conn.rollback()
        current_app.logger.exception("Unable to complete Sales Order %s", order_number)
        return jsonify({'success': False, 'error': str(exc)}), 500
    finally:
        if cursor is not None or conn is not None:
            close_db_connection(conn, cursor)


@market_bp.route('/get-tax-rate', methods=['GET'])
def get_tax_rate():
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({'error': 'Date parameter is required'}), 400

    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        print(date_str)
        cursor.execute("""
        SELECT TOP 1 TaxRate
        FROM [mkt].[TaxRates]
        WHERE EffectiveDate <= ?
        ORDER BY EffectiveDate DESC;
        """, [date_str])
        result = cursor.fetchone()

        if result:
            return jsonify({'date': date_str, 'tax_rate': float(result[0])})
        else:
            return jsonify({'date': date_str, 'message': 'No tax rate found for the given date'}), 404

    except Exception as e:
        return jsonify({'error': str(e)}), 500

    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/check_invoice_no', methods=['POST'])
def check_invoice_no():
    data = request.json
    invoice_number = str(data.get('salesOrderNo') or '').strip()
    delivery_note_no = str(data.get('deliveryNoteNo') or '').strip()
    external_order_no = f"{delivery_note_no}-{invoice_number}" if delivery_note_no else invoice_number
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(1)
            FROM [mkt].SalesLines
            WHERE SalesOrderNo = ? OR SalesOrderNo = ?
        """, (invoice_number, external_order_no))
        exists = cursor.fetchone()[0] > 0
        return jsonify({'exists': exists})
    finally:
        close_db_connection(conn, cursor)

@market_bp.route('/sales-orders')
@_market_access_required
def sales_order_summary_page():
    return render_template('Invoice page/sales_order_summary.html')


@market_bp.route('/api/sales-orders')
@_market_access_required
def api_sales_orders():
    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT
                ORD.OrderNum,
                ORD.Description,
                ORD.InvDate,
                ORD.OrdTotIncl,
                ORD.SupplierName,
                ORD.DocStateText
            FROM [mkt].SalesLines SAL
            JOIN [stk]._uvSalesOrders ORD
                ON ORD.OrderNum = SAL.SalesOrderNo
            WHERE ORD.DocState IN (0, 1, 3)
            ORDER BY ORD.InvDate DESC, ORD.OrderNum DESC
        """)
        return jsonify([
            {
                'order_number': str(row[0] or ''),
                'description': str(row[1] or ''),
                'order_date': str(row[2]) if row[2] is not None else '',
                'total_including_vat': _decimal_text(row[3]),
                'supplier_name': str(row[4] or ''),
                'document_state': str(row[5] or ''),
            }
            for row in cursor.fetchall()
        ])
    except Exception:
        current_app.logger.exception('Unable to load Sales Orders for the summary page')
        return jsonify({'error': 'Sales Orders could not be loaded.'}), 500
    finally:
        if cursor is not None or conn is not None:
            close_db_connection(conn, cursor)


@market_bp.route('/sales-orders/preview/<string:order_number>')
@_market_access_required
def sales_order_preview_page(order_number):
    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        preview = _get_saved_sales_order_preview(cursor, order_number)
        if preview is None:
            return render_template(
                'Invoice page/sales_order_preview.html',
                preview=None,
                error='The requested Evolution Sales Order could not be found.',
            ), 404
        return render_template('Invoice page/sales_order_preview.html', preview=preview)
    except Exception:
        current_app.logger.exception('Unable to load Sales Order preview %s', order_number)
        abort(500)
    finally:
        if cursor is not None or conn is not None:
            close_db_connection(conn, cursor)


@market_bp.route('/purchase-orders')
def purchase_order_summary_page():
    return render_template('Invoice page/purchase_order_summary.html')

@market_bp.route('/api/purchase-orders')
def api_purchase_orders():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT DelIndex, DelNoteNo, DelTransporter, 
    DelTransportCostExcl, TransportEvoPONumber, Status 
    FROM [mkt]._uvTransportPOStatus 
    ORDER BY DelIndex DESC""")
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    purchase_orders = [dict(zip(columns, row)) for row in rows]
    close_db_connection(conn, cursor)
    return jsonify(purchase_orders)

@market_bp.route('/api/invoices-for-delivery-note/<del_note_no>')
def api_invoices_for_delivery_note(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT DISTINCT
                S.SalesOrderNo,
                S.SalesInvNumber,
                SO.InvDate,
                SO.DocStateText,
                SO.OrdTotIncl
            FROM [mkt].SalesLines S
            JOIN [mkt].DeliveryNoteLines L ON L.DelLineIndex = S.SalesDelLineId
            JOIN [mkt].DeliveryNoteHeader H ON H.DelIndex = L.DelHeaderId
            JOIN stk._uvSalesOrders SO on SO.OrderNum = S.SalesOrderNo
            WHERE H.DelNoteNo = ? AND 
              S.SalesOrderNo IS NOT NULL
        """, (del_note_no,))
        rows = cursor.fetchall()
        return jsonify([
            {
                'sales_order_no': row[0],
                'invoice_no': row[1],
                'invoice_date': str(row[2]) if row[2] else None,
                'total_including_vat': _decimal_text(row[4]) if row[4] else None,
                'status': row[3] if row[3] else None
            }
            for row in rows
        ])
    finally:
        close_db_connection(conn, cursor)

# =========================
# Correct Invoice workflow
# =========================

@market_bp.route('/api/correct-invoice/agents')
def correct_invoice_agents():
    """List available agents (markets)."""
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT Account, Name FROM [mkt]._uvMarketAgent ORDER BY Name")
        rows = cursor.fetchall()
        return jsonify([{"id": r[0], "name": r[1]} for r in rows])
    finally:
        close_db_connection(conn, cursor)




@market_bp.route('/api/correct-invoice/old-prod-units-and-invoices/<del_note_no>')
def correct_invoice_old_prod_units_and_invoices(del_note_no):
    """
    Return production units currently used in delivery note and invoices for that delivery note.
    """
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch production units currently used in the delivery note
        cursor.execute(
            """
            SELECT DISTINCT BS.IdBlockSeason,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE H.DelNoteNo = ?
            ORDER BY BlockSeasonName
            """,
            (del_note_no,)
        )
        old_prod_units = [{"id": r[0], "name": r[1]} for r in cursor.fetchall()]
        
        # Fetch invoices for the delivery note (same as agent step)
        cursor.execute("""
            SELECT InvoiceIndex, InvoiceNo, InvoiceDate, InvoiceGross, InvoiceNett, Status
            FROM [mkt]._uvInvoiceSOStatus
            WHERE InvoiceDelNoteNo = ?
            ORDER BY InvoiceDate DESC, InvoiceIndex DESC
        """, (del_note_no,))
        invoice_rows = cursor.fetchall()
        invoice_columns = [desc[0] for desc in cursor.description]
        invoices = [dict(zip(invoice_columns, row)) for row in invoice_rows]
        
        return jsonify({"old_prod_units": old_prod_units, "invoices": invoices})
    finally:
        close_db_connection(conn, cursor)


@market_bp.route('/api/correct-invoice/all-prod-units')
def correct_invoice_all_prod_units():
    """
    Return all available production units from [mkt]._uvMarketProdUnit.
    """
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        availability = block_season_availability_sql("delivery", "BS")
        cursor.execute(f"""
            SELECT BS.IdBlockSeason,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [agr].[BlockSeasons] BS
            JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE {availability}
              AND PRJ.ActiveProject = 1
            ORDER BY BlockSeasonName
        """)
        rows = cursor.fetchall()
        return jsonify([{"id": r[0], "name": r[1]} for r in rows])
    finally:
        close_db_connection(conn, cursor)


@market_bp.route('/api/correct-invoice/lines-and-invoices')
def correct_invoice_lines_and_invoices():
    """
    Given del_note_no and old_prod_unit_id, return lines under that prod unit and the invoices
    that contain sales lines for those delivery lines.
    """
    del_note_no = request.args.get('del_note_no')
    old_prod_unit_id = request.args.get('old_prod_unit_id')
    if not del_note_no or not old_prod_unit_id:
        return jsonify({"error": "del_note_no and old_prod_unit_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch delivery lines for the given production unit
        cursor.execute(
            """
            SELECT L.DelLineIndex, P.ProductDescription,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            JOIN [mkt]._uvMarketStockItem P ON P.StockLink = L.DelLineStockId
            LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE H.DelNoteNo = ? AND L.DelLineBlockSeasonId = ?
            ORDER BY L.DelLineIndex
            """,
            (del_note_no, old_prod_unit_id,)
        )
        line_rows = cursor.fetchall()

        invoices = []
        # Find invoices containing sales lines that reference these delivery lines
        cursor.execute(
            """
        SELECT DISTINCT
            INV.InvoiceIndex,
            INV.InvoiceNo,
            INV.InvoiceDate,
            INV.InvoiceNett,
            INV.Status,
            DELL.DelLineIndex
        FROM [mkt]._uvInvoiceSOStatus INV
        JOIN [mkt].SalesLines ZSL
            ON ZSL.SalesInvNumber = INV.EvoInvNumber
        JOIN [mkt].DeliveryNoteLines DELL
            ON DELL.DelLineIndex = ZSL.SalesDelLineId
        JOIN [mkt].DeliveryNoteHeader DELH
            ON DELH.DelIndex = DELL.DelHeaderId
        WHERE DELH.DelNoteNo = ?;
            """, (del_note_no,)
        )
        invoices = [
            {"InvoiceIndex": r[0], "InvoiceNo": r[1], "InvoiceDate": r[2], "InvoiceNett": r[3], "InvoiceStatus": r[4], "DelLineIndex": r[5]}
            for r in cursor.fetchall()
        ]

        lines = [{"DelLineIndex": r[0], "ProductDescription": r[1], "ProdUnitName": r[2]} for r in line_rows]
        return jsonify({"lines": lines, "invoices": invoices})
    finally:
        close_db_connection(conn, cursor)


@market_bp.route('/api/correct-invoice/submit-agent-change', methods=['POST'])
def submit_agent_change():
    data = request.get_json(force=True)
    del_note_no = data.get('del_note_no')
    new_agent_id = data.get('new_agent_id')
    if not del_note_no or not new_agent_id:
        return jsonify({"error": "del_note_no and new_agent_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Update [mkt].the delivery note header agent (client)
        cursor.execute("""
            EXEC [SIGUpdateProcessedAgentAccount]
                @DelNoteNo = ?,
                @NewAgentAccount = ?;
            """,(del_note_no,new_agent_id,)
        )
        conn.commit()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@market_bp.route('/api/correct-invoice/submit-produnit-change', methods=['POST'])
def submit_produnit_change():
    data = request.get_json(force=True)
    del_note_no = data.get('del_note_no')
    old_prod_unit_id = data.get('old_prod_unit_id')
    new_prod_unit_id = data.get('new_prod_unit_id')
    if not del_note_no or not old_prod_unit_id or not new_prod_unit_id:
        return jsonify({"error": "del_note_no, old_prod_unit_id, new_prod_unit_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    
    try:
        availability = block_season_availability_sql("delivery", "BS")
        cursor.execute(f"""
            SELECT BS.BSProjectId
            FROM [agr].[BlockSeasons] BS
            JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND {availability}
              AND PRJ.ActiveProject = 1
        """, (new_prod_unit_id,))
        if not cursor.fetchone():
            return jsonify({"success": False, "error": "The selected BlockSeason is not active."}), 400

        cursor.execute("""
            SELECT L.DelLineIndex
            FROM [mkt].[DeliveryNoteHeader] H
            JOIN [mkt].[DeliveryNoteLines] L ON L.DelHeaderId = H.DelIndex
            WHERE H.DelNoteNo = ? AND L.DelLineBlockSeasonId = ?
        """, (del_note_no, old_prod_unit_id))
        line_ids = [row[0] for row in cursor.fetchall()]
        if not line_ids:
            return jsonify({"success": False, "error": "No delivery lines found for the old BlockSeason"}), 404
        for line_id in line_ids:
            cursor.execute(
                """
            EXEC [mkt].[SIGChangeProcessedProject]
                @DelNoteNo = ?,
                @DelLineIndex = ?,
                @NewBlockSeasonId = ?;
                """,
                (del_note_no, line_id, new_prod_unit_id)
            )
        conn.commit()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@market_bp.route('/api/open-delivery-notes')
def api_open_delivery_notes():
    """Fetch all open (not fully invoiced) delivery notes."""
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT DISTINCT
                H.DelNoteNo,
                A.Name,
                H.DelIndex
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt]._uvMarketAgent A ON A.DCLink = H.DeliClientId
            WHERE EXISTS (
                SELECT 1
                FROM [mkt].DeliveryNoteLines L
                JOIN [mkt].SalesLines S ON S.SalesDelLineId = L.DelLineIndex
                WHERE L.DelHeaderId = H.DelIndex
                  AND S.SalesOrderNo IS NULL
            )
            ORDER BY H.DelNoteNo DESC
        """)
        rows = cursor.fetchall()
        delivery_notes = [
            {"DelNoteNo": row[0], "AgentName": row[1], "DelIndex": row[2]}
            for row in rows
        ]
        return jsonify(delivery_notes)
    except Exception as e:
        print(f"Error fetching delivery notes: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        close_db_connection(conn, cursor)

