from Inventory.routes import inventory_bp
from Core.auth import create_db_connection, close_db_connection
from flask_login import login_required, current_user
from flask import request, jsonify, render_template, abort, current_app, send_file
from datetime import date, datetime, timedelta
from decimal import Decimal
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import json
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

@inventory_bp.route("/qty")
@login_required
def inventory_qty():
    if "WHSE_QTYS" not in current_user.permissions:
        abort(403)
    return render_template("qty_dashboard.html")


@inventory_bp.route("/qty/data", methods=["GET"])
@login_required
def inventory_qty_data():
    if "WHSE_QTYS" not in current_user.permissions:
        abort(403)

    try:
        start_date = datetime.strptime(request.args["from"], "%Y-%m-%d").date()
        end_date = datetime.strptime(request.args["to"], "%Y-%m-%d").date()
    except (KeyError, ValueError):
        return jsonify({"success": False, "message": "Select a valid date range."}), 400
    if start_date > end_date:
        return jsonify({"success": False, "message": "Start date must be on or before end date."}), 400

    start_week = f"{start_date.isocalendar().year:04d}-{start_date.isocalendar().week:02d}"
    end_week = f"{end_date.isocalendar().year:04d}-{end_date.isocalendar().week:02d}"
    warehouses = get_warehouse_list()
    warehouse_ids = tuple(warehouse["WhseLink"] for warehouse in warehouses)
    if not warehouse_ids:
        return jsonify({"success": True, "warehouses": [], "items": []})

    placeholders = ",".join("?" for _ in warehouse_ids)
    query = f"""
        WITH CandidateStocks AS (
            SELECT DISTINCT QTY.StockLink
            FROM stk._uvInventoryQty QTY
            JOIN cmn._uvStockItems STK ON STK.StockLink = QTY.StockLink AND STK.ItemActive = 1
            WHERE QTY.WhseLink IN ({placeholders})
            UNION
            SELECT DISTINCT P.SprayLineStkId
            FROM agr._uvStockProjectionUnitsNeededPerWH P
            JOIN cmn._uvStockItems STK ON STK.StockLink = P.SprayLineStkId AND STK.ItemActive = 1
            WHERE P.SprayHWeek >= ?
              AND P.SprayHWeek <= ?
              AND P.SprayHWhseId IN ({placeholders})
        ), Demand AS (
            SELECT
                P.SprayLineStkId AS StockLink,
                P.SprayHWhseId AS WhseLink,
                SUM(ISNULL(P.StockingUnitsNeeded, 0)) AS QtyNeeded
            FROM agr._uvStockProjectionUnitsNeededPerWH P
            WHERE P.SprayHWeek >= ?
              AND P.SprayHWeek <= ?
              AND P.SprayHWhseId IN ({placeholders})
            GROUP BY P.SprayLineStkId, P.SprayHWhseId
        )
        SELECT
            STK.StockLink,
            STK.StockDescription,
            ACT.ChemActIngredient,
            WHSE.WhseLink,
            WHSE.WhseCode,
            WHSE.WhseDescription,
            CASE WHEN QTY.StockLink IS NOT NULL OR Demand.StockLink IS NOT NULL THEN 1 ELSE 0 END AS IsLinked,
            ISNULL(QTY.QtyOnHand, 0) AS QtyOnHand,
            ISNULL(QTY.QtyOnPO, 0) AS QtyOnPO,
            ISNULL(QTY.QtyOnIBT, 0) AS QtyOnIBT,
            ISNULL(Demand.QtyNeeded, 0) AS QtyNeeded
        FROM CandidateStocks Candidate
        JOIN cmn._uvStockItems STK ON STK.StockLink = Candidate.StockLink
        LEFT JOIN agr.ChemStock Chem ON Chem.ChemStockLink = STK.StockLink
        LEFT JOIN (
            SELECT CSAI.CSAIChemStockId,
                   STRING_AGG(ACT.ChemActIngredient, ' + ') WITHIN GROUP (ORDER BY ACT.ChemActIngredient) AS ChemActIngredient
            FROM agr.ChemStockActiveIngredient CSAI
            JOIN agr.ChemActiveIngredient ACT ON ACT.IdChemAct = CSAI.CSAIActiveIngredientId
            GROUP BY CSAI.CSAIChemStockId
        ) ACT ON ACT.CSAIChemStockId = Chem.IdChemStock
        CROSS JOIN (
            SELECT WhseLink, WhseCode, WhseDescription
            FROM cmn._uvWarehouses
            WHERE WhseLink IN ({placeholders})
        ) WHSE
        LEFT JOIN stk._uvInventoryQty QTY
            ON QTY.StockLink = STK.StockLink
            AND QTY.WhseLink = WHSE.WhseLink
        LEFT JOIN Demand
            ON Demand.StockLink = STK.StockLink
            AND Demand.WhseLink = WHSE.WhseLink
        ORDER BY STK.StockDescription, WHSE.WhseCode
    """
    params = (
        *warehouse_ids,
        start_week, end_week, *warehouse_ids,
        start_week, end_week, *warehouse_ids,
        *warehouse_ids,
    )

    conn = create_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Unable to connect to the inventory database."}), 500
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        items_by_stock = {}
        for row in cursor.fetchall():
            stock_link = int(row.StockLink)
            qty_on_hand = float(row.QtyOnHand or 0)
            qty_on_po = float(row.QtyOnPO or 0)
            qty_on_ibt = float(row.QtyOnIBT or 0)
            qty_needed = float(row.QtyNeeded or 0)
            is_linked = bool(row.IsLinked)
            status = _warehouse_stock_status(qty_needed, qty_on_hand, qty_on_po, qty_on_ibt) if is_linked else "unlinked"

            item = items_by_stock.setdefault(stock_link, {
                "stock_id": stock_link,
                "description": row.StockDescription,
                "active_ingredient": row.ChemActIngredient,
                "warehouses": [],
            })
            item["warehouses"].append({
                "id": int(row.WhseLink),
                "is_linked": is_linked,
                "qty_available": qty_on_hand,
                "status": status,
            })

        return jsonify({
            "success": True,
            "from": start_date.isoformat(),
            "to": end_date.isoformat(),
            "warehouses": warehouses,
            "items": list(items_by_stock.values()),
        })
    except Exception as exc:
        print(f"inventory_qty_data error: {exc}")
        return jsonify({"success": False, "message": "Unable to load warehouse quantities."}), 500
    finally:
        close_db_connection(conn)


