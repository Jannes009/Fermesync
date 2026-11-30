from datetime import datetime
import math
import re

from flask import abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from Agri.budgeting_utils import (
    budget_line_total_cost,
    calculate_week_start,
    effective_budget_hectares,
    format_iso_week_label,
)
from Core.auth import create_db_connection
from . import agri_bp
from .budgeting_common import (
    _fetch_stock_catalog,
    _fetch_template_lines,
    _format_date,
    _format_timestamp,
    _has_budget_permission,
    _sql_date_parameter,
)



def _fetch_project_budget_lines(conn, budget_id):
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT L.IdProjectBudgetLine, L.PBLinProjectBudgetId, L.PBLinRelationalWeek, L.PBLinWeekStartDate,
               L.PBLinStockId, L.PBLinQuantityPerHa, L.PBLinBudgetUnitPrice,
               I.StockCode, I.StockDescription
        FROM agr.ProjectBudgetLines L
        LEFT JOIN cmn._uvStockItems I ON I.StockLink = L.PBLinStockId
        WHERE L.PBLinProjectBudgetId = ?
        ORDER BY L.PBLinRelationalWeek, I.StockDescription
        """,
        (budget_id,),
    )
    rows = cursor.fetchall()
    return [
        {
            "id": row.IdProjectBudgetLine,
            "stock_id": row.PBLinStockId,
            "relational_week": row.PBLinRelationalWeek,
            "week_start_date": row.PBLinWeekStartDate,
            "quantity_per_ha": float(row.PBLinQuantityPerHa or 0),
            "unit_price": float(row.PBLinBudgetUnitPrice or 0),
            "stock_code": row.StockCode,
            "stock_description": row.StockDescription,
            "calendar_week": format_iso_week_label(row.PBLinWeekStartDate) if row.PBLinWeekStartDate else "-",
        }
        for row in rows
    ]


def _project_budget_total(budget_ha, unit_price, quantity_per_ha):
    return budget_line_total_cost(quantity_per_ha, budget_ha, unit_price)


def _parse_relational_week(value):
    if isinstance(value, bool):
        raise ValueError("Relational weeks must be whole numbers.")
    if isinstance(value, int):
        relational_week = value
    elif isinstance(value, str) and re.fullmatch(r"-?\d+", value.strip()):
        relational_week = int(value.strip())
    else:
        raise ValueError("Relational weeks must be whole numbers.")
    if relational_week < -5200 or relational_week > 5200:
        raise ValueError("Relational weeks must be between -5200 and 5200.")
    return relational_week


@agri_bp.route("/budgets")
@login_required
def budgets_overview():
    can_view_templates = _has_budget_permission("BUDGET_VIEW", "BUDGET_TEMPLATE_MANAGE")
    can_view_projects = _has_budget_permission("BUDGET_VIEW", "BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE")
    if not can_view_templates and not can_view_projects:
        abort(403)

    conn = create_db_connection()
    cursor = conn.cursor()
    templates = []
    budgets = []
    try:
        if can_view_templates:
            cursor.execute(
                """
        SELECT T.IdBudgetTemplate, T.BTPDescription, C.CropDescription,
               T.BTPIsActive, T.BTPCreatedAt, T.BTPModifiedAt,
               U1.UserName AS CreatedByName, U2.UserName AS ModifiedByName,
               COUNT(L.IdBTPLine) AS ProductCount,
               COUNT(DISTINCT L.BTPLinRelationalWeek) AS WeekCount
        FROM agr.BudgetTemplates T
        LEFT JOIN agr.Crop C ON C.IdCrop = T.BTPCropId
        LEFT JOIN users.Users U1 ON U1.id = T.BTPCreatedBy
        LEFT JOIN users.Users U2 ON U2.id = T.BTPModifiedBy
        LEFT JOIN agr.BudgetTemplateLines L ON L.BTPLinBudgetTemplateId = T.IdBudgetTemplate
        GROUP BY T.IdBudgetTemplate, T.BTPDescription, C.CropDescription,
                 T.BTPIsActive, T.BTPCreatedAt, T.BTPModifiedAt,
                 U1.UserName, U2.UserName
        ORDER BY T.BTPModifiedAt DESC, T.IdBudgetTemplate DESC
                """
            )
            templates = [
                {
                    "id": row.IdBudgetTemplate,
                    "description": row.BTPDescription,
                    "crop": row.CropDescription or "-",
                    "product_count": int(row.ProductCount or 0),
                    "week_count": int(row.WeekCount or 0),
                    "created_by": row.CreatedByName or "-",
                    "modified_at": _format_timestamp(row.BTPModifiedAt),
                    "is_active": bool(row.BTPIsActive),
                    "status": "Active" if row.BTPIsActive else "Inactive",
                }
                for row in cursor.fetchall()
            ]

        if can_view_projects:
            project_groups = list(current_user.projects or [])
            if not project_groups:
                project_groups = [-1]
            group_placeholders = ",".join("?" for _ in project_groups)
            cursor.execute(
                f"""
                SELECT BS.IdBlockSeason, BS.BSProjectId, BS.BSSeasonYear,
                       PRJ.ProjectName, PRJ.ProjectCode, C.CropDescription,
                       BS.BSPlantDate, BS.BSHa AS ProjectHa,
                       B.IdProjectBudget, B.PBPlantingDate, B.PBBudgetHa, B.PBStatus,
                       T.BTPDescription,
                       SUM(L.PBLinQuantityPerHa * L.PBLinBudgetUnitPrice * COALESCE(B.PBBudgetHa, BS.BSHa, 0)) AS TotalBudget
                FROM cmn._uvProject PRJ
                JOIN agr.BlockSeasons BS ON BS.BSProjectId = PRJ.ProjectLink
                LEFT JOIN agr.Crop C ON C.IdCrop = BS.BSCropId
                LEFT JOIN agr.ProjectBudgets B ON B.PBBlockSeasonId = BS.IdBlockSeason
                LEFT JOIN agr.BudgetTemplates T ON T.IdBudgetTemplate = B.PBBudgetTemplateId
                LEFT JOIN agr.ProjectBudgetLines L ON L.PBLinProjectBudgetId = B.IdProjectBudget
                WHERE PRJ.MainProjectLink IN ({group_placeholders})
                GROUP BY BS.IdBlockSeason, BS.BSProjectId, BS.BSSeasonYear,
                         PRJ.ProjectName, PRJ.ProjectCode, C.CropDescription,
                         BS.BSPlantDate, BS.BSHa, B.IdProjectBudget, B.PBPlantingDate,
                         B.PBBudgetHa, B.PBStatus, T.BTPDescription, BS.BSBlockNo
                ORDER BY PRJ.ProjectCode, BS.BSSeasonYear DESC, BS.BSBlockNo
                """,
                project_groups,
            )
            budgets = [
                {
                    "id": row.IdProjectBudget,
                    "block_season_id": row.IdBlockSeason,
                    "project_id": row.BSProjectId,
                    "project_name": row.ProjectName or row.ProjectCode or "-",
                    "season_year": row.BSSeasonYear,
                    "crop": row.CropDescription or "-",
                    "planting_date": _format_date(row.PBPlantingDate or row.BSPlantDate),
                    "project_ha": float(row.ProjectHa or 0),
                    "budget_ha": effective_budget_hectares(row.PBBudgetHa, row.ProjectHa) if row.IdProjectBudget else None,
                    "template": row.BTPDescription or "-",
                    "status": row.PBStatus or "Not budgeted",
                    "total_budget": float(row.TotalBudget or 0),
                }
                for row in cursor.fetchall()
            ]
    finally:
        conn.close()

    requested_tab = request.args.get("tab")
    if requested_tab == "projects" and can_view_projects:
        active_tab = "projects"
    elif requested_tab == "templates" and can_view_templates:
        active_tab = "templates"
    else:
        active_tab = "templates" if can_view_templates else "projects"
    permissions = set(current_user.permissions or [])
    return render_template(
        "budget_templates.html",
        templates=templates,
        budgets=budgets,
        active_tab=active_tab,
        can_create_template=bool(permissions.intersection({"AGR_MAIN", "BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"})),
        can_edit_template=bool(permissions.intersection({"AGR_MAIN", "BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"})),
        can_create_budget=bool(permissions.intersection({"AGR_MAIN", "BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"})),
        can_edit_budget=bool(permissions.intersection({"AGR_MAIN", "BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"})),
        can_view_templates=can_view_templates,
        can_view_projects=can_view_projects,
    )


@agri_bp.route("/project-budgets")
@login_required
def project_budgets():
    return redirect(url_for("agri.budgets_overview", tab="projects"))


@agri_bp.route("/project-budget/create/<int:block_season_id>", methods=["GET", "POST"])
@login_required
def create_project_budget(block_season_id):
    if not _has_budget_permission("BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    projects = list(current_user.projects or [])
    if not projects:
        abort(404)

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join("?" for _ in projects)
        cursor.execute(
            f"""
            SELECT PRJ.ProjectName, PRJ.ProjectCode, BS.BSProjectId, BS.BSSeasonYear,
                   BS.BSCropId, C.CropDescription, BS.BSPlantDate, BS.BSHa, BS.BSFarmId
            FROM cmn._uvProject PRJ
            JOIN agr.BlockSeasons BS ON BS.BSProjectId = PRJ.ProjectLink
            LEFT JOIN agr.Crop C ON C.IdCrop = BS.BSCropId
            WHERE BS.IdBlockSeason = ? AND PRJ.ActiveProject = 1
              AND PRJ.MainProjectLink IN ({placeholders})
            """,
            [block_season_id, *projects],
        )
        project = cursor.fetchone()
        if not project:
            abort(404)
        active_templates = cursor.execute(
            """
            SELECT IdBudgetTemplate, BTPDescription
            FROM agr.BudgetTemplates
            WHERE BTPIsActive = 1 AND BTPCropId = ?
            ORDER BY BTPDescription
            """,
            (project.BSCropId,),
        ).fetchall()
        existing_budget = cursor.execute(
            "SELECT IdProjectBudget FROM agr.ProjectBudgets WHERE PBBlockSeasonId = ?",
            (block_season_id,),
        ).fetchone()
        if existing_budget:
            return redirect(url_for("agri.edit_project_budget", budget_id=existing_budget.IdProjectBudget))
        if request.method == "POST":
            template_id = request.form.get("template_id")
            if not template_id or not template_id.isdigit():
                abort(400, description="Select an active budget template for this project's crop.")
            selected_template = cursor.execute(
                """
                SELECT IdBudgetTemplate
                FROM agr.BudgetTemplates
                WHERE IdBudgetTemplate = ? AND BTPCropId = ? AND BTPIsActive = 1
                """,
                (int(template_id), project.BSCropId),
            ).fetchone()
            if not selected_template:
                abort(400, description="The selected template is not active for this project's crop.")
            status = "Active" if request.form.get("is_active", "on") == "on" else "Inactive"
            return _create_project_budget_from_template(
                block_season_id,
                int(template_id),
                status,
            )

        return render_template(
            "project_budget_create.html",
            project={
                "id": block_season_id,
                "season_year": project.BSSeasonYear,
                "name": project.ProjectName,
                "code": project.ProjectCode,
                "crop": project.CropDescription or "-",
                "planting_date": _format_date(project.BSPlantDate),
                "hectares": float(project.BSHa or 0),
            },
            templates=[{"id": row.IdBudgetTemplate, "description": row.BTPDescription} for row in active_templates],
        )
    finally:
        conn.close()


@agri_bp.route("/project-budget/<int:budget_id>", methods=["GET"])
@login_required
def edit_project_budget(budget_id):
    if not _has_budget_permission("BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
                 SELECT B.IdProjectBudget, B.PBBlockSeasonId, B.PBPlantingDate, B.PBBudgetHa, B.PBStatus,
                     B.PBBudgetTemplateId, T.BTPDescription,
                     PRJ.ProjectName, PRJ.ProjectCode, BS.BSProjectId, BS.BSSeasonYear,
                     BS.BSCropId, BS.BSPlantDate, BS.BSHa, C.CropDescription
            FROM agr.ProjectBudgets B
            JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = B.PBBlockSeasonId
            LEFT JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            LEFT JOIN agr.Crop C ON C.IdCrop = BS.BSCropId
            LEFT JOIN agr.BudgetTemplates T ON T.IdBudgetTemplate = B.PBBudgetTemplateId
            WHERE B.IdProjectBudget = ?
            """,
            (budget_id,),
        )
        budget = cursor.fetchone()
        if not budget:
            abort(404)
        lines = _fetch_project_budget_lines(conn, budget_id)
        catalog = _fetch_stock_catalog(conn, budget.BSCropId) if budget.BSCropId else []
        saved_weeks = {
            int(line["relational_week"])
            for line in lines
            if line["relational_week"] is not None
            }
        budget_ha = effective_budget_hectares(budget.PBBudgetHa, budget.BSHa)
        planting_date = budget.BSPlantDate or budget.PBPlantingDate
        weeks = []
        for relational_week in sorted(saved_weeks):
            week_start = calculate_week_start(planting_date, relational_week)
            weeks.append({
                "relational_week": relational_week,
                "week_start": _sql_date_parameter(week_start),
                "calendar_week": format_iso_week_label(week_start),
            })

        lines_by_stock = {}
        for line in lines:
            if line["relational_week"] is None:
                continue
            stock_key = str(line["stock_id"])
            week_key = str(int(line["relational_week"]))
            product = lines_by_stock.setdefault(stock_key, {"values": {}, "prices": {}})
            product["values"][week_key] = float(line["quantity_per_ha"] or 0) * budget_ha
            product["prices"][week_key] = float(line["unit_price"] or 0)
        products = []
        for item in catalog:
            line_data = lines_by_stock.get(str(item["id"]), {"values": {}, "prices": {}})
            products.append({
                "stock_id": item["id"],
                "stock_code": item["code"],
                "stock_description": item["name"] or item["description"],
                "product_type": item["type"],
                "crop_description": item["crop_description"],
                "catalog_price": item["unit_price"],
                "prices": line_data["prices"],
                "values": line_data["values"],
            })
        project_ha = float(budget.BSHa or 0)
        total_per_ha = sum(
            float(line["quantity_per_ha"] or 0) * float(line["unit_price"] or 0)
            for line in lines
        )
        total_budget = sum(
            float(quantity or 0) * float(product["prices"][week])
            for product in products
            for week, quantity in product["values"].items()
            if week in product["prices"]
        )
        is_active = str(budget.PBStatus or "Active").strip().lower() not in {"inactive", "0", "false"}
        return render_template(
            "project_budget_editor.html",
            budget={
                "id": budget.IdProjectBudget,
                "block_season_id": budget.PBBlockSeasonId,
                "project_id": budget.BSProjectId,
                "project_name": budget.ProjectName or budget.ProjectCode or "-",
                "season_year": budget.BSSeasonYear,
                "crop": budget.CropDescription or "-",
                "planting_date": _format_date(planting_date),
                "project_ha": project_ha,
                "budget_ha": budget_ha,
                "is_active": is_active,
                "template": budget.BTPDescription or "-",
            },
            products=products,
            weeks=weeks,
            total_per_ha=total_per_ha,
            total_budget=total_budget,
        )
    finally:
        conn.close()


