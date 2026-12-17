from Inventory.routes import inventory_bp
from Core.auth import create_db_connection, close_db_connection
from flask_login import login_required, current_user
from flask import request, render_template, abort, jsonify, current_app
from datetime import datetime, timedelta
from .qty import format_qty


def parse_date_param(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%d')
    except ValueError:
        return None


def row_to_dict(cursor, row):
    if row is None:
        return None
    return {col[0]: getattr(row, col[0], None) for col in cursor.description}


def parse_positive_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError('ID must be an integer.')
    parsed = int(value.strip()) if isinstance(value, str) else value
    if parsed <= 0:
        raise ValueError('ID must be positive.')
    return parsed


def serialize_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d')
    return str(value)[:10]


def serialize_datetime(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    return str(value)


def warehouse_placeholders():
    warehouses = list(current_user.warehouses or [])
    if not warehouses:
        return '', ()
    return ','.join(['?'] * len(warehouses)), tuple(warehouses)


def load_inventory_rows(stock_link):
    conn = create_db_connection()
    if not conn:
        return None

    wh_clause, wh_params = warehouse_placeholders()
    if not wh_clause:
        close_db_connection(conn)
        return []

    try:
        cur = conn.cursor()
        cur.execute(f"""
            SELECT
                QTY.StockLink,
                QTY.StockCode,
                QTY.StockDescription,
                QTY.WhseLink,
                QTY.WhseCode,
                QTY.WhseName,
                COALESCE(QTY.QtyOnHand, 0) AS QtyOnHand,
                COALESCE(QTY.IncompleteIssuesQty, 0) AS QtyOnIssues,
                COALESCE(QTY.QtyOnPO, 0) AS QtyOnPO,
                COALESCE(QTY.QtyOnIBT, 0) AS QtyOnIBT,
                COALESCE(QTY.ReorderLevel, 0) AS ReorderLevel,
                COALESCE(QTY.ReorderQty, 0) AS ReorderQty,
                QTY.idStockCategories,
                QTY.cCategoryName,
                FN.SprayHWeek AS FirstNegativeWeek,
                FN.ProjectedBalance,
                CASE
                    WHEN FN.SprayHWeek IS NULL THEN NULL
                    ELSE
                        ((CAST(LEFT(FN.SprayHWeek, 4) AS int) - YEAR(GETDATE())) * 52)
                        + (CAST(RIGHT(FN.SprayHWeek, 2) AS int) - DATEPART(ISO_WEEK, GETDATE()))
                END AS WeeksUntilNegative,
                IC.LastStockCount
            FROM stk._uvInventoryQty QTY
            OUTER APPLY (
                SELECT TOP (1)
                    SprayHWeek,
                    ProjectedBalance
                FROM agr._uvStockProjection P
                WHERE P.SprayLineStkId = QTY.StockLink
                  AND P.SprayHWhseId = QTY.WhseLink
                  AND P.ProjectedBalance < 0
                ORDER BY P.SprayHWeek
            ) FN
            OUTER APPLY (
                SELECT TOP (1)
                    HEA.InvCountTimeFinalised AS LastStockCount
                FROM stk.InventoryCountHeaders HEA
                INNER JOIN stk.InventoryCountLines LIN
                    ON LIN.InvCountLineHeaderId = HEA.InvCountHeaderId
                WHERE LIN.InvCountLineStockId = QTY.StockLink
                  AND HEA.InvCountWhseId = QTY.WhseLink
                ORDER BY HEA.InvCountTimeFinalised DESC
            ) IC
            WHERE QTY.StockLink = ?
              AND QTY.WhseLink IN ({wh_clause})
            ORDER BY QTY.WhseCode
        """, (stock_link,) + wh_params)
        return [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)


def format_inventory_row(row):
    qty_on_hand = float(row.get('QtyOnHand') or 0)
    qty_on_issues = float(row.get('QtyOnIssues') or 0)
    weeks = row.get('WeeksUntilNegative')
    return {
        'WhseLink': row['WhseLink'],
        'WhseCode': row['WhseCode'],
        'WhseName': row['WhseName'],
        'QtyOnHand': format_qty(qty_on_hand),
        'QtyOnIssues': format_qty(qty_on_issues),
        'QtyOnPO': format_qty(row.get('QtyOnPO')),
        'QtyOnIBT': format_qty(row.get('QtyOnIBT')),
        'ReorderLevel': format_qty(row.get('ReorderLevel')),
        'ReorderQty': format_qty(row.get('ReorderQty')),
        'CategoryId': row.get('idStockCategories'),
        'CategoryName': row.get('cCategoryName'),
        'LastStockCount': serialize_date(row.get('LastStockCount')),
        'WeeksUntilNegative': weeks if weeks is None else int(weeks),
        'FirstNegativeWeek': row.get('FirstNegativeWeek'),
    }


def warehouse_stock_status(qty_needed, qty_on_hand, qty_on_po, qty_on_ibt):
    if float(qty_on_hand or 0) >= float(qty_needed or 0):
        return 'enough'
    incoming = max(float(qty_on_po or 0), 0) + max(float(qty_on_ibt or 0), 0)
    if incoming > 0 and float(qty_on_hand or 0) + incoming >= float(qty_needed or 0):
        return 'incoming'
    return 'action'


def load_warehouse_demand(stock_link, start_date, end_date):
    inventory_rows = load_inventory_rows(stock_link)
    if not inventory_rows:
        return []

    formatted_rows = [format_inventory_row(row) for row in inventory_rows]
    wh_clause, wh_params = warehouse_placeholders()
    if not wh_clause:
        return formatted_rows

    conn = create_db_connection()
    if not conn:
        return formatted_rows

    start_week = f'{start_date.isocalendar().year:04d}-{start_date.isocalendar().week:02d}'
    end_week = f'{end_date.isocalendar().year:04d}-{end_date.isocalendar().week:02d}'

    try:
        cur = conn.cursor()
        cur.execute(f"""
            SELECT
                P.SprayHWhseId AS WhseLink,
                SUM(ISNULL(P.StockingUnitsNeeded, 0)) AS QtyNeeded
            FROM agr._uvStockProjectionUnitsNeededPerWH P
            WHERE P.SprayLineStkId = ?
              AND P.SprayHWeek >= ?
              AND P.SprayHWeek <= ?
              AND P.SprayHWhseId IN ({wh_clause})
            GROUP BY P.SprayHWhseId
        """, (stock_link, start_week, end_week) + wh_params)
        demand_by_wh = {
            int(row.WhseLink): float(row.QtyNeeded or 0)
            for row in cur.fetchall()
        }
    finally:
        close_db_connection(conn)

    items = []
    for row in formatted_rows:
        whse_link = int(row['WhseLink'])
        qty_on_hand = float(row.get('QtyOnHand') or 0)
        qty_on_po = float(row.get('QtyOnPO') or 0)
        qty_on_ibt = float(row.get('QtyOnIBT') or 0)
        qty_needed = demand_by_wh.get(whse_link, 0)
        status = warehouse_stock_status(qty_needed, qty_on_hand, qty_on_po, qty_on_ibt)
        items.append({
            'WhseLink': whse_link,
            'WhseCode': row.get('WhseCode'),
            'WhseName': row.get('WhseName'),
            'QtyOnHand': format_qty(qty_on_hand),
            'QtyOnPO': format_qty(qty_on_po),
            'QtyOnIBT': format_qty(qty_on_ibt),
            'QtyNeeded': format_qty(qty_needed),
            'Status': status,
            'ReorderLevel': format_qty(row.get('ReorderLevel')),
            'ReorderQty': format_qty(row.get('ReorderQty')),
            'CategoryId': row.get('CategoryId'),
            'CategoryName': row.get('CategoryName'),
            'LastStockCount': row.get('LastStockCount'),
            'WeeksUntilNegative': row.get('WeeksUntilNegative'),
            'FirstNegativeWeek': row.get('FirstNegativeWeek'),
        })
    return items


def load_suppliers(stock_link):
    conn = create_db_connection()
    if not conn:
        return []

    try:
        cur = conn.cursor()
        cur.execute("""
        SELECT
            SUP.Name AS SupplierName,
            COALESCE(LST.fUnitPriceExcl, GRV.PurchaseUnitLastGRVCost) AS Price,
            LST.InvDate,
            COALESCE(LST.iUnitsOfMeasureID, GRV.iUOMDefPurchaseUnitID) AS iUnitsOfMeasureID,
            UOM.cUnitCode,
            LINK.bDefaultSupplier
            --Select *
        FROM stk._uvStockLinks LINK
        LEFT JOIN [stk].[_uvLastSupplierInvoicePrice] LST
            ON LST.AccountID = LINK.iDCLink
           AND LST.iStockCodeID = LINK.iStockID
        LEFT JOIN cmn._uvSuppliers SUP
            ON SUP.DCLink = LINK.iDCLink
        LEFT JOIN cmn._uvLastGRVCost GRV
            ON GRV.iDCLink = LINK.iDCLink
        AND GRV.StockLink = LINK.iStockID
        LEFT JOIN cmn._uvUOM UOM
            ON UOM.idUnits = COALESCE(LST.iUnitsOfMeasureID, GRV.iUOMDefPurchaseUnitID)
        WHERE LINK.iStockID = ?
        ORDER BY ISNULL(LINK.bDefaultSupplier, 0) DESC,
         SUP.Name;
        """, (stock_link,))
        rows = [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)

    return [
        {
            'SupplierName': row.get('SupplierName') or 'Unknown',
            'IsDefault': bool(row.get('bDefaultSupplier')),
            'LastPrice': format_qty(row.get('Price')),
            'InvoiceDate': serialize_date(row.get('InvDate')),
            'Unit': row.get('cUnitCode') or '',
        }
        for row in rows
    ]


def load_outstanding_orders(stock_link):
    conn = create_db_connection()
    if not conn:
        return None

    try:
        cur = conn.cursor()
        cur.execute("""
        SELECT
            SupplierName,
            OrderNum,
            OrderDate,
            OrderDesc,
            iLineID AS LineId,
            WhName AS WarehouseName,
            fQuantity AS Quantity,
            fQtyProcessed AS QtyProcessed,
            QtyOutstanding,
            UnitCode,
            fUnitPriceExcl AS UnitPrice
        FROM stk._uvPO_Outstanding
        WHERE iStockCodeID = ?
        ORDER BY OrderDate DESC, OrderNum, LineId
        """, (stock_link,))
        rows = [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)

    return [
        {
            'supplier_name': row.get('SupplierName') or 'Unknown',
            'order_number': row.get('OrderNum') or '—',
            'order_date': serialize_date(row.get('OrderDate')),
            'order_desc': row.get('OrderDesc') or '—',
            'line_id': row.get('LineId'),
            'warehouse_name': row.get('WarehouseName') or '—',
            'quantity': float(row.get('Quantity') or 0),
            'qty_processed': float(row.get('QtyProcessed') or 0),
            'qty_outstanding': float(row.get('QtyOutstanding') or 0),
            'unit_code': row.get('UnitCode') or '—',
            'unit_price': float(row.get('UnitPrice') or 0),
            'total_outstanding': float(row.get('QtyOutstanding') or 0) * float(row.get('UnitPrice') or 0),
        }
        for row in rows
    ]


def load_chemstock(stock_link):
    conn = create_db_connection()
    if not conn:
        return {
            'ActiveIngredient': None,
            'ActiveIngredients': [],
            'ActiveIngredientIds': [],
            'ColourCode': None,
            'RegNumber': None,
            'Crops': [],
            'IsChemProduct': False,
        }

    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                STK.ChemStockLink,
                STK.IdChemStock,
                STK.ChemStockRegNumber,
                CRP.IdCrop AS CropId,
                CRP.CropDescription,
                CLR.IdChemCol AS ChemColId,
                CLR.ChemColCode,
                STKCRP.StkCrpType,
                STKCRP.StkCrpFunctionDef,
                STKCRP.StkCrpWitholdingPeriodDef
            FROM agr.ChemStock STK
            LEFT JOIN agr.ChemStockCrop STKCRP ON STKCRP.StkCrpChemStockId = STK.IdChemStock
            LEFT JOIN agr.ChemColour CLR ON CLR.IdChemCol = STK.ChemStockColourCodeId
            LEFT JOIN agr.Crop CRP ON CRP.IdCrop = STKCRP.StkCrpCropId
            WHERE STK.ChemStockLink = ?
            ORDER BY CRP.CropDescription
        """, (stock_link,))
        rows = [row_to_dict(cur, row) for row in cur.fetchall()]
        active_ingredients = []
        if rows:
            cur.execute("""
                SELECT ACT.IdChemAct, ACT.ChemActIngredient
                FROM agr.ChemStockActiveIngredient CSAI
                JOIN agr.ChemActiveIngredient ACT
                  ON ACT.IdChemAct = CSAI.CSAIActiveIngredientId
                WHERE CSAI.CSAIChemStockId = ?
                ORDER BY ACT.ChemActIngredient
            """, (rows[0].get('IdChemStock'),))
            active_ingredients = [
                {'id': row[0], 'name': row[1]}
                for row in cur.fetchall()
            ]
    finally:
        close_db_connection(conn)

    if not rows:
        return {
            'ActiveIngredient': None,
            'ActiveIngredients': [],
            'ActiveIngredientIds': [],
            'ColourCode': None,
            'RegNumber': None,
            'Crops': [],
            'IsChemProduct': False,
        }

    first = rows[0]
    crops = [
        {
            'CropId': row.get('CropId'),
            'CropDescription': row.get('CropDescription') or '-',
            'Type': row.get('StkCrpType') or '',
            'Function': row.get('StkCrpFunctionDef') or '',
            'WithholdingPeriod': row.get('StkCrpWitholdingPeriodDef') or '',
        }
        for row in rows
        if row.get('CropId') is not None
    ]

    ingredient_names = [item['name'] for item in active_ingredients if item['name']]
    return {
        'ActiveIngredient': ' + '.join(ingredient_names) or None,
        'ActiveIngredients': ingredient_names,
        'ActiveIngredientId': active_ingredients[0]['id'] if active_ingredients else None,
        'ActiveIngredientIds': [item['id'] for item in active_ingredients],
        'ColourCode': first.get('ChemColCode'),
        'ColourCodeId': first.get('ChemColId'),
        'RegNumber': first.get('ChemStockRegNumber'),
        'ChemStockId': first.get('IdChemStock'),
        'Crops': crops,
        'IsChemProduct': first.get('ChemStockLink') is not None,
    }


@inventory_bp.route('/product/<int:stock_link>/update-chemstock', methods=['POST'])
@login_required
def update_chemstock(stock_link):
    if 'WHSE_QTYS' not in (current_user.permissions or []):
        abort(403)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'success': False, 'message': 'Invalid ChemStock details.'}), 400

    active_values = data.get('active_ingredient_ids', [])
    if not isinstance(active_values, list):
        return jsonify({'success': False, 'message': 'Active ingredient selections must be a list.'}), 400
    try:
        active_ids = list(dict.fromkeys(
            parse_positive_id(value) for value in active_values if value not in (None, '')
        ))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Active ingredient IDs must be integers.'}), 400

    colour_value = data.get('colour_code')
    try:
        colour_id = parse_positive_id(colour_value) if colour_value not in (None, '') else None
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Choose a valid colour code.'}), 400

    reg_value = data.get('registration_number')
    if reg_value is not None and not isinstance(reg_value, str):
        return jsonify({'success': False, 'message': 'Registration number must be text.'}), 400
    reg_number = reg_value.strip() or None if isinstance(reg_value, str) else None

    crops = data.get('crops', [])
    if not isinstance(crops, list):
        return jsonify({'success': False, 'message': 'Crop registrations must be a list.'}), 400
    normalized_crops = []
    crop_ids = []
    registration_keys = set()
    for crop in crops:
        if not isinstance(crop, dict):
            return jsonify({'success': False, 'message': 'Crop registrations are invalid.'}), 400
        crop_value = crop.get('crop')
        try:
            crop_id = parse_positive_id(crop_value)
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Choose a valid crop for every registration.'}), 400
        values = []
        for field in ('type', 'function', 'withholding'):
            value = crop.get(field)
            if value is not None and not isinstance(value, str):
                return jsonify({'success': False, 'message': 'Crop registration fields must be text.'}), 400
            values.append(value.strip() or None if isinstance(value, str) else None)
        key = (crop_id,) + tuple(value.casefold() if value else '' for value in values)
        if key in registration_keys:
            return jsonify({'success': False, 'message': 'Duplicate crop registrations are not allowed.'}), 400
        registration_keys.add(key)
        crop_ids.append(crop_id)
        normalized_crops.append((crop_id, values[0], values[2], values[1]))

    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed.'}), 500
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT StockLink
            FROM cmn._uvStockItems
            WHERE StockLink = ? AND ItemActive = 1
        """, (stock_link,))
        if not cur.fetchone():
            return jsonify({'success': False, 'message': 'Product not found.'}), 404

        def ids_exist(query, ids):
            if not ids:
                return True
            placeholders = ','.join('?' for _ in ids)
            cur.execute(query.format(placeholders=placeholders), ids)
            return {int(row[0]) for row in cur.fetchall()} == set(ids)

        if not ids_exist(
            'SELECT IdChemAct FROM agr.ChemActiveIngredient WHERE IdChemAct IN ({placeholders})',
            active_ids,
        ):
            return jsonify({'success': False, 'message': 'One or more active ingredients are no longer available.'}), 400
        if colour_id is not None and not ids_exist(
            'SELECT IdChemCol FROM agr.ChemColour WHERE IdChemCol IN ({placeholders})',
            [colour_id],
        ):
            return jsonify({'success': False, 'message': 'The selected colour code is no longer available.'}), 400
        if not ids_exist(
            'SELECT IdCrop FROM agr.Crop WHERE IdCrop IN ({placeholders})',
            list(dict.fromkeys(crop_ids)),
        ):
            return jsonify({'success': False, 'message': 'One or more selected crops are no longer available.'}), 400

        cur.execute("""
            SELECT IdChemStock
            FROM agr.ChemStock WITH (UPDLOCK, HOLDLOCK)
            WHERE ChemStockLink = ?
        """, (stock_link,))
        row = cur.fetchone()
        if row:
            chem_id = row[0]
        else:
            cur.execute("""
                SELECT StockCode, StockDescription
                FROM cmn._uvStockItems
                WHERE StockLink = ? AND ItemActive = 1
            """, (stock_link,))
            s = cur.fetchone()
            cur.execute("""
                INSERT INTO agr.ChemStock (ChemStockLink, ChemStockCode, ChemStockName)
                OUTPUT INSERTED.IdChemStock
                VALUES (?, ?, ?)
            """, (stock_link, s[0], s[1]))
            chem_id = cur.fetchone()[0]

        cur.execute("""
            UPDATE agr.ChemStock
            SET ChemStockColourCodeId = ?, ChemStockRegNumber = ?
            WHERE IdChemStock = ?
        """, (colour_id, reg_number, chem_id))
        cur.execute("DELETE FROM agr.ChemStockActiveIngredient WHERE CSAIChemStockId = ?", (chem_id,))
        for active_id in active_ids:
            cur.execute("""
                INSERT INTO agr.ChemStockActiveIngredient
                    (CSAIChemStockId, CSAIActiveIngredientId)
                VALUES (?, ?)
            """, (chem_id, active_id))
        cur.execute("DELETE FROM agr.ChemStockCrop WHERE StkCrpChemStockId = ?", (chem_id,))
        for crop_id, crop_type, withholding, function in normalized_crops:
            cur.execute("""
                INSERT INTO agr.ChemStockCrop
                    (StkCrpChemStockId, StkCrpCropId, StkCrpType,
                     StkCrpWitholdingPeriodDef, StkCrpFunctionDef)
                VALUES (?, ?, ?, ?, ?)
            """, (chem_id, crop_id, crop_type, withholding, function))
        conn.commit()

        try:
            regs = load_chemstock(stock_link)
        except Exception:
            current_app.logger.exception(
                'ChemStock saved for product %s but could not be reloaded.',
                stock_link,
            )
            return jsonify({
                'success': False,
                'message': 'ChemStock was saved, but the updated details could not be reloaded.',
            }), 500
        if regs.get('ChemStockId') is None:
            current_app.logger.error(
                'ChemStock saved for product %s but could not be reloaded.',
                stock_link,
            )
            return jsonify({
                'success': False,
                'message': 'ChemStock was saved, but the updated details could not be reloaded.',
            }), 500
        return jsonify({'success': True, 'chemstock': regs})

    except Exception:
        conn.rollback()
        current_app.logger.exception('Failed to save ChemStock details for product %s.', stock_link)
        return jsonify({'success': False, 'message': 'Failed to save ChemStock details.'}), 500
    finally:
        close_db_connection(conn, cur)


@inventory_bp.route('/product/chemstock_options', methods=['GET'])
@login_required
def chemstock_options():
    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed.'}), 500

    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT DISTINCT UOM.idUnits, UOM.cUnitCode, UOM.iUnitCategoryID
            FROM cmn._uvUOM UOM
            WHERE UOM.cUnitCode IN ('L','Kg')
            ORDER BY UOM.cUnitCode
        """)
        uoms = [row_to_dict(cur, row) for row in cur.fetchall()]

        cur.execute("""
            SELECT IdCrop, CropCode, CropDescription
            FROM agr.Crop
            ORDER BY CropCode
        """)
        crops = [row_to_dict(cur, row) for row in cur.fetchall()]

        cur.execute("""
            SELECT IdChemAct, ChemActIngredient
            FROM agr.ChemActiveIngredient
            ORDER BY ChemActIngredient
        """)
        active_ings = [row_to_dict(cur, row) for row in cur.fetchall()]

        cur.execute("""
            SELECT DISTINCT idGrpTbl, Description
            FROM agr.ChemStock STK
            JOIN cmn._uvStockGroups GRP ON GRP.idGrpTbl = ChemStockGroupId
            ORDER BY Description
        """)
        groups = [row_to_dict(cur, row) for row in cur.fetchall()]

        cur.execute("""
            SELECT IdChemCol, ChemColCode
            FROM agr.ChemColour
            ORDER BY ChemColCode
        """)
        colour_codes = [row_to_dict(cur, row) for row in cur.fetchall()]

        cur.execute("""
            SELECT DISTINCT StkCrpType
            FROM agr.ChemStockCrop
            WHERE StkCrpType IS NOT NULL
            ORDER BY StkCrpType
        """)
        types = [row_to_dict(cur, row) for row in cur.fetchall()]
        return jsonify({
            'success': True,
            'uoms': uoms,
            'crops': crops,
            'active_ingredients': active_ings,
            'groups': groups,
            'colour_codes': colour_codes,
            'types': types,
        })
    except Exception:
        current_app.logger.exception('Failed to load ChemStock options.')
        return jsonify({'success': False, 'message': 'Failed to load ChemStock options.'}), 500
    finally:
        close_db_connection(conn, cur)


@inventory_bp.route('/product/chemstock/add-active-ingredient', methods=['POST'])
@login_required
def add_active_ingredient():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'success': False, 'message': 'Active ingredient name is required'}), 400

    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO agr.ChemActiveIngredient (ChemActIngredient)
            VALUES (?)
        """, (name,))
        # commit then try to fetch the inserted id deterministically
        conn.commit()
        new_id = None
        try:
            # Prefer selecting by the generated identity in the same table matching the name
            cur.execute("SELECT TOP 1 IdChemAct FROM agr.ChemActiveIngredient WHERE ChemActIngredient = ? ORDER BY IdChemAct DESC", (name,))
            row = cur.fetchone()
            if row:
                new_id = row[0]
        except Exception:
            new_id = None
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 500
    conn.close()
    if new_id is None:
        return jsonify({'success': False, 'message': 'Inserted but failed to determine new id'}), 500
    return jsonify({'success': True, 'id': int(new_id), 'name': name})


