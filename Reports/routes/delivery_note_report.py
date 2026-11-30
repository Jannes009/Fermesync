from datetime import date
from decimal import Decimal
from io import BytesIO

from flask import abort, jsonify, render_template, request, send_file
from flask_login import current_user, login_required
from openpyxl import Workbook

from Core.auth import close_db_connection, create_db_connection
from . import report_bp


PERMISSION_CODES = {"REPORTS_VIEW", "REPORT_VIEW", "CHEMICAL_ANALYSIS_VIEW"}
ALL_ACCESS_CODES = {"REPORTS_ALL", "MANAGE_USERS"}

PRODUCTION_GROUPS = {
    "project": ("PJT.ProjectName", "COALESCE(PJT.ProjectName, 'Not specified')", "PJT.ProjectLink"),
    "farm": ("FM.FarmName", "COALESCE(FM.FarmName, 'Not specified')", "COALESCE(BS.BSFarmId, -1)"),
    "agent": ("A.Name", "COALESCE(A.Name, 'Not specified')", "COALESCE(HEA.DeliClientId, -1)"),
    "packhouse": ("PH.PackhouseName", "COALESCE(PH.PackhouseName, 'Not specified')", "COALESCE(HEA.DelMarketId, -1)"),
    "main_production_unit": ("PJT.MainProjectName", "COALESCE(PJT.MainProjectName, 'Not specified')", "COALESCE(PJT.MainProjectLink, -1)"),
    "transporter": ("T.TransporterName", "COALESCE(T.TransporterName, 'Not specified')", "COALESCE(HEA.DelTransporter, 'Not specified')"),
    "product": ("PT.ProductDescription", "COALESCE(PT.ProductDescription, 'Not specified')", "COALESCE(LIN.DelLineStockId, -1)"),
    "crop": ("CRP.CropDescription", "COALESCE(CRP.CropDescription, 'Not specified')", "COALESCE(BS.BSCropId, -1)"),
    "variety": ("VAR.VarietyDescription", "COALESCE(VAR.VarietyDescription, 'Not specified')", "COALESCE(BS.BSVarietyId, -1)"),
    "class": ("PT.Class", "COALESCE(PT.Class, 'Not specified')", "COALESCE(PT.Class, 'Not specified')"),
    "mass": ("PT.Mass", "COALESCE(PT.Mass, 'Not specified')", "COALESCE(PT.Mass, 'Not specified')"),
    "size": ("PT.Size", "COALESCE(PT.Size, 'Not specified')", "COALESCE(PT.Size, 'Not specified')"),
    "brand": ("PT.Brand", "COALESCE(PT.Brand, 'Not specified')", "COALESCE(PT.Brand, 'Not specified')"),
}


def _require_view():
    if not current_user.is_authenticated:
        abort(403)
    if not set(current_user.permissions or []).intersection(PERMISSION_CODES):
        abort(403)


def _multi_value(name):
    values = []
    for value in request.args.getlist(name):
        values.extend(part for part in value.split(",") if part)
    return list(dict.fromkeys(value for value in values if value not in ("", "null")))


def _safe_int_values(values):
    output = []
    for value in values:
        try:
            number = int(value)
        except (TypeError, ValueError):
            continue
        if number not in output:
            output.append(number)
    return output


def _parse_iso_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _json_safe(value):
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _get_filters():
    return {
        "start_date": _parse_iso_date(request.args.get("start_date")),
        "end_date": _parse_iso_date(request.args.get("end_date")),
        "season": _safe_int_values(_multi_value("season")),
        "farm": _safe_int_values(_multi_value("farm")),
        "project": _safe_int_values(_multi_value("project")),
        "block_season": _safe_int_values(_multi_value("block_season")),
        "crop": _safe_int_values(_multi_value("crop")),
        "variety": _safe_int_values(_multi_value("variety")),
    }