@agri_bp.route("/project-budget/<int:budget_id>/save", methods=["POST"])
@login_required
def save_project_budget(budget_id):
    if not _has_budget_permission("BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "message": "The budget payload is invalid."}), 400
    active_value = payload.get("is_active", True)
    if not isinstance(active_value, bool):
        return jsonify({"success": False, "message": "Budget status must be active or inactive."}), 400
    status = "Active" if active_value else "Inactive"
    if "lines" not in payload:
        return jsonify({"success": False, "message": "Budget lines are required."}), 400
    lines = payload["lines"]
    if not isinstance(lines, list):
        return jsonify({"success": False, "message": "Budget lines must be a list."}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT B.PBBudgetHa, B.PBPlantingDate, BS.BSPlantDate, BS.BSCropId, BS.BSHa
            FROM agr.ProjectBudgets B
            JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = B.PBBlockSeasonId
            WHERE B.IdProjectBudget = ?
            """,
            (budget_id,),
        )
        budget = cursor.fetchone()
        if not budget:
            return jsonify({"success": False, "message": "Budget not found."}), 404
        planting_date = budget.BSPlantDate or budget.PBPlantingDate
        budget_ha = effective_budget_hectares(budget.PBBudgetHa, budget.BSHa)
        if not math.isfinite(budget_ha) or budget_ha < 0:
            return jsonify({
                "success": False,
                "message": "Budgeted hectares must be a valid non-negative number.",
            }), 400

        catalog = _fetch_stock_catalog(conn, budget.BSCropId) if budget.BSCropId else []
        catalog_by_id = {int(item["id"]): item for item in catalog}
        requested_weeks = payload.get("weeks")
        if requested_weeks is None:
            requested_weeks = [
                item.get("relational_week")
                for item in lines
                if isinstance(item, dict) and "relational_week" in item
            ]
        if not isinstance(requested_weeks, list):
            return jsonify({"success": False, "message": "Budget weeks must be a list."}), 400
        try:
            validated_weeks = [_parse_relational_week(value) for value in requested_weeks]
        except (TypeError, ValueError) as exc:
            return jsonify({"success": False, "message": str(exc)}), 400
        if len(validated_weeks) != len(set(validated_weeks)):
            return jsonify({"success": False, "message": "A relational week can only be added once."}), 400

        week_start_dates = {}
        try:
            for relational_week in validated_weeks:
                week_start = calculate_week_start(planting_date, relational_week)
                if week_start is None:
                    return jsonify({"success": False, "message": "A valid planting date is required to save budget weeks."}), 400
                week_start_dates[relational_week] = _sql_date_parameter(week_start)
        except (OverflowError, ValueError) as exc:
            return jsonify({"success": False, "message": f"Unable to calculate a budget week date: {exc}"}), 400

        validated_lines = []
        seen_lines = set()
        for item in lines:
            try:
                if not isinstance(item, dict):
                    raise ValueError
                raw_stock_id = item.get("stock_id")
                if isinstance(raw_stock_id, int) and not isinstance(raw_stock_id, bool):
                    stock_id = raw_stock_id
                elif isinstance(raw_stock_id, str) and re.fullmatch(r"\d+", raw_stock_id.strip()):
                    stock_id = int(raw_stock_id.strip())
                else:
                    raise ValueError
                if stock_id <= 0:
                    raise ValueError
                relational_week = _parse_relational_week(item.get("relational_week"))
                raw_quantity = item.get("total_quantity")
                if isinstance(raw_quantity, bool):
                    raise ValueError
                total_quantity = float(raw_quantity)
                if not math.isfinite(total_quantity):
                    raise ValueError
            except (TypeError, ValueError, AttributeError):
                return jsonify({"success": False, "message": "A budget line contains invalid values."}), 400
            if stock_id not in catalog_by_id:
                return jsonify({"success": False, "message": "A product is not linked to this project's crop."}), 400
            if relational_week not in week_start_dates:
                return jsonify({"success": False, "message": "Every product line must belong to a saved budget week."}), 400
            if total_quantity < 0:
                return jsonify({"success": False, "message": "Total quantities cannot be negative."}), 400
            if budget_ha == 0:
                if total_quantity > 0:
                    return jsonify({
                        "success": False,
                        "message": "Budgeted hectares must be greater than zero before saving quantities.",
                    }), 400
                quantity_per_ha = 0
            else:
                quantity_per_ha = total_quantity / budget_ha
                if not math.isfinite(quantity_per_ha):
                    return jsonify({"success": False, "message": "A total quantity is too large to save."}), 400
            line_key = (stock_id, relational_week)
            if line_key in seen_lines:
                return jsonify({"success": False, "message": "A product can only appear once in each week."}), 400
            seen_lines.add(line_key)
            if total_quantity > 0:
                validated_lines.append((stock_id, relational_week, quantity_per_ha))

        cursor.execute(
            """
            SELECT PBLinStockId, PBLinRelationalWeek, PBLinBudgetUnitPrice
            FROM agr.ProjectBudgetLines
            WHERE PBLinProjectBudgetId = ?
            """,
            (budget_id,),
        )
        existing_prices = {
            (int(row.PBLinStockId), int(row.PBLinRelationalWeek)): float(row.PBLinBudgetUnitPrice or 0)
            for row in cursor.fetchall()
            if row.PBLinStockId is not None and row.PBLinRelationalWeek is not None
        }

        if budget_ha == 0:
            existing_line_weeks = {week for _, week in existing_prices}
            if not existing_line_weeks.issubset(set(validated_weeks)):
                return jsonify({
                    "success": False,
                    "message": "Weeks containing saved products cannot be removed while budgeted hectares are zero.",
                }), 400
            cursor.execute(
                """
                UPDATE agr.ProjectBudgets
                SET PBBudgetHa = ?, PBStatus = ?, PBModifiedBy = ?, PBModifiedAt = GETDATE()
                WHERE IdProjectBudget = ?
                """,
                (budget_ha, status, current_user.id, budget_id),
            )
            conn.commit()
            return jsonify({"success": True, "message": "Budget saved"})

        cursor.execute(
            """
            UPDATE agr.ProjectBudgets
            SET PBBudgetHa = ?, PBStatus = ?, PBModifiedBy = ?, PBModifiedAt = GETDATE()
            WHERE IdProjectBudget = ?
            """,
            (budget_ha, status, current_user.id, budget_id),
        )
        cursor.execute("DELETE FROM agr.ProjectBudgetLines WHERE PBLinProjectBudgetId = ?", (budget_id,))
        for stock_id, relational_week, quantity_per_ha in validated_lines:
            price_key = (stock_id, relational_week)
            unit_price = existing_prices.get(price_key, float(catalog_by_id[stock_id]["unit_price"] or 0))
            cursor.execute(
                """
                INSERT INTO agr.ProjectBudgetLines
                (PBLinProjectBudgetId, PBLinRelationalWeek, PBLinWeekStartDate, PBLinStockId, PBLinQuantityPerHa, PBLinBudgetUnitPrice)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    budget_id,
                    relational_week,
                    week_start_dates[relational_week],
                    stock_id,
                    quantity_per_ha,
                    unit_price,
                ),
            )
        conn.commit()
        return jsonify({"success": True, "message": "Budget saved"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"success": False, "message": str(exc)}), 400
    finally:
        conn.close()