def build_notices(selected_warehouse, suppliers, chemstock):
    notices = []

    has_default = any(s.get('IsDefault') for s in suppliers)
    if suppliers and not has_default:
        notices.append({'severity': 'warning', 'message': 'No default supplier'})

    weeks = selected_warehouse.get('WeeksUntilNegative')
    if weeks is not None and weeks <= 4:
        notices.append({
            'severity': 'warning',
            'message': 'Product will become negative soon',
        })

    if chemstock.get('IsChemProduct'):
        if not chemstock.get('ActiveIngredient'):
            notices.append({'severity': 'warning', 'message': 'Missing active ingredient registration'})
        if not chemstock.get('ColourCode'):
            notices.append({'severity': 'warning', 'message': 'Missing colour code'})
        if not chemstock.get('Crops'):
            notices.append({'severity': 'warning', 'message': 'Missing crop registrations'})

    return notices


def load_warehouse_selector(stock_link):
    conn = create_db_connection()
    if not conn:
        return []

    wh_clause, wh_params = warehouse_placeholders()
    if not wh_clause:
        close_db_connection(conn)
        return []

    try:
        cur = conn.cursor()
        cur.execute(f"""
            SELECT WHSE.WhseLink, WHSE.WhseCode, WHSE.WhseDescription AS WhseName
            FROM cmn._uvWarehouses WHSE
            JOIN cmn._uvStockWarehouse LINK ON LINK.WhseID = WHSE.WhseLink
            WHERE LINK.StockID = ?
              AND WHSE.WhseLink IN ({wh_clause})
            ORDER BY WHSE.WhseCode
        """, (stock_link,) + wh_params)
        return [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)