@inventory_bp.route("/qty/warehouses", methods=["GET"])
@login_required
def inventory_qty_warehouses():
    if "WHSE_QTYS" not in current_user.permissions:
        abort(403)

    if not current_user.warehouses:
        return jsonify({"success": True, "warehouses": []})
    warehouses = get_warehouse_list()
    if not warehouses:
        current_app.logger.error("Could not load accessible warehouses for the stock list selector")
        return jsonify({"success": False, "message": "Unable to load your accessible warehouses."}), 503
    return jsonify({"success": True, "warehouses": warehouses})


@inventory_bp.route("/qty/stock-list.pdf", methods=["POST"])
@login_required
def inventory_qty_stock_list_pdf():
    if "WHSE_QTYS" not in current_user.permissions:
        abort(403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("warehouse_ids"), list):
        return jsonify({"success": False, "message": "Select at least one warehouse."}), 400

    layout = payload.get("layout")
    if not isinstance(layout, str) or layout not in {"combined", "separate"}:
        return jsonify({"success": False, "message": "Choose a valid PDF layout."}), 400

    requested_ids = payload["warehouse_ids"]
    if not requested_ids or any(type(warehouse_id) is not int for warehouse_id in requested_ids):
        return jsonify({"success": False, "message": "Select at least one valid warehouse."}), 400
    requested_ids = list(dict.fromkeys(requested_ids))

    if not current_user.warehouses:
        return jsonify({"success": False, "message": "You do not have access to any warehouses."}), 403
    accessible_warehouses = [
        {
            **warehouse,
            "WhseDescription": warehouse.get("WhseDescription") or warehouse.get("WhseCode") or "Warehouse",
        }
        for warehouse in get_warehouse_list()
    ]
    if not accessible_warehouses:
        current_app.logger.error("Could not verify accessible warehouses for the stock list request")
        return jsonify({"success": False, "message": "Unable to verify your warehouse access."}), 503
    accessible_by_id = {int(warehouse["WhseLink"]): warehouse for warehouse in accessible_warehouses}
    if any(warehouse_id not in accessible_by_id for warehouse_id in requested_ids):
        return jsonify({"success": False, "message": "One or more selected warehouses are not available to your account."}), 403

    warehouses = [accessible_by_id[warehouse_id] for warehouse_id in requested_ids]
    placeholders = ",".join("?" for _ in requested_ids)
    conn = create_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Unable to connect to the inventory database."}), 500

    try:
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT
                QTY.StockLink,
                QTY.StockDescription,
                QTY.StockingUnitId,
                QTY.StockingUnitCode,
                QTY.WhseLink,
                ISNULL(QTY.QtyOnHand, 0) AS QtyOnHand
            FROM stk._uvInventoryQty QTY
            WHERE QTY.WhseLink IN ({placeholders})
            ORDER BY QTY.StockDescription, QTY.StockingUnitCode, QTY.WhseLink
        """, tuple(requested_ids))

        products_by_stock = {}
        for row in cursor.fetchall():
            stock_link = int(row.StockLink)
            unit_key = (
                ("id", int(row.StockingUnitId))
                if row.StockingUnitId is not None
                else ("code", row.StockingUnitCode or "")
            )
            product = products_by_stock.setdefault(stock_link, {
                "description": row.StockDescription or "",
                "quantities": {},
            })
            warehouse_id = int(row.WhseLink)
            quantity = float(row.QtyOnHand or 0)
            warehouse_quantity = product["quantities"].get(warehouse_id)
            if warehouse_quantity is None:
                product["quantities"][warehouse_id] = {
                    "quantity": quantity,
                    "unit_key": unit_key,
                    "unit_code": row.StockingUnitCode or "",
                }
            else:
                warehouse_quantity["quantity"] += quantity
                if warehouse_quantity["unit_key"] != unit_key:
                    warehouse_quantity["unit_key"] = None
                    warehouse_quantity["unit_code"] = ""

        products = []
        for stock_link, product in products_by_stock.items():
            quantities_by_warehouse = product["quantities"]
            selected_quantities = [
                quantities_by_warehouse.get(int(warehouse["WhseLink"]))
                for warehouse in warehouses
            ]
            unit_keys = {
                quantity["unit_key"]
                for quantity in selected_quantities
                if quantity is not None and quantity["unit_key"] is not None
            }
            has_mixed_units = any(
                quantity is not None and quantity["unit_key"] is None
                for quantity in selected_quantities
            )
            total = (
                format_qty(sum(quantity["quantity"] for quantity in selected_quantities if quantity is not None))
                if not has_mixed_units and len(unit_keys) <= 1
                else None
            )
            total_unit = next(
                (quantity["unit_code"] for quantity in selected_quantities
                 if quantity is not None and quantity["unit_code"]),
                "",
            )
            total_display = f"{total} {total_unit}" if total is not None and total_unit else total
            products.append({
                "stock_id": stock_link,
                "description": product["description"],
                "quantities": [
                    (
                        f"{format_qty(quantity['quantity'])} {quantity['unit_code']}".rstrip()
                        if quantity is not None
                        else None
                    )
                    for quantity in selected_quantities
                ],
                "total": total_display,
            })
        products.sort(key=lambda product: (product["description"].casefold(), product["stock_id"]))
        warehouse_sections = []
        for warehouse in warehouses:
            warehouse_id = int(warehouse["WhseLink"])
            warehouse_products = [
                {
                    "description": product["description"],
                    "quantity": (
                        f"{format_qty(product['quantities'][warehouse_id]['quantity'])} "
                        f"{product['quantities'][warehouse_id]['unit_code']}"
                    ).rstrip(),
                }
                for product in products_by_stock.values()
                if warehouse_id in product["quantities"]
            ]
            warehouse_products.sort(key=lambda product: product["description"].casefold())
            warehouse_sections.append({
                "name": warehouse["WhseDescription"],
                "code": warehouse["WhseCode"],
                "products": warehouse_products,
            })
    except Exception:
        current_app.logger.exception("Warehouse stock list query failed")
        return jsonify({"success": False, "message": "Unable to retrieve current warehouse stock."}), 500
    finally:
        close_db_connection(conn)

    column_widths, landscape, table_font_size = _stock_list_page_layout(warehouses, layout)
    estimated_width = sum(column_widths)
    logo_path = Path(current_app.static_folder) / "icons" / "HorizontalLogoAndText.svg"
    try:
        logo_data_uri = "data:image/svg+xml;base64," + b64encode(logo_path.read_bytes()).decode("ascii")
    except OSError:
        current_app.logger.exception("FermeSync report logo could not be loaded")
        return jsonify({"success": False, "message": "Unable to load the report logo."}), 500
    generated_at = datetime.now().astimezone().strftime("%d %b %Y, %H:%M")
    report_html = render_template(
        "warehouse_stock_list_pdf.html",
        logo_data_uri=logo_data_uri,
        generated_at=generated_at,
        layout=layout,
        warehouses=warehouses,
        products=products,
        warehouse_sections=warehouse_sections,
        landscape=landscape,
        column_widths=[round(width / estimated_width * 100, 3) for width in column_widths],
        table_font_size=round(table_font_size, 2),
    )

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(report_html, wait_until="load", timeout=30000)
                pdf_data = page.pdf(
                    format="A4",
                    landscape=landscape,
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=True,
                    header_template="<div></div>",
                    footer_template=(
                        "<div style='width:100%;margin:0 12mm;color:#64748b;font:8px Arial,sans-serif;"
                        "text-align:right'><span class='pageNumber'></span> / <span class='totalPages'></span></div>"
                    ),
                    margin={"top": "12mm", "right": "12mm", "bottom": "16mm", "left": "12mm"},
                )
            finally:
                browser.close()
    except PlaywrightError:
        current_app.logger.exception("Warehouse stock list PDF rendering failed")
        return jsonify({"success": False, "message": "PDF generation failed. Please try again."}), 503
    except Exception:
        current_app.logger.exception("Warehouse stock list PDF request failed")
        return jsonify({"success": False, "message": "Unable to generate the stock list PDF."}), 500

    response = send_file(
        BytesIO(pdf_data),
        as_attachment=True,
        download_name=f"Warehouse_Stock_List_{date.today().isoformat()}.pdf",
        mimetype="application/pdf",
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _stock_list_page_layout(warehouses, layout="combined"):
    if layout == "separate":
        return [145, 41], False, 8

    column_widths = [80]
    column_widths.extend(
        max(20, 8 + len(f"{warehouse['WhseDescription']} {warehouse['WhseCode']}") * 1.25)
        for warehouse in warehouses
    )
    column_widths.append(22)
    estimated_width = sum(column_widths)
    landscape = estimated_width > 186
    page_width = 273 if landscape else 186
    font_size = max(6, min(8, 8 * page_width / estimated_width))
    return column_widths, landscape, font_size


@inventory_bp.route("/qty/detail/<int:stock_link>", methods=["GET"])
@login_required
def inventory_qty_detail(stock_link):
    if "WHSE_QTYS" not in current_user.permissions:
        abort(403)

    try:
        start_date = datetime.strptime(request.args["from"], "%Y-%m-%d").date()
        end_date = datetime.strptime(request.args["to"], "%Y-%m-%d").date()
    except (KeyError, ValueError):
        return jsonify({"success": False, "message": "Select a valid date range."}), 400
    if start_date > end_date:
        return jsonify({"success": False, "message": "Start date must be on or before end date."}), 400

    start_week = f"{start_date.isocalendar().year:04d}-{start_date.isocalendar().week:02d}"
    end_week = f"{end_date.isocalendar().year:04d}-{end_date.isocalendar().week:02d}"
    warehouses = get_warehouse_list()
    warehouse_ids = tuple(warehouse["WhseLink"] for warehouse in warehouses)
    if not warehouse_ids:
        return jsonify({"success": True, "warehouses": []})

    placeholders = ",".join("?" for _ in warehouse_ids)
    conn = create_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Unable to connect to the inventory database."}), 500
    try:
        cursor = conn.cursor()
        cursor.execute(f"""
            WITH Demand AS (
                SELECT
                    P.SprayLineStkId AS StockLink,
                    P.SprayHWhseId AS WhseLink,
                    SUM(ISNULL(P.StockingUnitsNeeded, 0)) AS QtyNeeded
                FROM agr._uvStockProjectionUnitsNeededPerWH P
                WHERE P.SprayLineStkId = ?
                  AND P.SprayHWeek >= ?
                  AND P.SprayHWeek <= ?
                  AND P.SprayHWhseId IN ({placeholders})
                GROUP BY P.SprayLineStkId, P.SprayHWhseId
            )
            SELECT
                WHSE.WhseLink,
                WHSE.WhseCode,
                WHSE.WhseDescription,
                CASE WHEN QTY.StockLink IS NOT NULL OR Demand.StockLink IS NOT NULL THEN 1 ELSE 0 END AS IsLinked,
                ISNULL(QTY.QtyOnHand, 0) AS QtyOnHand,
                ISNULL(QTY.QtyOnPO, 0) AS QtyOnPO,
                ISNULL(QTY.QtyOnIBT, 0) AS QtyOnIBT,
                ISNULL(Demand.QtyNeeded, 0) AS QtyNeeded
            FROM cmn._uvWarehouses WHSE
            LEFT JOIN stk._uvInventoryQty QTY
                ON QTY.WhseLink = WHSE.WhseLink
                AND QTY.StockLink = ?
            LEFT JOIN Demand
                ON Demand.WhseLink = WHSE.WhseLink
                AND Demand.StockLink = ?
            WHERE WHSE.WhseLink IN ({placeholders})
            ORDER BY WHSE.WhseCode
        """, (
            stock_link, start_week, end_week, *warehouse_ids,
            stock_link, stock_link, *warehouse_ids,
        ))
        warehouses_detail = []
        for row in cursor.fetchall():
            qty_on_hand = float(row.QtyOnHand or 0)
            qty_on_po = float(row.QtyOnPO or 0)
            qty_on_ibt = float(row.QtyOnIBT or 0)
            qty_needed = float(row.QtyNeeded or 0)
            warehouses_detail.append({
                "id": int(row.WhseLink),
                "code": row.WhseCode,
                "name": row.WhseDescription,
                "is_linked": bool(row.IsLinked),
                "qty_available": qty_on_hand,
                "qty_needed": qty_needed,
                "qty_on_po": qty_on_po,
                "qty_on_ibt": qty_on_ibt,
                "status": (
                    _warehouse_stock_status(qty_needed, qty_on_hand, qty_on_po, qty_on_ibt)
                    if row.IsLinked else "unlinked"
                ),
            })
        return jsonify({"success": True, "warehouses": warehouses_detail})
    except Exception as exc:
        print(f"inventory_qty_detail error: {exc}")
        return jsonify({"success": False, "message": "Unable to load warehouse details."}), 500
    finally:
        close_db_connection(conn)


def _warehouse_stock_status(qty_needed, qty_on_hand, qty_on_po, qty_on_ibt):
    if qty_on_hand >= qty_needed:
        return "enough"
    incoming = max(qty_on_po, 0) + max(qty_on_ibt, 0)
    if incoming > 0 and qty_on_hand + incoming >= qty_needed:
        return "incoming"
    return "action"

def get_warehouse_list():
    """Get list of warehouses the user has access to"""
    conn = create_db_connection()
    if not conn:
        return []

    try:
        warehouses = current_user.warehouses
        if len(warehouses) == 0:
            return []
        placeholders = ",".join(["?"] * len(warehouses))
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT WhseLink, WhseCode, WhseDescription
            FROM cmn._uvWarehouses
            WHERE WhseLink IN ({placeholders})
            ORDER BY WhseCode
        """, warehouses)
        rows = cursor.fetchall()
        warehouses = [
            {"WhseLink": r.WhseLink, "WhseCode": r.WhseCode, "WhseDescription": r.WhseDescription}
            for r in rows
        ]
        return warehouses

    except Exception as e:
        print(f"Error fetching warehouses: {e}")
        return []
    finally:
        close_db_connection(conn)