@agri_bp.route("/project-budget/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete_project_budget(budget_id):
    if not _has_budget_permission("BUDGET_MANAGE", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM agr.ProjectBudgetLines WHERE PBLinProjectBudgetId = ?", (budget_id,))
        cursor.execute("DELETE FROM agr.ProjectBudgets WHERE IdProjectBudget = ?", (budget_id,))
        conn.commit()
        return jsonify({"success": True})
    finally:
        conn.close()


def _create_project_budget_from_template(block_season_id, template_id, status):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT PBBlockSeasonId FROM agr.ProjectBudgets WHERE PBBlockSeasonId = ?",
            (block_season_id,),
        )
        if cursor.fetchone():
            return redirect(url_for("agri.project_budgets"))

        cursor.execute(
            """
            SELECT PRJ.ProjectName, PRJ.ProjectCode, BS.BSProjectId, BS.BSPlantDate, BS.BSHa
            FROM agr.BlockSeasons BS
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ? AND PRJ.ActiveProject = 1
            """,
            (block_season_id,),
        )
        project = cursor.fetchone()
        if not project:
            abort(404)
        planting_date = project.BSPlantDate or datetime.now().date().isoformat()
        cursor.execute(
            """
            INSERT INTO agr.ProjectBudgets
            (PBBlockSeasonId, PBPlantingDate, PBBudgetHa, PBStatus, PBBudgetTemplateId, PBCreatedBy, PBCreatedAt, PBModifiedBy, PBModifiedAt)
            OUTPUT INSERTED.IdProjectBudget
            VALUES (?, ?, ?, ?, ?, ?, GETDATE(), ?, GETDATE())
            """,
            (block_season_id, planting_date, float(project.BSHa or 0), status, template_id, current_user.id, current_user.id),
        )
        budget_id = cursor.fetchone()[0]
        template_lines = _fetch_template_lines(conn, template_id)
        for line in template_lines:
            stock_id = line["stock_id"]
            if stock_id in (None, ""):
                continue
            unit_price = _lookup_stock_unit_price(conn, stock_id)
            cursor.execute(
                """
                INSERT INTO agr.ProjectBudgetLines
                (PBLinProjectBudgetId, PBLinRelationalWeek, PBLinWeekStartDate, PBLinStockId, PBLinQuantityPerHa, PBLinBudgetUnitPrice)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    budget_id,
                    line["relational_week"],
                    _sql_date_parameter(calculate_week_start(planting_date, line["relational_week"])),
                    stock_id,
                    line["quantity_per_ha"],
                    unit_price,
                ),
            )
        conn.commit()
        return redirect(url_for("agri.edit_project_budget", budget_id=budget_id))
    except Exception as exc:
        conn.rollback()
        return redirect(url_for("agri.project_budgets"))
    finally:
        conn.close()


def _lookup_stock_unit_price(conn, stock_id):
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT TOP 1 AverageCost, LastGRVCost
        FROM cmn._uvStockCosts
        WHERE StockID = ?
        ORDER BY StockID
        """,
        (stock_id,),
    )
    row = cursor.fetchone()
    if row:
        if row.LastGRVCost is not None:
            return float(row.LastGRVCost)
        if row.AverageCost is not None:
            return float(row.AverageCost)
    return 0.0