def load_transaction_history(stock_link, start_date, end_date):
    conn = create_db_connection()
    if not conn:
        return None

    wh_clause, wh_params = warehouse_placeholders()
    if not wh_clause:
        close_db_connection(conn)
        return []

    try:
        cur = conn.cursor()
        cur.execute(f"""
            SELECT
                TxDate,
                TrnType,
                DTStamp,
                Reference,
                cReference2,
                ProjectName,
                UserName,
                Qty,
                UnitCost,
                TotalCost,
                QtyOnHand,
                WhseLink,
                WhseName
                --Select *
            FROM cmn._uvStockTransactions
            WHERE StockLink = ?
              AND WhseLink IN ({wh_clause})
              AND TxDate >= ?
              AND TxDate <= ?;
        """, (stock_link,) + wh_params + (start_date, end_date))
        rows = [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)

    transactions = []
    for row in rows:
        transactions.append({
            'TxDate': serialize_date(row.get('TxDate')),
            'TrnType': row.get('TrnType') or '',
            'DTStamp': serialize_datetime(row.get('DTStamp')),
            'Reference': (row.get('Reference') or '').strip(),
            'SecondaryReference': (row.get('cReference2') or '').strip(),
            'OrderNumber': (row.get('cReference2') or row.get('Reference') or '').strip(),
            'ProjectName': (row.get('ProjectName') or '').strip(),
            'UserName': (row.get('UserName') or '').strip(),
            'Qty': format_qty(row.get('Qty')),
            'UnitCost': format_qty(row.get('UnitCost')),
            'TotalCost': format_qty(row.get('TotalCost')),
            'QtyOnHand': format_qty(row.get('QtyOnHand')),
            'WhseLink': row.get('WhseLink'),
            'WhseName': row.get('WhseName') or '',
        })
    return transactions