def _build_filters(filters, date_alias="HEA.DelDate", include_date=True):
    clauses = []
    params = []
    permissions = set(current_user.permissions or [])
    if not ALL_ACCESS_CODES.intersection(permissions):
        project_ids = _safe_int_values(getattr(current_user, "projects", []) or [])
        if not project_ids:
            clauses.append("1 = 0")
        else:
            placeholders = ",".join("?" for _ in project_ids)
            clauses.append(f"PJT.MainProjectLink IN ({placeholders})")
            params.extend(project_ids)
    if include_date:
        if filters["start_date"]:
            clauses.append(f"{date_alias} >= CONVERT(date, ?, 23)")
            params.append(filters["start_date"].isoformat())
        if filters["end_date"]:
            clauses.append(f"{date_alias} < DATEADD(day, 1, CONVERT(date, ?, 23))")
            params.append(filters["end_date"].isoformat())
    multi_filters = (
        ("season", "BS.BSSeasonYear"),
        ("farm", "BS.BSFarmId"),
        ("project", "BS.BSProjectId"),
        ("block_season", "BS.IdBlockSeason"),
        ("crop", "BS.BSCropId"),
        ("variety", "BS.BSVarietyId"),
    )
    for name, column in multi_filters:
        values = filters[name]
        if values:
            placeholders = ",".join("?" for _ in values)
            clauses.append(f"{column} IN ({placeholders})")
            params.extend(values)
    return (" AND ".join(clauses) if clauses else "1 = 1"), params


DELIVERY_FROM = """
FROM mkt.ZZDeliveryNoteHeader HEA
JOIN mkt.ZZDeliveryNoteLines LIN ON LIN.DelHeaderId = HEA.DelIndex
LEFT JOIN mkt.ZZDeliveryNoteLineTotals LT ON LT.DelLineId = LIN.DelLineIndex
JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = LIN.DelLineBlockSeasonId
LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink = BS.BSProjectId
"""

PRODUCTION_GROUP_JOINS = {
    "farm": "LEFT JOIN agr.Farm FM ON FM.IdFarm = BS.BSFarmId",
    "agent": "LEFT JOIN mkt._uvMarketAgent A ON A.DCLink = HEA.DeliClientId",
    "packhouse": "LEFT JOIN mkt._uvPackhouses PH ON PH.WhseLink = HEA.DelMarketId",
    "transporter": "LEFT JOIN mkt._uvMarketTransporter T ON T.TransporterAccount = HEA.DelTransporter",
    "product": "LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink = LIN.DelLineStockId",
    "crop": "LEFT JOIN agr.Crop CRP ON CRP.IdCrop = BS.BSCropId",
    "variety": "LEFT JOIN agr.Variety VAR ON VAR.IdVariety = BS.BSVarietyId",
    "class": "LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink = LIN.DelLineStockId",
    "mass": "LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink = LIN.DelLineStockId",
    "size": "LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink = LIN.DelLineStockId",
    "brand": "LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink = LIN.DelLineStockId",
}


@report_bp.route("/delivery-note-report", methods=["GET"])
@login_required
def delivery_note_report_page():
    _require_view()
    return render_template("reports/delivery_note_report/index.html")