def get_warehouse_stock(warehouse_id):
    """Get stock levels for all products in the selected warehouse"""
    conn = create_db_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor()
        query = """
        WITH FirstNegative AS (
            SELECT 
                SprayLineStkId,
                SprayHWhseId,
                SprayHWeek,
                ProjectedBalance,
                ROW_NUMBER() OVER (
                    PARTITION BY SprayLineStkId, SprayHWhseId 
                    ORDER BY SprayHWeek
                ) AS rn
            FROM [agr].[_uvStockProjection]
            WHERE ProjectedBalance < 0
        )

        SELECT 
            QTY.StockLink, 
            QTY.StockCode, 
            QTY.StockDescription, 
			ACT.ChemActIngredient,
            QTY.cCategoryName,
            COALESCE(QTY.QtyOnHand, 0) AS QtyOnHand,
            COALESCE(QTY.QtyOnPo, 0) AS QtyOnPo, 
            COALESCE(QTY.IncompleteIssuesQty, 0) AS QtyOnIssues, 
            FN.SprayHWeek
        FROM stk._uvInventoryQty QTY
		LEFT JOIN agr.ChemStock STK on STK.ChemStockLink = QTY.StockLink
		LEFT JOIN (
            SELECT CSAI.CSAIChemStockId,
                   STRING_AGG(ACT.ChemActIngredient, ' + ') WITHIN GROUP (ORDER BY ACT.ChemActIngredient) AS ChemActIngredient
            FROM agr.ChemStockActiveIngredient CSAI
            JOIN agr.ChemActiveIngredient ACT ON ACT.IdChemAct = CSAI.CSAIActiveIngredientId
            GROUP BY CSAI.CSAIChemStockId
        ) ACT ON ACT.CSAIChemStockId = STK.IdChemStock
        LEFT JOIN FirstNegative FN 
            ON FN.SprayHWhseId = QTY.WhseLink 
            AND FN.SprayLineStkId = QTY.StockLink
            AND FN.rn = 1
        WHERE QTY.WhseLink = ?
        ORDER BY ACT.ChemActIngredient, QTY.StockCode;
        """
        cursor.execute(query, (warehouse_id,))
        rows = cursor.fetchall()
        stock = [
            {
                "StockLink": r.StockLink,
                "StockCode": r.StockCode,
                "StockDescription": r.StockDescription,
                "ActiveIngredient": r.ChemActIngredient,
                "Category": r.cCategoryName,
                "QtyOnHand": format_qty(r.QtyOnHand),
                "QtyOnPo": format_qty(r.QtyOnPo),
                "QtyOnIssues": format_qty(r.QtyOnIssues),
                "SprayHWeek": r.SprayHWeek
            }
            for r in rows
        ]
        return stock

    except Exception as e:
        print(f"Error fetching warehouse stock: {e}")
        return []
    finally:
        close_db_connection(conn)


def format_qty(value, ndigits=2):
    if value is None:
        return 0
    if isinstance(value, Decimal):
        value = float(value)
    try:
        v = float(value)
    except (ValueError, TypeError):
        return value

    if v.is_integer():
        return int(v)
    return round(v, ndigits)
 