def load_sprays(stock_link):
    conn = create_db_connection()
    if not conn:
        return []

    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                HEA.SprayHDescription,
                HEA.SprayHStatus,
                EXE.SprExecDate,
                LIN.SprayLineTotalQty,
                UOM.cUnitCode,
                HEA.SprayHWeek
            FROM agr.SprayLines LIN
            JOIN agr.SprayHeader HEA ON HEA.IdSprayH = LIN.SprayLineHeaderId
            JOIN cmn._uvUOM UOM ON UOM.idUnits = LIN.SprayLineUoMId
            LEFT JOIN agr.SprayExecution EXE ON EXE.IdSprExec = HEA.SprayHExecutionId
            WHERE LIN.SprayLineStkId = ?
              AND ISNULL(HEA.SprayHCancelled, 0) = 0
            ORDER BY
                CASE WHEN EXE.SprExecDate IS NULL THEN 1 ELSE 0 END,
                EXE.SprExecDate DESC,
                HEA.SprayHWeek DESC
        """, (stock_link,))
        rows = [row_to_dict(cur, row) for row in cur.fetchall()]
    finally:
        close_db_connection(conn)

    return [
        {
            'Description': row.get('SprayHDescription') or row.get('SprayHWeek') or '-',
            'Status': row.get('SprayHStatus') or '-',
            'ExecutionDate': serialize_date(row.get('SprExecDate')),
            'QtyUom': f"{format_qty(row.get('SprayLineTotalQty'))} {row.get('cUnitCode') or ''}".strip(),
        }
        for row in rows
    ]


@inventory_bp.route('/product/<int:stock_link>')
@login_required
def product_detail(stock_link):
    if 'WHSE_QTYS' not in current_user.permissions:
        abort(403)

    inventory_rows = load_inventory_rows(stock_link)
    if not inventory_rows:
        abort(404)

    formatted_rows = [format_inventory_row(row) for row in inventory_rows]
    default_warehouse = formatted_rows[0]

    end_date = parse_date_param(request.args.get('to')) or datetime.today().date()
    start_date = parse_date_param(request.args.get('from')) or (end_date - timedelta(days=183))
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    warehouse_summary = load_warehouse_demand(stock_link, start_date, end_date)
    if not warehouse_summary:
        warehouse_summary = [
            {
                'WhseLink': row['WhseLink'],
                'WhseCode': row['WhseCode'],
                'WhseName': row['WhseName'],
                'QtyOnHand': row['QtyOnHand'],
                'QtyOnPO': row['QtyOnPO'],
                'QtyOnIBT': row['QtyOnIBT'],
                'QtyNeeded': 0,
                'Status': 'action',
                'ReorderLevel': row['ReorderLevel'],
                'ReorderQty': row['ReorderQty'],
                'CategoryId': row.get('CategoryId'),
                'LastStockCount': row.get('LastStockCount'),
                'WeeksUntilNegative': row.get('WeeksUntilNegative'),
            }
            for row in formatted_rows
        ]

    suppliers = load_suppliers(stock_link)
    chemstock = load_chemstock(stock_link)
    notices = build_notices(default_warehouse, suppliers, chemstock)
    warehouses = load_warehouse_selector(stock_link)

    product = {
        'StockLink': stock_link,
        'StockCode': inventory_rows[0]['StockCode'],
        'StockDescription': inventory_rows[0]['StockDescription'],
    }

    return render_template(
        'product_detail.html',
        product=product,
        warehouse_id=None,
        warehouses=warehouses,
        selected_warehouse=default_warehouse,
        default_inventory_warehouse=default_warehouse,
        all_warehouses=formatted_rows,
        warehouse_summary=warehouse_summary,
        suppliers=suppliers,
        chemstock=chemstock,
        notices=notices,
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d'),
    )


@inventory_bp.route('/product/<int:stock_link>/outstanding-orders')
@login_required
def product_outstanding_orders(stock_link):
    if 'WHSE_QTYS' not in current_user.permissions:
        abort(403)

    orders = load_outstanding_orders(stock_link)
    if orders is None:
        return jsonify({'success': False, 'message': 'Couldn\'t fetch outstanding orders'}), 500

    return jsonify({
        'success': True,
        'outstanding_orders': orders
    })


@inventory_bp.route('/product/<int:stock_link>/history')
@login_required
def product_history(stock_link):
    if 'WHSE_QTYS' not in current_user.permissions:
        abort(403)

    end_date = parse_date_param(request.args.get('end_date')) or datetime.now()
    start_date = parse_date_param(request.args.get('start_date'))
    if start_date is None:
        start_date = end_date - timedelta(days=183)

    end_inclusive = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
    transactions = load_transaction_history(stock_link, start_date, end_inclusive)
    if transactions is None:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500

    types = sorted({t['TrnType'] for t in transactions if t.get('TrnType')})
    projects = sorted({t['ProjectName'] for t in transactions if t.get('ProjectName')})
    users = sorted({t['UserName'] for t in transactions if t.get('UserName')})
    warehouse_list = sorted(
        {(t['WhseLink'], t['WhseName']) for t in transactions if t.get('WhseLink')},
        key=lambda wh: wh[1] or '',
    )

    return jsonify({
        'success': True,
        'transactions': transactions,
        'types': types,
        'projects': projects,
        'users': users,
        'warehouses': [
            {'warehouse_id': wh[0], 'warehouse_code': wh[1]}
            for wh in warehouse_list
        ],
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
    })


@inventory_bp.route('/product/<int:stock_link>/sprays')
@login_required
def product_sprays(stock_link):
    if 'WHSE_QTYS' not in current_user.permissions:
        abort(403)

    sprays = load_sprays(stock_link)
    return jsonify({'success': True, 'sprays': sprays})


@inventory_bp.route('/update-reordering/<int:stock_link>', methods=['POST'])
@login_required
def update_reordering(stock_link):
    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500

    try:
        data = request.get_json() or {}
        warehouse_id = data.get('warehouseId')
        cursor = conn.cursor()
        cursor.execute("""
            EXEC [stk].[sp_UpdateCategoryAndReordering]
                @StockId = ?,
                @Category = ?,
                @ReorderLevel = ?,
                @ReorderQty = ?,
                @WarehouseId = ?;
        """, (
            stock_link,
            data.get('categoryId'),
            data.get('reorderLevel'),
            data.get('reorderQty'),
            warehouse_id,
        ))
        conn.commit()
        return jsonify({'success': True, 'message': 'Inventory settings updated successfully'})
    except Exception as e:
        conn.rollback()
        print(f'Error updating reordering data: {e}')
        return jsonify({'success': False, 'message': 'Failed to update inventory settings'}), 500
    finally:
        close_db_connection(conn)


@inventory_bp.route('/categories')
@login_required
def get_categories():
    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500

    try:
        warehouse_id = request.args.get('whse', type=int)
        if not warehouse_id:
            return jsonify({'success': False, 'message': 'Warehouse ID is required'}), 400

        cursor = conn.cursor()
        cursor.execute("""
            SELECT ItemCategoryID, cCategoryName
            FROM stk._uvWarehouseCategories
            WHERE WhseID = ?
        """, (warehouse_id,))
        rows = cursor.fetchall()
        categories = [
            {'category_id': r.ItemCategoryID, 'category_name': r.cCategoryName}
            for r in rows
        ]
        return jsonify({'success': True, 'categories': categories})
    except Exception as e:
        print(f'Error fetching categories: {e}')
        return jsonify({'success': False, 'message': 'Failed to fetch categories'}), 500
    finally:
        close_db_connection(conn)