@report_bp.route("/api/delivery-note-report/filters", methods=["GET"])
@login_required
def delivery_note_report_filters():
    _require_view()
    filters = _get_filters()
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        clauses = []
        params = []
        permissions = set(current_user.permissions or [])
        if not ALL_ACCESS_CODES.intersection(permissions):
            project_ids = _safe_int_values(getattr(current_user, "projects", []) or [])
            if project_ids:
                placeholders = ",".join("?" for _ in project_ids)
                clauses.append(f"PJT.MainProjectLink IN ({placeholders})")
                params.extend(project_ids)
            else:
                clauses.append("1 = 0")

        for name, column in (
            ("season", "BS.BSSeasonYear"),
            ("farm", "BS.BSFarmId"),
            ("project", "BS.BSProjectId"),
            ("block_season", "BS.IdBlockSeason"),
            ("crop", "BS.BSCropId"),
            ("variety", "BS.BSVarietyId"),
        ):
            values = filters[name]
            if values:
                placeholders = ",".join("?" for _ in values)
                clauses.append(f"{column} IN ({placeholders})")
                params.extend(values)

        delivery_date_clauses = []
        if filters["start_date"]:
            delivery_date_clauses.append("HEA.DelDate >= CONVERT(date, ?, 23)")
            params.append(filters["start_date"].isoformat())
        if filters["end_date"]:
            delivery_date_clauses.append("HEA.DelDate < DATEADD(day, 1, CONVERT(date, ?, 23))")
            params.append(filters["end_date"].isoformat())
        if delivery_date_clauses:
            clauses.append("""
                EXISTS (
                    SELECT 1
                    FROM mkt.ZZDeliveryNoteLines LIN
                    JOIN mkt.ZZDeliveryNoteHeader HEA ON HEA.DelIndex = LIN.DelHeaderId
                    WHERE LIN.DelLineBlockSeasonId = BS.IdBlockSeason
                      AND """ + " AND ".join(delivery_date_clauses) + """
                )
            """)

        where = " AND ".join(clauses) if clauses else "1 = 1"
        cursor.execute(
            f"""
            SELECT BS.BSSeasonYear, BS.BSFarmId, FM.FarmName, FM.FarmColour,
                   BS.BSProjectId, PJT.ProjectName,
                   BS.IdBlockSeason, BS.BSBlockNo,
                   BS.BSCropId, CRP.CropDescription, CRP.CropThemeColor,
                   BS.BSVarietyId, VAR.VarietyDescription
            FROM agr.BlockSeasons BS
            LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink = BS.BSProjectId
            LEFT JOIN agr.Farm FM ON FM.IdFarm = BS.BSFarmId
            LEFT JOIN agr.Crop CRP ON CRP.IdCrop = BS.BSCropId
            LEFT JOIN agr.Variety VAR ON VAR.IdVariety = BS.BSVarietyId
            WHERE {where}
            ORDER BY BS.BSSeasonYear DESC, FM.FarmName, PJT.ProjectName, BS.BSBlockNo
            """, tuple(params))
        rows = cursor.fetchall()
        seasons = {}
        farms = {}
        projects = {}
        block_seasons = {}
        crops = {}
        varieties = {}
        for row in rows:
            if row.BSSeasonYear is not None:
                seasons[row.BSSeasonYear] = {
                    "id": int(row.BSSeasonYear),
                    "label": str(row.BSSeasonYear),
                }
            if row.BSFarmId is not None:
                farms[row.BSFarmId] = {
                    "id": int(row.BSFarmId),
                    "label": row.FarmName,
                    "colour": row.FarmColour,
                }
            if row.BSProjectId is not None:
                projects[row.BSProjectId] = {
                    "id": int(row.BSProjectId),
                    "label": row.ProjectName,
                }
            if row.IdBlockSeason is not None:
                block_seasons[row.IdBlockSeason] = {
                    "id": int(row.IdBlockSeason),
                    "label": f"{row.ProjectName or 'Project'} / {row.BSBlockNo or row.IdBlockSeason}",
                }
            if row.BSCropId is not None:
                crops[row.BSCropId] = {
                    "id": int(row.BSCropId),
                    "label": row.CropDescription,
                    "colour": row.CropThemeColor,
                }
            if row.BSVarietyId is not None:
                varieties[row.BSVarietyId] = {
                    "id": int(row.BSVarietyId),
                    "label": row.VarietyDescription,
                }

        return jsonify({
            "success": True,
            "seasons": list(seasons.values()),
            "farms": list(farms.values()),
            "projects": list(projects.values()),
            "block_seasons": list(block_seasons.values()),
            "crops": list(crops.values()),
            "varieties": list(varieties.values()),
        })
    except Exception as ex:
        print("Delivery note report filter error:", ex)
        return jsonify({"success": False, "message": "Could not load report filters"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/kpis", methods=["GET"])
@login_required
def delivery_note_report_kpis():
    _require_view()
    filters = _get_filters()
    where, params = _build_filters(filters)
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            WITH D AS (
                SELECT BS.IdBlockSeason, BS.BSHa,
                       COALESCE(LIN.DelLineWeightKg,0) AS DeliveredKg,
                       COALESCE(LT.DelLineTotalSalesLineWeightKg,0) AS SoldKg,
                       COALESCE(LT.DelLineTotalSalesLineWeightKgInv,0) AS InvoicedKg
                {DELIVERY_FROM}
                WHERE {where}
            )
            SELECT
                SUM(DeliveredKg) AS DeliveredKg,
                SUM(SoldKg) AS SoldKg,
                SUM(InvoicedKg) AS InvoicedKg,
                (SELECT SUM(x.BSHa) FROM (
                    SELECT DISTINCT IdBlockSeason, BSHa FROM D
                    WHERE BSHa IS NOT NULL AND BSHa > 0
                ) x) AS Hectares
            FROM D
            """, tuple(params))
        row = cursor.fetchone()
        delivered = float(row.DeliveredKg or 0)
        hectares = float(row.Hectares or 0)

        chem_where, chem_params = _build_filters(filters, date_alias="C.TxDate")
        cursor.execute(
            f"""
            SELECT -SUM(COALESCE(C.TotalCost,0)) AS ChemicalCost
            FROM rpt._uvChemicalCosts C
            LEFT JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = C.SprayPBlockSeasonId
            LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink = BS.BSProjectId
            WHERE {chem_where}
            """, tuple(chem_params))
        chem = cursor.fetchone()
        chemical = float(chem.ChemicalCost or 0)

        return jsonify({
            "success": True,
            "total_delivered_kg": delivered,
            "yield_per_hectare": delivered / hectares if hectares > 0 else None,
            "total_chemical_expenditure": chemical,
            "chemical_expenditure_per_kg": chemical / delivered if delivered > 0 else None,
            "hectares": hectares,
            "total_sold_kg": float(row.SoldKg or 0),
            "total_invoiced_kg": float(row.InvoicedKg or 0),
        })
    except Exception as ex:
        print("Delivery note report KPI error:", ex)
        return jsonify({"success": False, "message": "Could not calculate KPIs"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/production", methods=["GET"])
@login_required
def delivery_note_report_production():
    _require_view()
    filters = _get_filters()
    where, params = _build_filters(filters)
    group_by = request.args.get("group_by", "project")
    quantity = request.args.get("quantity", "delivered")
    display = request.args.get("display", "total")
    percentage = request.args.get("percentage", "false").lower() in ("true", "1")
    if group_by not in PRODUCTION_GROUPS:
        return jsonify({"success": False, "message": "Invalid grouping"}), 400
    if quantity not in ("delivered", "sold", "invoiced"):
        return jsonify({"success": False, "message": "Invalid quantity"}), 400
    if display not in ("total", "per_hectare"):
        return jsonify({"success": False, "message": "Invalid display mode"}), 400

    _, label_expression, key_expression = PRODUCTION_GROUPS[group_by]
    group_join = PRODUCTION_GROUP_JOINS.get(group_by, "")
    quantity_expression = {
        "delivered": "COALESCE(LIN.DelLineWeightKg,0)",
        "sold": "COALESCE(LT.DelLineTotalSalesLineWeightKg,0)",
        "invoiced": "COALESCE(LT.DelLineTotalSalesLineWeightKgInv,0)",
    }[quantity]
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            WITH D AS (
                SELECT {key_expression} AS CategoryKey,
                       {label_expression} AS Category,
                       BS.IdBlockSeason, BS.BSHa,
                       {quantity_expression} AS QuantityKg
                {DELIVERY_FROM}
                {group_join}
                WHERE {where}
            ),
            A AS (
                SELECT CategoryKey, MAX(Category) AS Category, SUM(QuantityKg) AS QuantityKg
                FROM D GROUP BY CategoryKey
            ),
            H AS (
                SELECT CategoryKey, SUM(BSHa) AS Hectares
                FROM (
                    SELECT DISTINCT CategoryKey, IdBlockSeason, BSHa
                    FROM D WHERE BSHa IS NOT NULL AND BSHa > 0
                ) X GROUP BY CategoryKey
            )
            SELECT A.CategoryKey, A.Category,
                   A.QuantityKg,
                   H.Hectares,
                   CASE WHEN H.Hectares > 0 THEN A.QuantityKg / H.Hectares END AS PerHectare
            FROM A LEFT JOIN H ON H.CategoryKey=A.CategoryKey
            ORDER BY QuantityKg DESC
            """, tuple(params))
        rows = cursor.fetchall()
        total = sum(float(row.QuantityKg or 0) for row in rows)
        items = []
        for row in rows[:25]:
            value = float(row.PerHectare or 0) if display == "per_hectare" else float(row.QuantityKg or 0)
            if percentage:
                value = (float(row.QuantityKg or 0) / total * 100) if total > 0 else 0
            items.append({
                "key": str(row.CategoryKey),
                "label": row.Category,
                "value": value,
                "quantity_kg": float(row.QuantityKg or 0),
                "hectares": float(row.Hectares or 0) if row.Hectares is not None else None,
            })
        return jsonify({"success": True, "items": items, "total": total})
    except Exception as ex:
        print("Delivery note report production error:", ex)
        return jsonify({"success": False, "message": "Could not load production data"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/chemical-efficiency", methods=["GET"])
@login_required
def delivery_note_report_chemical_efficiency():
    _require_view()
    filters = _get_filters()
    delivery_where, delivery_params = _build_filters(filters)
    chem_where, chem_params = _build_filters(filters, date_alias="C.TxDate")
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            WITH Yield AS (
                SELECT BS.IdBlockSeason, BS.BSProjectId,
                       PJT.ProjectName, FM.FarmName, CRP.CropDescription,
                       VAR.VarietyDescription, BS.BSSeasonYear, BS.BSHa,
                       SUM(COALESCE(LIN.DelLineWeightKg,0)) AS DeliveredKg
                {DELIVERY_FROM}
                LEFT JOIN agr.Farm FM ON FM.IdFarm = BS.BSFarmId
                LEFT JOIN agr.Crop CRP ON CRP.IdCrop = BS.BSCropId
                LEFT JOIN agr.Variety VAR ON VAR.IdVariety = BS.BSVarietyId
                WHERE {delivery_where}
                GROUP BY BS.IdBlockSeason, BS.BSProjectId, PJT.ProjectName, FM.FarmName,
                         CRP.CropDescription, VAR.VarietyDescription, BS.BSSeasonYear, BS.BSHa
            ),
            Chemical AS (
                SELECT BS.IdBlockSeason,
                       -SUM(COALESCE(C.TotalCost,0)) AS ChemicalCost
                FROM rpt._uvChemicalCosts C
                JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = C.SprayPBlockSeasonId
                LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink = BS.BSProjectId
                WHERE {chem_where}
                GROUP BY BS.IdBlockSeason
            )
            SELECT Y.*, COALESCE(C.ChemicalCost,0) AS ChemicalCost
            FROM Yield Y LEFT JOIN Chemical C ON C.IdBlockSeason=Y.IdBlockSeason
            """, tuple(delivery_params + chem_params))
        items = []
        for row in cursor.fetchall():
            hectares = float(row.BSHa or 0)
            delivered = float(row.DeliveredKg or 0)
            chemical = float(row.ChemicalCost or 0)
            items.append({
                "block_season_id": int(row.IdBlockSeason),
                "project_id": int(row.BSProjectId or 0),
                "project": row.ProjectName,
                "farm": row.FarmName,
                "crop": row.CropDescription,
                "variety": row.VarietyDescription,
                "season": row.BSSeasonYear,
                "hectares": hectares,
                "chemical_cost": chemical,
                "delivered_kg": delivered,
                "yield_per_hectare": delivered / hectares if hectares > 0 else None,
                "chemical_per_kg": chemical / delivered if delivered > 0 else None,
            })
        return jsonify({"success": True, "items": items})
    except Exception as ex:
        print("Delivery note report chemical efficiency error:", ex)
        return jsonify({"success": False, "message": "Could not load chemical efficiency"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/time-series", methods=["GET"])
@login_required
def delivery_note_report_time_series():
    _require_view()
    filters = _get_filters()
    where, params = _build_filters(filters)
    sold_where, sold_params = _build_filters(filters, date_alias="S.SalesDate")
    invoice_where, invoice_params = _build_filters(filters, date_alias="INV.InvoiceDate")
    interval = request.args.get("interval", "monthly")
    group_by = request.args.get("group_by", "none")
    cumulative = request.args.get("cumulative", "false").lower() in ("true", "1")
    series = _multi_value("series")
    if interval not in ("daily", "weekly", "monthly"):
        return jsonify({"success": False, "message": "Invalid interval"}), 400
    if group_by != "none" and group_by not in PRODUCTION_GROUPS:
        return jsonify({"success": False, "message": "Invalid grouping"}), 400
    if not series:
        series = ["delivered"]
    if any(value not in ("delivered", "sold", "invoiced") for value in series):
        return jsonify({"success": False, "message": "Invalid quantity series"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    grouped_rows = []
    try:
        if group_by == "none":
            group_key_expression = "'all'"
            group_label_expression = "'Overall'"
            group_join = ""
        else:
            _, group_label_expression, group_key_expression = PRODUCTION_GROUPS[group_by]
            group_join = PRODUCTION_GROUP_JOINS.get(group_by, "")
        if interval == "daily":
            period_expression = "CONVERT(varchar(10), HEA.DelDate, 23)"
            sold_period_expression = "CONVERT(varchar(10), S.SalesDate, 23)"
            invoice_period_expression = "CONVERT(varchar(10), INV.InvoiceDate, 23)"
        elif interval == "weekly":
            period_expression = "CONCAT(YEAR(DATEADD(DAY, 26-DATEPART(ISO_WEEK, HEA.DelDate), HEA.DelDate)), '-', RIGHT('0'+CAST(DATEPART(ISO_WEEK, HEA.DelDate) AS varchar(2)),2))"
            sold_period_expression = "CONCAT(YEAR(DATEADD(DAY, 26-DATEPART(ISO_WEEK, S.SalesDate), S.SalesDate)), '-', RIGHT('0'+CAST(DATEPART(ISO_WEEK, S.SalesDate) AS varchar(2)),2))"
            invoice_period_expression = "CONCAT(YEAR(DATEADD(DAY, 26-DATEPART(ISO_WEEK, INV.InvoiceDate), INV.InvoiceDate)), '-', RIGHT('0'+CAST(DATEPART(ISO_WEEK, INV.InvoiceDate) AS varchar(2)),2))"
        else:
            period_expression = "CONVERT(varchar(7), HEA.DelDate, 23)"
            sold_period_expression = "CONVERT(varchar(7), S.SalesDate, 23)"
            invoice_period_expression = "CONVERT(varchar(7), INV.InvoiceDate, 23)"
        if "delivered" in series:
            cursor.execute(
                f"""SELECT {period_expression} AS Period,
                           {group_key_expression} AS GroupKey,
                           {group_label_expression} AS GroupLabel,
                           SUM(COALESCE(LIN.DelLineWeightKg,0)) AS Value
                    {DELIVERY_FROM}
                    {group_join}
                    WHERE {where}
                    GROUP BY {period_expression}, {group_key_expression}, {group_label_expression}
                    ORDER BY Period, GroupLabel""", tuple(params))
            grouped_rows.extend(("delivered", row) for row in cursor.fetchall())
        if "sold" in series:
            cursor.execute(
                f"""SELECT {sold_period_expression} AS Period,
                           {group_key_expression} AS GroupKey,
                           {group_label_expression} AS GroupLabel,
                           SUM(COALESCE(S.WeightKgSold,0)) AS Value
                    FROM mkt._uvMarketSales S
                    JOIN mkt.ZZDeliveryNoteLines LIN ON LIN.DelLineIndex=S.SalesDelLineId
                    JOIN mkt.ZZDeliveryNoteHeader HEA ON HEA.DelIndex=LIN.DelHeaderId
                    JOIN agr.BlockSeasons BS ON BS.IdBlockSeason=LIN.DelLineBlockSeasonId
                    LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink=BS.BSProjectId
                    {group_join}
                    WHERE {sold_where}
                    GROUP BY {sold_period_expression}, {group_key_expression}, {group_label_expression}
                    ORDER BY Period, GroupLabel""", tuple(sold_params))
            grouped_rows.extend(("sold", row) for row in cursor.fetchall())
        if "invoiced" in series:
            invoice_group_join = "" if group_by in ("product", "class", "mass", "size", "brand") else group_join
            cursor.execute(
                f"""SELECT {invoice_period_expression} AS Period,
                           {group_key_expression} AS GroupKey,
                           {group_label_expression} AS GroupLabel,
                           SUM(COALESCE(INV.SalesQty,0)*COALESCE(PT.WeightKgPerUnit,0)) AS Value
                    FROM mkt._uvMarketInvoiceLines INV
                    JOIN mkt.ZZDeliveryNoteHeader HEA ON HEA.DelIndex=INV.InvoiceDelNoteId
                    JOIN mkt.ZZDeliveryNoteLines LIN ON LIN.DelHeaderId=HEA.DelIndex AND LIN.DelLineStockId=INV.SalesStockId
                    LEFT JOIN mkt._uvMarketProduct PT ON PT.StockLink=LIN.DelLineStockId
                    JOIN agr.BlockSeasons BS ON BS.IdBlockSeason=LIN.DelLineBlockSeasonId
                    LEFT JOIN cmn._uvProject PJT ON PJT.ProjectLink=BS.BSProjectId
                    {invoice_group_join}
                    WHERE {invoice_where}
                    GROUP BY {invoice_period_expression}, {group_key_expression}, {group_label_expression}
                    ORDER BY Period, GroupLabel""", tuple(invoice_params))
            grouped_rows.extend(("invoiced", row) for row in cursor.fetchall())

        periods = sorted({row.Period for _, row in grouped_rows})
        groups = {}
        values_by_series_group = {}
        series_labels = {
            "delivered": "Delivered kg",
            "sold": "Sold kg",
            "invoiced": "Invoiced kg",
        }
        for series_name, row in grouped_rows:
            group_key = str(row.GroupKey) if row.GroupKey is not None else "__null__"
            groups[group_key] = row.GroupLabel
            series_group = (series_name, group_key)
            values_by_series_group.setdefault(series_group, {})[row.Period] = float(row.Value or 0)

        output = []
        for (series_name, group_key), period_values in values_by_series_group.items():
            group_label = groups[group_key]
            values = [period_values.get(period, 0) for period in periods]
            if cumulative:
                running = 0
                values = [(running := running + value) for value in values]
            output.append({
                "name": series_labels[series_name] if group_by == "none" else f"{series_labels[series_name]} - {group_label}",
                "series": series_name,
                "group_key": group_key,
                "group_label": group_label,
                "data": values,
            })
        return jsonify({"success": True, "labels": periods, "datasets": output, "group_by": group_by})
    except Exception as ex:
        print("Delivery note report time series error:", ex)
        return jsonify({"success": False, "message": "Could not load time series"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/project/<int:block_season_id>", methods=["GET"])
@login_required
def delivery_note_report_project(block_season_id):
    _require_view()
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            SELECT BS.IdBlockSeason, PJT.ProjectName, PJT.MainProjectName,
                   FM.FarmName, CRP.CropDescription, VAR.VarietyDescription,
                   BS.BSSeasonYear, BS.BSHa, BS.BSPlantDate, BS.BSHarvestDate,
                   SUM(COALESCE(LIN.DelLineWeightKg,0)) AS DeliveredKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKg,0)) AS SoldKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKgInv,0)) AS InvoicedKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKgDestr,0)) AS DestroyedKg,
                   SUM(COALESCE(LT.DelLineTotalSalesGrossAmnt,0)) AS GrossSales,
                   SUM(COALESCE(LT.DelLineTotalSalesNettAmnt,0)) AS NettSales
            {DELIVERY_FROM}
            LEFT JOIN agr.Farm FM ON FM.IdFarm = BS.BSFarmId
            LEFT JOIN agr.Crop CRP ON CRP.IdCrop = BS.BSCropId
            LEFT JOIN agr.Variety VAR ON VAR.IdVariety = BS.BSVarietyId
            WHERE BS.IdBlockSeason = ?
            GROUP BY BS.IdBlockSeason, PJT.ProjectName, PJT.MainProjectName,
                     FM.FarmName, CRP.CropDescription, VAR.VarietyDescription,
                     BS.BSSeasonYear, BS.BSHa, BS.BSPlantDate, BS.BSHarvestDate
            """, (block_season_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "BlockSeason not found"}), 404

        cursor.execute(
            f"""
            SELECT -SUM(COALESCE(C.TotalCost,0)) AS ChemicalCost
            FROM rpt._uvChemicalCosts C
            WHERE C.SprayPBlockSeasonId=?
            """, (block_season_id,))
        chemical = cursor.fetchone()
        hectares = float(row.BSHa or 0)
        delivered = float(row.DeliveredKg or 0)
        chemical_cost = float(chemical.ChemicalCost or 0)
        return jsonify({
            "success": True,
            "project": row.ProjectName,
            "main_production_unit": row.MainProjectName,
            "farm": row.FarmName,
            "crop": row.CropDescription,
            "variety": row.VarietyDescription,
            "season": row.BSSeasonYear,
            "hectares": hectares,
            "plant_date": _json_safe(row.BSPlantDate),
            "harvest_date": _json_safe(row.BSHarvestDate),
            "delivered_kg": delivered,
            "sold_kg": float(row.SoldKg or 0),
            "invoiced_kg": float(row.InvoicedKg or 0),
            "destroyed_kg": float(row.DestroyedKg or 0),
            "yield_per_hectare": delivered / hectares if hectares > 0 else None,
            "chemical_cost": chemical_cost,
            "chemical_per_hectare": chemical_cost / hectares if hectares > 0 else None,
            "chemical_per_kg": chemical_cost / delivered if delivered > 0 else None,
            "gross_sales": float(row.GrossSales or 0),
            "nett_sales": float(row.NettSales or 0),
        })
    except Exception as ex:
        print("Delivery note report project detail error:", ex)
        return jsonify({"success": False, "message": "Could not load project detail"}), 500
    finally:
        close_db_connection(conn, cursor)


@report_bp.route("/api/delivery-note-report/export", methods=["GET"])
@login_required
def delivery_note_report_export():
    _require_view()
    filters = _get_filters()
    where, params = _build_filters(filters)
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            SELECT PJT.ProjectName, FM.FarmName, CRP.CropDescription, VAR.VarietyDescription,
                   BS.BSSeasonYear, BS.IdBlockSeason, BS.BSHa, BS.BSPlantDate, BS.BSHarvestDate,
                   SUM(COALESCE(LIN.DelLineWeightKg,0)) AS DeliveredKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKg,0)) AS SoldKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKgInv,0)) AS InvoicedKg,
                   SUM(COALESCE(LT.DelLineTotalSalesLineWeightKgDestr,0)) AS DestroyedKg
            {DELIVERY_FROM}
            LEFT JOIN agr.Farm FM ON FM.IdFarm = BS.BSFarmId
            LEFT JOIN agr.Crop CRP ON CRP.IdCrop = BS.BSCropId
            LEFT JOIN agr.Variety VAR ON VAR.IdVariety = BS.BSVarietyId
            WHERE {where}
            GROUP BY PJT.ProjectName, FM.FarmName, CRP.CropDescription, VAR.VarietyDescription,
                     BS.BSSeasonYear, BS.IdBlockSeason, BS.BSHa, BS.BSPlantDate, BS.BSHarvestDate
            ORDER BY PJT.ProjectName
            """, tuple(params))
        rows = cursor.fetchall()
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Production summary"
        headers = ["Project", "Farm", "Crop", "Variety", "Season", "BlockSeason", "Hectares",
                   "Plant date", "Harvest date", "Delivered kg", "Sold kg", "Invoiced kg",
                   "Destroyed kg", "Yield per hectare"]
        sheet.append(headers)
        for row in rows:
            hectares = float(row.BSHa or 0)
            delivered = float(row.DeliveredKg or 0)
            sheet.append([
                row.ProjectName, row.FarmName, row.CropDescription, row.VarietyDescription,
                row.BSSeasonYear, int(row.IdBlockSeason), hectares,
                _json_safe(row.BSPlantDate), _json_safe(row.BSHarvestDate),
                delivered, float(row.SoldKg or 0), float(row.InvoicedKg or 0),
                float(row.DestroyedKg or 0),
                delivered / hectares if hectares > 0 else None,
            ])
        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="delivery-note-report.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as ex:
        print("Delivery note report export error:", ex)
        return jsonify({"success": False, "message": "Could not export report"}), 500
    finally:
        close_db_connection(conn, cursor)
