from flask import render_template, request, redirect, url_for, jsonify, abort
from flask_login import login_required, current_user
from Core.auth import create_db_connection
from Agri.budgeting_utils import (
    budget_line_total_cost,
    budget_week_periods,
    calculate_week_start,
    effective_budget_hectares,
    expense_value_from_transaction_sign,
    format_iso_week_label,
)
from . import agri_bp
from .budgeting_common import _has_budget_permission
from datetime import datetime, timedelta
from decimal import Decimal
import math

SPRAY_DESCRIPTION_MAX_LENGTH = 50


def _spray_description_validation_error(description):
    if not description:
        return "Spray description is required"
    if len(description) > SPRAY_DESCRIPTION_MAX_LENGTH:
        return f"Spray description must be {SPRAY_DESCRIPTION_MAX_LENGTH} characters or fewer"
    return None


@agri_bp.route("/spray-recommendation/create", methods=["GET"])
@login_required
def create_spray_recommendation():
    if "SPRAY_REC_CREATE" not in current_user.permissions:
        abort(403)

    return render_template(
        "spray_recommendation.html",
        can_view_budget=_has_budget_permission(
            "BUDGET_VIEW", "BUDGET_CREATE", "BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"
        ),
    )


@agri_bp.route("/spray-recommendation/budget-summary", methods=["GET"])
@login_required
def spray_recommendation_budget_summary():
    if "SPRAY_REC_CREATE" not in current_user.permissions:
        abort(403)
    if not _has_budget_permission(
        "BUDGET_VIEW", "BUDGET_CREATE", "BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"
    ):
        abort(403)

    date_value = request.args.get("date", "")
    try:
        selected_date = datetime.strptime(date_value, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"success": False, "message": "A valid spray date is required."}), 400

    project_values = request.args.getlist("project_ids")
    try:
        project_ids = list(dict.fromkeys(int(value) for value in project_values))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Project IDs must be whole numbers."}), 400
    if not project_ids or any(project_id <= 0 for project_id in project_ids):
        return jsonify({"success": False, "message": "Select at least one valid project."}), 400
    if len(project_ids) > 50:
        return jsonify({"success": False, "message": "Select no more than 50 projects."}), 400

    project_groups = list(current_user.projects or [])
    warehouse_ids = list(current_user.warehouses or [])
    if not project_groups or not warehouse_ids:
        abort(404)

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        project_placeholders = ",".join("?" for _ in project_ids)
        group_placeholders = ",".join("?" for _ in project_groups)
        warehouse_placeholders = ",".join("?" for _ in warehouse_ids)
        cursor.execute(
            f"""
            SELECT DISTINCT PRJ.ProjectLink, PRJ.ProjectCode, PA.ProjAttrCropId,
                   PA.ProjAttrHa AS ProjectHa, PA.ProjAttrPlantDate,
                   B.IdProjectBudget, B.PBBudgetHa, B.PBPlantingDate
            FROM cmn._uvProject PRJ
            JOIN agr.ProjectAttributes PA ON PA.ProjAttrProjectId = PRJ.ProjectLink
            LEFT JOIN agr.ProjectBudgets B ON B.PBProjectId = PRJ.ProjectLink
            WHERE PRJ.ProjectLink IN ({project_placeholders})
              AND PRJ.MainProjectLink IN ({group_placeholders})
              AND PA.ProjAttrWhseId IN ({warehouse_placeholders})
              AND PA.ProjAttrIsActive = 1
            """,
            [*project_ids, *project_groups, *warehouse_ids],
        )
        project_rows = cursor.fetchall()
        if len({row.ProjectLink for row in project_rows}) != len(project_ids):
            abort(404)

        budgets_by_project = {
            row.ProjectLink: {
                "project_code": row.ProjectCode or str(row.ProjectLink),
                "crop_id": row.ProjAttrCropId,
                "project_hectares": float(row.ProjectHa or 0),
                "budget_id": row.IdProjectBudget,
                "budget_hectares": effective_budget_hectares(row.PBBudgetHa, row.ProjectHa),
                "planting_date": row.PBPlantingDate or row.ProjAttrPlantDate,
            }
            for row in project_rows
        }
        selected_hectares = sum(
            project["project_hectares"] for project in budgets_by_project.values()
        )
        budget_ids = [
            project["budget_id"]
            for project in budgets_by_project.values()
            if project["budget_id"] is not None
        ]
        budget_lines_by_id = {budget_id: [] for budget_id in budget_ids}
        if budget_ids:
            budget_placeholders = ",".join("?" for _ in budget_ids)
            cursor.execute(
                f"""
                SELECT L.PBLinProjectBudgetId, L.PBLinRelationalWeek, L.PBLinWeekStartDate,
                       L.PBLinStockId, L.PBLinQuantityPerHa, L.PBLinBudgetUnitPrice,
                       SI.StockCode, SI.StockDescription, UOM.cUnitCode AS StockingUnitCode
                FROM agr.ProjectBudgetLines L
                LEFT JOIN cmn._uvStockItems SI ON SI.StockLink = L.PBLinStockId
                LEFT JOIN agr.ChemStock CS ON CS.ChemStockLink = L.PBLinStockId
                LEFT JOIN cmn._uvUOM UOM ON UOM.idUnits = CS.ChemStockStockingUnitId
                WHERE L.PBLinProjectBudgetId IN ({budget_placeholders})
                ORDER BY L.PBLinRelationalWeek, SI.StockDescription
                """,
                budget_ids,
            )
            for line in cursor.fetchall():
                budget_lines_by_id[line.PBLinProjectBudgetId].append(line)

        week_start = selected_date - timedelta(days=selected_date.weekday())
        week_end = week_start + timedelta(days=7)
        project_periods = {}
        actual_ranges = []
        product_data = {}

        def get_product(stock_id, code, description, unit, product_types_for_crop):
            product = product_data.get(stock_id)
            if product is None:
                product = {
                    "stock_id": stock_id,
                    "product_code": code or "",
                    "product_description": description or f"Stock {stock_id}",
                    "stocking_unit_code": unit or "",
                    "product_type": "Unclassified",
                    "budget_quantity": 0.0,
                    "budget_cost": 0.0,
                    "cumulative_budget_quantity": 0.0,
                    "cumulative_budget_cost": 0.0,
                    "actual_quantity": 0.0,
                    "actual_cost": 0.0,
                    "weekly_actual_quantity": 0.0,
                    "weekly_actual_cost": 0.0,
                    "budgeted_this_week": False,
                    "has_cumulative_budget_line": False,
                    "_product_types": set(),
                }
                product_data[stock_id] = product
            if not product["product_code"] and code:
                product["product_code"] = code
            if not product["stocking_unit_code"] and unit:
                product["stocking_unit_code"] = unit
            if product["product_description"] == f"Stock {stock_id}" and description:
                product["product_description"] = description
            product["_product_types"].update(product_types_for_crop or {"Unclassified"})
            return product

        crop_ids = list({
            project["crop_id"]
            for project in budgets_by_project.values()
            if project["crop_id"] is not None
        })
        product_types = {}
        if crop_ids:
            crop_placeholders = ",".join("?" for _ in crop_ids)
            cursor.execute(
                f"""
                SELECT CSC.StkCrpCropId, CS.ChemStockLink, CSC.StkCrpType
                FROM agr.ChemStockCrop CSC
                JOIN agr.ChemStock CS ON CS.IdChemStock = CSC.StkCrpChemStockId
                WHERE CSC.StkCrpCropId IN ({crop_placeholders})
                """,
                crop_ids,
            )
            for row in cursor.fetchall():
                product_types.setdefault((row.StkCrpCropId, row.ChemStockLink), set()).add(
                    row.StkCrpType or "Unclassified"
                )

        for project_id, project in budgets_by_project.items():
            budget_id = project["budget_id"]
            budget_lines = budget_lines_by_id.get(budget_id, [])
            stored_week_starts = {}
            for line in budget_lines:
                if line.PBLinRelationalWeek is not None and line.PBLinWeekStartDate is not None:
                    stored_week_starts.setdefault(
                        int(line.PBLinRelationalWeek), line.PBLinWeekStartDate
                    )
            periods = budget_week_periods(stored_week_starts)
            periods_by_week = {period["relational_week"]: period for period in periods}
            target_period = next(
                (
                    period for period in periods
                    if period["week_start"] <= selected_date < period["next_week_start"]
                ),
                None,
            )
            has_week_budget_lines = False
            programme_start = calculate_week_start(project["planting_date"], 0)
            if programme_start is None and periods:
                programme_start = periods[0]["week_start"]
            project_periods[project_id] = {
                "target_period": target_period,
                "has_budget_for_week": False,
                "programme_start": programme_start,
            }
            if programme_start is not None:
                actual_ranges.append((project_id, programme_start.isoformat()))

            for line in budget_lines:
                if line.PBLinStockId is None or line.PBLinRelationalWeek is None:
                    continue
                period = periods_by_week.get(int(line.PBLinRelationalWeek))
                if period is None:
                    continue
                stock_id = line.PBLinStockId
                is_this_week = (
                    target_period is not None
                    and period["relational_week"] == target_period["relational_week"]
                )
                is_to_date = period["week_start"] < week_end
                if not is_this_week and not is_to_date:
                    continue
                quantity_per_ha = float(line.PBLinQuantityPerHa or 0)
                unit_price = float(line.PBLinBudgetUnitPrice or 0)
                line_quantity = quantity_per_ha * project["budget_hectares"]
                line_cost = budget_line_total_cost(quantity_per_ha, project["budget_hectares"], unit_price)
                product = get_product(
                    stock_id,
                    line.StockCode,
                    line.StockDescription,
                    line.StockingUnitCode,
                    product_types.get((project["crop_id"], stock_id), {"Unclassified"}),
                )
                if is_to_date:
                    product["has_cumulative_budget_line"] = True
                    product["cumulative_budget_quantity"] += line_quantity
                    product["cumulative_budget_cost"] += line_cost
                if is_this_week:
                    has_week_budget_lines = True
                    product["budget_quantity"] += line_quantity
                    product["budget_cost"] += line_cost
                    product["budgeted_this_week"] = True
            project_periods[project_id]["has_budget_for_week"] = has_week_budget_lines
            project_periods[project_id]["has_budget"] = budget_id is not None

        if project_ids:
            cursor.execute(
                f"""
                SELECT TX.ProjectLink, TX.StockLink,
                       MAX(TX.StockCode) AS StockCode,
                       MAX(TX.Description_1) AS StockDescription,
                       MAX(UOM.cUnitCode) AS StockingUnitCode,
                       SUM(TX.Qty) AS ActualQuantity,
                       SUM(TX.TotalCost) AS ActualCost
                FROM cmn._uvStockTransactions TX
                LEFT JOIN agr.ChemStock CS ON CS.ChemStockLink = TX.StockLink
                LEFT JOIN cmn._uvUOM UOM ON UOM.idUnits = CS.ChemStockStockingUnitId
                WHERE TX.ProjectLink IN ({project_placeholders})
                  AND TX.TxDate >= ? AND TX.TxDate < ?
                  AND TX.GroupName IN (?, ?)
                GROUP BY TX.ProjectLink, TX.StockLink
                """,
                [*project_ids, week_start.isoformat(), week_end.isoformat(), "Chemicals", "Fertiliser"],
            )
            for row in cursor.fetchall():
                if row.StockLink is None:
                    continue
                project = budgets_by_project[row.ProjectLink]
                product = get_product(
                    row.StockLink,
                    row.StockCode,
                    row.StockDescription,
                    row.StockingUnitCode,
                    product_types.get((project["crop_id"], row.StockLink), {"Unclassified"}),
                )
                product["weekly_actual_quantity"] += expense_value_from_transaction_sign(row.ActualQuantity)
                product["weekly_actual_cost"] += expense_value_from_transaction_sign(row.ActualCost)

        if actual_ranges:
            values_sql = ", ".join("(CAST(? AS int), CAST(? AS date))" for _ in actual_ranges)
            range_params = [value for actual_range in actual_ranges for value in actual_range]
            cursor.execute(
                f"""
                WITH ProgrammeStarts (ProjectId, StartDate) AS (
                    SELECT RangeData.ProjectId, RangeData.StartDate
                    FROM (VALUES {values_sql}) AS RangeData(
                        ProjectId, StartDate
                    )
                )
                SELECT PS.ProjectId, TX.StockLink,
                       MAX(TX.StockCode) AS StockCode,
                       MAX(TX.Description_1) AS StockDescription,
                       MAX(UOM.cUnitCode) AS StockingUnitCode,
                       SUM(TX.Qty) AS ActualQuantity,
                       SUM(TX.TotalCost) AS ActualCost
                FROM ProgrammeStarts PS
                JOIN cmn._uvStockTransactions TX
                  ON TX.ProjectLink = PS.ProjectId
                 AND TX.TxDate >= PS.StartDate
                 AND TX.TxDate < ?
                LEFT JOIN agr.ChemStock CS ON CS.ChemStockLink = TX.StockLink
                LEFT JOIN cmn._uvUOM UOM ON UOM.idUnits = CS.ChemStockStockingUnitId
                WHERE TX.GroupName IN (?, ?)
                GROUP BY PS.ProjectId, TX.StockLink
                """,
                [*range_params, week_end.isoformat(), "Chemicals", "Fertiliser"],
            )
            for row in cursor.fetchall():
                if row.StockLink is None:
                    continue
                project = budgets_by_project[row.ProjectId]
                stock_id = row.StockLink
                product = get_product(
                    stock_id,
                    row.StockCode,
                    row.StockDescription,
                    row.StockingUnitCode,
                    product_types.get((project["crop_id"], stock_id), {"Unclassified"}),
                )
                product["actual_quantity"] += expense_value_from_transaction_sign(
                    row.ActualQuantity
                )
                product["actual_cost"] += expense_value_from_transaction_sign(row.ActualCost)

        products = []
        for product in product_data.values():
            product_types_for_stock = product.pop("_product_types")
            product["product_type"] = (
                next(iter(product_types_for_stock))
                if len(product_types_for_stock) == 1
                else "Multiple types"
            )
            product["recommendation_rate"] = (
                product["budget_quantity"] / selected_hectares
                if selected_hectares
                else 0.0
            )
            products.append(product)
        products.sort(key=lambda product: product["product_description"].lower())

        budgeted_projects = sum(
            1 for project_id in project_ids
            if project_periods[project_id]["has_budget_for_week"]
        )
        projects_without_programme_start = [
            budgets_by_project[project_id]["project_code"]
            for project_id in project_ids
            if project_periods[project_id]["programme_start"] is None
        ]
        return jsonify({
            "success": True,
            "week": {
                "label": format_iso_week_label(selected_date),
                "start": week_start.isoformat(),
                "end": (week_end - timedelta(days=1)).isoformat(),
            },
            "projects": [
                {
                    "project_id": project_id,
                    "project_code": budgets_by_project[project_id]["project_code"],
                    "has_budget": budgets_by_project[project_id]["budget_id"] is not None,
                    "has_budget_for_week": project_periods[project_id]["has_budget_for_week"],
                    "has_programme_start": project_periods[project_id]["programme_start"] is not None,
                }
                for project_id in project_ids
            ],
            "selected_hectares": selected_hectares,
            "selected_project_count": len(project_ids),
            "budgeted_projects": budgeted_projects,
            "projects_with_budget": sum(
                1 for project_id in project_ids
                if budgets_by_project[project_id]["budget_id"] is not None
            ),
            "projects_without_programme_start": projects_without_programme_start,
            "products": products,
            "totals": {
                "budget_cost": sum(product["budget_cost"] for product in products),
                "cumulative_budget_cost": sum(
                    product["cumulative_budget_cost"] for product in products
                ),
                "actual_cost": sum(product["actual_cost"] for product in products),
                "weekly_actual_cost": sum(
                    product["weekly_actual_cost"] for product in products
                ),
            },
        })
    finally:
        conn.close()

@agri_bp.route("/spray-recommendation/methods/<int:project_id>", methods=["GET"])
@login_required
def methods_for_project(project_id):
    if "SPRAY_REC_CREATE" not in current_user.permissions:
        abort(403)

    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT DISTINCT
                SM.IdSprayMethod,
                SM.SprayMethodName
            FROM agr.ProjectAttributes PA
            JOIN agr.SprayMethod SM
                ON SM.SprayMethodFarmId = PA.ProjAttrFarmId
            WHERE PA.ProjAttrProjectId = ?
              AND PA.ProjAttrIsActive = 1
            ORDER BY SM.SprayMethodName
        """, (project_id,))

        methods = [
            {
                "id": row.IdSprayMethod,
                "name": row.SprayMethodName
            }
            for row in cur.fetchall()
        ]
        return jsonify({"success": True, "methods": methods})
    except Exception as e:
        return jsonify({"success": False, "message": str(e), "methods": []}), 500
    finally:
        conn.close()

def _fetch_all_product_catalog(cursor, warehouse_ids):
    placeholders = ','.join('?' for _ in warehouse_ids)
    cursor.execute(f"""
        SELECT
            SW.StockID AS StockLink,
            SI.StockCode,
            SI.StockDescription,
            SW.WhseID AS WhseLink,
            STK.ChemStockStockingUnitId AS StockingUnitId,
            STOCKUOM.cUnitCode AS StockingUnitCode,
            STK.ChemStockPurchasingUnitId AS PurchaseUnitId,
            PURCHASEUOM.cUnitCode AS PurchaseUnitCode,
            ACT.ChemActIngredient,
            STK.ChemStockRegNumber,
            CRP.StkCrpCropId AS CropId,
            CRP.StkCrpWitholdingPeriodDef,
            CRP.StkCrpFunctionDef
        FROM cmn._uvStockWarehouse SW
        JOIN cmn._uvStockItems SI ON SI.StockLink = SW.StockID and SI.ItemActive = 1
        JOIN agr.ChemStock STK ON STK.ChemStockLink = SW.StockID
        LEFT JOIN (
            SELECT CSAI.CSAIChemStockId,
                   STRING_AGG(ACT.ChemActIngredient, ' + ') WITHIN GROUP (ORDER BY ACT.ChemActIngredient) AS ChemActIngredient
            FROM agr.ChemStockActiveIngredient CSAI
            JOIN agr.ChemActiveIngredient ACT ON ACT.IdChemAct = CSAI.CSAIActiveIngredientId
            GROUP BY CSAI.CSAIChemStockId
        ) ACT ON ACT.CSAIChemStockId = STK.IdChemStock
        LEFT JOIN agr.ChemStockCrop CRP ON CRP.StkCrpChemStockId = STK.IdChemStock
        LEFT JOIN cmn._uvStockUnits SU ON SU.StockLink = SW.StockID
            AND SU.PurchaseUnitId = STK.ChemStockPurchasingUnitId
        LEFT JOIN cmn._uvUOM STOCKUOM ON STOCKUOM.idUnits = STK.ChemStockStockingUnitId
        LEFT JOIN cmn._uvUOM PURCHASEUOM ON PURCHASEUOM.idUnits = SU.PurchaseUnitId
        WHERE SW.WhseID IN ({placeholders})
        ORDER BY ACT.ChemActIngredient, SI.StockDescription
    """, tuple(warehouse_ids))

    products = {}
    for row in cursor.fetchall():
        product = products.setdefault(row.StockLink, {
            "product_link": row.StockLink,
            "product_code": row.StockCode,
            "product_desc": row.StockDescription,
            "warehouse_ids": [],
            "crop_ids": [],
            "stocking_uom_id": row.StockingUnitId,
            "stocking_uom_code": row.StockingUnitCode,
            "purchase_uom_id": row.PurchaseUnitId,
            "purchase_uom_code": row.PurchaseUnitCode,
            "active_ingredient": row.ChemActIngredient,
            "reg_number": row.ChemStockRegNumber,
            "crop_details": []
        })
        if row.WhseLink not in product["warehouse_ids"]:
            product["warehouse_ids"].append(row.WhseLink)
        if row.CropId is not None and row.CropId not in product["crop_ids"]:
            product["crop_ids"].append(row.CropId)
            product["crop_details"].append({
                "crop_id": row.CropId,
                "witholding_period": row.StkCrpWitholdingPeriodDef,
                "function": row.StkCrpFunctionDef
            })
    return list(products.values())

@agri_bp.route("/fetch_products_for_catalog", methods=["GET"])
@login_required
def fetch_products_for_catalog():
    if not current_user.warehouses:
        return jsonify({"success": False, "message": "No warehouses available", "products": []}), 400
    conn = create_db_connection()
    try:
        products = _fetch_all_product_catalog(conn.cursor(), current_user.warehouses)
        return jsonify({"success": bool(products), "products": products, "message": None if products else "No products found for selected warehouse and crop"})
    finally:
        conn.close()


@agri_bp.route("/fetch_methods_for_farms", methods=["GET"])
@login_required
def fetch_methods_for_farms():
    conn = create_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT IdSprayMethod, SprayMethodFarmId, SprayMethodName,
                   SprayMethodWaterPerHa, SprayMethodTankSize
            FROM agr.SprayMethod
            ORDER BY SprayMethodFarmId, SprayMethodName
        """)
        methods = [{
            "id": row.IdSprayMethod,
            "farm_id": row.SprayMethodFarmId,
            "name": row.SprayMethodName,
            "water_per_ha": row.SprayMethodWaterPerHa,
            "tank_size": row.SprayMethodTankSize
        } for row in cur.fetchall()]
        return jsonify({"success": True, "methods": methods})
    finally:
        conn.close()


@agri_bp.route("/fetch_projects_for_warehouse", methods=["GET"])
@login_required
def fetch_projects_for_warehouse():
    # Accept optional warehouse_id; if omitted, return projects for current user's warehouses
    warehouse_id = request.args.get("warehouse_id")

    conn = create_db_connection()
    cursor = conn.cursor()

    if warehouse_id:
        cursor.execute("""
            SELECT DISTINCT p.ProjectLink, p.ProjectCode, pa.ProjAttrCropId, pa.ProjAttrHa,
                     c.CropThemeColor, pa.ProjAttrBlockNo, pa.ProjAttrWhseId, pa.ProjAttrFarmId,
                     pa.ProjAttrDefaultSprayMethodId, pa.ProjAttrDefaultDose,
                     pa.ProjAttrDefaultWaterPerHa, pa.ProjAttrDefaultWaterPerTank,
                     pa.ProjAttrFieldId, FLD.FieldDescription AS ProjAttrFieldDescription
            FROM cmn._uvProject p
            JOIN agr.ProjectAttributes pa
                ON pa.ProjAttrProjectId = p.ProjectLink
            LEFT JOIN agr.Crop c
                ON c.IdCrop = pa.ProjAttrCropId
            LEFT JOIN agr.Field FLD
                ON FLD.IdField = pa.ProjAttrFieldId
            WHERE pa.ProjAttrWhseId = ?
              AND pa.ProjAttrIsActive = 1
            ORDER BY p.ProjectCode
        """, (warehouse_id,))
    else:
        whse_ids = tuple(current_user.warehouses or [])
        if not whse_ids:
            conn.close()
            return jsonify({"success": False, "message": "No warehouses available for current user", "projects": []}), 400
        placeholders = ','.join('?' for _ in whse_ids)
        cursor.execute(f"""
            SELECT DISTINCT p.ProjectLink, p.ProjectCode, pa.ProjAttrCropId, pa.ProjAttrHa,
                     c.CropThemeColor, pa.ProjAttrBlockNo, pa.ProjAttrWhseId, pa.ProjAttrFarmId,
                     pa.ProjAttrDefaultSprayMethodId, pa.ProjAttrDefaultDose,
                     pa.ProjAttrDefaultWaterPerHa, pa.ProjAttrDefaultWaterPerTank,
                     pa.ProjAttrFieldId, FLD.FieldDescription AS ProjAttrFieldDescription
            FROM cmn._uvProject p
            JOIN agr.ProjectAttributes pa
                ON pa.ProjAttrProjectId = p.ProjectLink
            LEFT JOIN agr.Crop c
                ON c.IdCrop = pa.ProjAttrCropId
            LEFT JOIN agr.Field FLD
                ON FLD.IdField = pa.ProjAttrFieldId
            WHERE pa.ProjAttrWhseId IN ({placeholders})
              AND pa.ProjAttrIsActive = 1
            ORDER BY p.ProjectCode
        """, whse_ids)

    rows = cursor.fetchall()
    conn.close()

    projects = [
        {
            "project_id": row.ProjectLink,
            "project_code": row.ProjectCode,
            "proj_attr_crop_id": row.ProjAttrCropId,
            "proj_attr_ha": float(row.ProjAttrHa or 0),
            "crop_theme_color": row.CropThemeColor,
            "proj_attr_block_no": getattr(row, 'ProjAttrBlockNo', None) if hasattr(row, 'ProjAttrBlockNo') else (row[5] if len(row) > 5 else None),
            "proj_attr_whse_id": getattr(row, 'ProjAttrWhseId', None) if hasattr(row, 'ProjAttrWhseId') else (row[6] if len(row) > 6 else None),
            "proj_attr_farm_id": getattr(row, 'ProjAttrFarmId', None) if hasattr(row, 'ProjAttrFarmId') else (row[7] if len(row) > 7 else None),
            "default_spray_method_id": getattr(row, 'ProjAttrDefaultSprayMethodId', None),
            "default_dose": getattr(row, 'ProjAttrDefaultDose', None),
            "default_water_per_ha": getattr(row, 'ProjAttrDefaultWaterPerHa', None),
            "default_water_per_tank": getattr(row, 'ProjAttrDefaultWaterPerTank', None),
            "proj_attr_field_id": getattr(row, 'ProjAttrFieldId', None),
            "proj_attr_field_description": getattr(row, 'ProjAttrFieldDescription', None)
        }
        for row in rows
    ]

    return jsonify({"success": True, "projects": projects})


def to_decimal(val):
    if val is None or val == '':
        return None
    return Decimal(str(val))


def get_inserted_id(cursor, table_name):
    row = cursor.fetchone()
    value = row[0] if row else None

    if value is None:
        cursor.execute(f"SELECT CAST(IDENT_CURRENT('{table_name}') AS int) AS last_id")
        row = cursor.fetchone()
        value = row[0] if row else None

    if value is None:
        raise ValueError(f"Unable to read the inserted ID for {table_name}.")

    return int(value)


def generate_spray_no(cursor):
    cursor.execute("""
        DECLARE @DocumentNumber VARCHAR(30);
        EXEC cmn.sp_GetNextDocumentNumber @DocumentType = ?, @DocumentNumber = @DocumentNumber OUTPUT;
        SELECT @DocumentNumber AS DocumentNumber;
    """, ('REC',))
    row = cursor.fetchone()
    if not row:
        return None
    return getattr(row, 'DocumentNumber', row[0])


@agri_bp.route('/spray-recommendation/submit', methods=['POST'])
def submit_spray_recommendation():
    if "SPRAY_REC_CREATE" not in current_user.permissions:
        abort(403)
    
    conn = None
    cursor = None

    try:
        data = request.get_json()

        if not data:
            print("No JSON payload received in request.")
            return jsonify({
                "success": False,
                "message": "No payload received"
            }), 400
        projects = data.get('projects', [])
        lines = data.get('lines', [])
        mixes = data.get('mixes', [])

        if not projects:
            return jsonify({
                "success": False,
                "message": "No projects supplied"
            }), 400

        if not lines:
            return jsonify({
                "success": False,
                "message": "No product lines supplied"
            }), 400

        # Validate description is provided
        spray_description = (data.get('spray_description') or '').strip()
        description_error = _spray_description_validation_error(spray_description)
        if description_error:
            return jsonify({
                "success": False,
                "message": description_error
            }), 400


        application_type = data.get('application_type')

        if application_type == 'per_100l':
            dose_basis = 'PER_100L'
        else:
            dose_basis = 'PER_HA'

        if application_type == 'per_ha_direct':
            mix = False
        else:
            mix = True


        conn = create_db_connection()
        cursor = conn.cursor()

        # spray_description already validated above
        spray_date = data.get('spray_date', datetime.today().date())
        created_by = current_user.id
        scouting_note = data.get('scouting_note')
        warehouse_id = data.get('warehouse_id', 1)
        method_id = data.get('method_id')

        # if spray_date may be a string from JSON:
        if isinstance(spray_date, str):
            math_spray_date = datetime.strptime(spray_date, "%Y-%m-%d").date()
        else:           
            math_spray_date = spray_date

        iso_year, iso_week, _ = math_spray_date.isocalendar()

        spray_week = f"{iso_year}-{iso_week:02d}"

        # Extract crop ID from first project (all projects must have same crop now)
        crop_id = None
        if projects:
            first_project_id = projects[0].get('project_id')
            cursor.execute("""
                SELECT ProjAttrCropId FROM agr.ProjectAttributes 
                WHERE ProjAttrProjectId = ? AND ProjAttrIsActive = 1
            """, first_project_id)
            crop_row = cursor.fetchone()
            if crop_row:
                crop_id = crop_row[0]

        spray_no = generate_spray_no(cursor)
        # -------------------------------
        # INSERT HEADER
        # -------------------------------

        cursor.execute("""
            INSERT INTO agr.SprayHeader (
                SprayHNo,
                SprayHDescription,
                SprayHDate,
                SprayHCreatedBy,
                SprayHCreatedAt,
                SprayHStatus,
                SprayHScouting,
                SprayHMethodId,
                SprayHWhseId,
                SprayLineDoseBasis,
                SprayHWeek,
                SprayHWaterPerTank,
                SprayHWaterPerHa,
                SprayHTotalWater,
                SprayHTotalHa,
                SprayHMix,
                SprayHCropId,
                SprayHRequireDateTime,
                SprayHRequireWeather,
                SprayHModifiedAt
            )
            VALUES (
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
            )
        """,
            spray_no,
            spray_description,
            spray_date,
            created_by,
            datetime.now(),
            'RECOMMENDED',
            scouting_note,
            method_id,
            warehouse_id,
            dose_basis,
            spray_week,
            to_decimal(data.get('water_per_tank')),
            to_decimal(data.get('water_per_ha')),
            to_decimal(data.get('total_water')),
            to_decimal(data.get('total_ha')),
            mix,
            crop_id,
            1 if data.get('require_date_time', True) else 0,
            1 if data.get('require_weather', True) else 0,
            datetime.now()
        )

        cursor.execute("SELECT CAST(SCOPE_IDENTITY() AS int) AS spray_id")
        spray_id = get_inserted_id(cursor, 'agr.SprayHeader')


        # -------------------------------
        # INSERT PROJECTS
        # -------------------------------

        for p in projects:

            cursor.execute("""
            INSERT INTO agr.SprayProjects (
                SprayPSprayId,
                SprayPProjectId,
                SprayPHa,
                SprayPWaterPerHa,
                SprayPTotalWater,
                SprayPVarietyId,
                SprayPBlockNo,
                SprayPPlantDate,
                SprayPAgriculturist,
                SprayPProjectManager,
                SprayPHarvestDate,
                SprayH80PercPetalFallDate
            )
            SELECT
                ?,               -- SprayPSprayId
                ?,               -- SprayPProjectId
                ?,               -- SprayPHa
                ?,               -- SprayPWaterPerHa
                ?,               -- SprayPTotalWater
                ProjAttrVarietyId,
                ProjAttrBlockNo,
                ProjAttrPlantDate,
                ProjAttrAgriculturist,
                ProjAttrProjectManager,
                ProjAttrHarvestDate,
                ProjAttr80PercPetalFallDate
            FROM agr.ProjectAttributes
            WHERE ProjAttrIsActive = 1
            AND ProjAttrProjectId = ?
            """,
                spray_id,
                p['project_id'],
                to_decimal(p['ha']),
                to_decimal(p.get('water_per_ha')),
                to_decimal(p.get('total_water')),
                p['project_id']
            )


        # -------------------------------
        # INSERT PRODUCT LINES
        # -------------------------------

        for line in lines:

            cursor.execute("""
                INSERT INTO agr.SprayLines (
                    SprayLineHeaderId,
                    SprayLineStkId,
                    SprayLineQtyPer100L,
                    SprayLineQtyPerHa,
                    SprayLineUoMId,
                    SprayLineTotalQty,
                    SprayLineRegNumber,
                    SprayLineWitholdingPeriod,
                    SprayLineFunction
                )
                VALUES (?,?,?,?,?,?,?,?,?)
            """,
                spray_id,
                line['stock_id'],
                to_decimal(line.get('qty_per_100l')),
                to_decimal(line.get('qty_per_ha')),
                line.get('uom_id'),
                to_decimal(line['total_qty']),
                line.get('reg_number'),
                line.get('witholding_period'),
                line.get('function')
            )


        # -------------------------------
        # INSERT MIXES
        # -------------------------------

        for mix in mixes:

            cursor.execute("""
                INSERT INTO agr.SprayMix (
                    SprayMixHeaderId,
                    SprayMixNumber,
                    SprayMixHa,
                    SprayMixWater
                )
                VALUES (?,?,?,?)
            """,
                spray_id,
                mix['mix_number'],
                to_decimal(mix['mix_ha']),
                to_decimal(mix['mix_water'])
            )

            cursor.execute("SELECT CAST(SCOPE_IDENTITY() AS int) AS mix_id")
            mix_id = get_inserted_id(cursor, 'agr.SprayMix')


            # ---------------------------
            # INSERT MIX LINES
            # ---------------------------

            for ml in mix.get('lines', []):

                cursor.execute("""
                    INSERT INTO agr.SprayMixLines (
                        SprayMixLineMixId,
                        SprayMixLineStockId,
                        SprayMixLineQty,
                        SprayMixLineUoMId
                    )
                    VALUES (?,?,?,?)
                """,
                    mix_id,
                    ml['stock_id'],
                    to_decimal(ml['qty']),
                    ml.get('uom_id')
                )


        # -------------------------------
        # COMMIT
        # -------------------------------

        conn.commit()

        return jsonify({
            "success": True,
            "id": spray_id,
            "spray_no": spray_no
        })


    except Exception as e:
        print(f"Error occurred while submitting spray recommendation: {e}")
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


@agri_bp.route("/spray-recommendations-summary", methods=["GET"])
@login_required
def spray_recommendations_summary():
    if "SPRAY_REC_VIEW" not in current_user.permissions:
        abort(403)
    return render_template("spray_recommendation_summary.html")


@agri_bp.route("/spray-recommendations", methods=["GET"])
@login_required
def get_spray_recommendations():
    if "SPRAY_REC_VIEW" not in current_user.permissions:
        abort(403)
    conn = create_db_connection()
    cur = conn.cursor()

    whse_ids = tuple(current_user.warehouses or [])
    if not whse_ids:
        return jsonify({"success": False, "message": "No warehouses available", "items": []}), 400

    placeholders = ','.join('?' for _ in whse_ids)
    query = f"""
    SELECT
        HEA.IdSprayH,
        HEA.SprayHNo,
        HEA.SprayHDescription,
        HEA.SprayHWeek,
        HEA.SprayHStatus,
        HEA.SprayHStartDateTime,
        HEA.SprayHEndDateTime,
        HEA.SprayHWhseId,
        WHSE.WhseDescription AS WarehouseName,
        HEA.SprayHExecutionId,
        HEA.SprayHFinalised,
        HEA.SprayHModifiedAt,
        BLK.ProjAttrBlockNo,
        FRM.FarmName
    FROM agr.SprayHeader HEA
    LEFT JOIN cmn._uvWarehouses WHSE ON WHSE.WhseLink = HEA.SprayHWhseId
    OUTER APPLY (
        SELECT STRING_AGG(X.ProjAttrBlockNo, ', ') AS ProjAttrBlockNo
        FROM (
            SELECT DISTINCT PROJ.ProjAttrBlockNo
            FROM agr.SprayProjects SPROJ
            JOIN agr.ProjectAttributes PROJ
                ON PROJ.ProjAttrProjectId = SPROJ.SprayPProjectId
            WHERE SPROJ.SprayPSprayId = HEA.IdSprayH
        ) X
    ) BLK
    OUTER APPLY (
        SELECT STRING_AGG(X.FarmName, ', ') AS FarmName
        FROM (
            SELECT DISTINCT FRM.FarmName
            FROM agr.SprayProjects SPROJ
            JOIN agr.ProjectAttributes PROJ
                ON PROJ.ProjAttrProjectId = SPROJ.SprayPProjectId
            LEFT JOIN agr.Farm FRM
                ON FRM.IdFarm = PROJ.ProjAttrFarmId
            WHERE SPROJ.SprayPSprayId = HEA.IdSprayH
        ) X
    ) FRM
    WHERE SprayHWhseId IN ({placeholders})
    ORDER BY HEA.SprayHNo DESC;
    """
    cur.execute(query, whse_ids)
    rows = cur.fetchall()

    result = []
    for row in rows:
        result.append({
            "id": row.IdSprayH,
            "spray_no": row.SprayHNo,
            "description": row.SprayHDescription,
            "week": row.SprayHWeek,
            "status": row.SprayHStatus,
            "start_date": row.SprayHStartDateTime.isoformat() if row.SprayHStartDateTime else None,
            "end_date": row.SprayHEndDateTime.isoformat() if row.SprayHEndDateTime else None,
            "warehouse_id": row.SprayHWhseId,
            "warehouse_name": row.WarehouseName,
            "execution_id": row.SprayHExecutionId,
            "block_no": row.ProjAttrBlockNo,
            "farm_name": row.FarmName,
            "finalised": bool(row.SprayHFinalised),
            "modified_at": row.SprayHModifiedAt.isoformat() if row.SprayHModifiedAt else None
        })

    conn.close()
    print(f"Returning {len(result)} spray recommendations for warehouses: {whse_ids}")
    return jsonify({"success": True, "items": result})

@agri_bp.route("/spray-recommendation/method-water/<int:method_id>", methods=["GET"])
@login_required
def get_method_water(method_id):
    conn = create_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT SprayMethodWaterPerHa FROM agr.SprayMethod WHERE IdSprayMethod = ?", method_id)
    row = cur.fetchone()
    conn.close()
    if row:
        return jsonify({"water_per_ha": row[0]})
    else:
        return jsonify({"water_per_ha": None}), 404



@agri_bp.route("/execution/create", methods=["POST"])
@login_required
def create_execution():
    if "SPRAY_EXEC_CREATE" not in current_user.permissions:
        abort(403)
    
    data = request.get_json() or {}
    recommendation_ids = data.get("recommendation_ids", [])
    execution_date = data.get("execution_date")

    try:
        recommendation_ids = [int(r) for r in recommendation_ids if isinstance(r, (int, str)) and str(r).strip().isdigit()]
    except Exception:
        recommendation_ids = []

    recommendation_ids = list(dict.fromkeys(recommendation_ids))
    if not recommendation_ids:
        return jsonify({"success": False, "message": "Invalid recommendation IDs"}), 400

    conn = create_db_connection()
    cur = conn.cursor()

    placeholders = ','.join('?' for _ in recommendation_ids)
    cur.execute(f"""
        SELECT SprayHWhseId, SprayHExecutionId
        FROM agr.SprayHeader
        WHERE IdSprayH IN ({placeholders})
    """, tuple(recommendation_ids))
    rows = cur.fetchall()

    if len(rows) != len(recommendation_ids):
        conn.close()
        return jsonify({"success": False, "message": "One or more selected recommendations do not exist"}), 400

    warehouse_ids = [row.SprayHWhseId for row in rows]
    existing_execution = [row.SprayHExecutionId for row in rows if row.SprayHExecutionId is not None]

    if existing_execution:
        conn.close()
        return jsonify({"success": False, "message": "One or more selected recommendations are already assigned to an execution"}), 400

    if len(set(warehouse_ids)) > 1:
        conn.close()
        return jsonify({"success": False, "message": "Selected recommendations must all come from the same warehouse"}), 400

    try:
        if execution_date:
            if isinstance(execution_date, str):
                try:
                    execution_date = datetime.strptime(execution_date, "%Y-%m-%d").date()
                except ValueError:
                    execution_date = datetime.strptime(execution_date, "%Y-%m-%d %H:%M:%S").date()
            elif isinstance(execution_date, datetime):
                execution_date = execution_date.date()
        else:
            # Determine execution date as earliest scheduled date among the selected recommendations
            placeholders = ','.join('?' for _ in recommendation_ids)
            cur.execute(f"SELECT MIN(COALESCE(SprayHStartDateTime, SprayHDate)) AS EarliestDate FROM agr.SprayHeader WHERE IdSprayH IN ({placeholders})", tuple(recommendation_ids))
            row = cur.fetchone()
            execution_date = None
            if row:
                try:
                    execution_date = row.EarliestDate
                except Exception:
                    execution_date = row[0]

            if execution_date is None:
                execution_date = datetime.now()

        if hasattr(execution_date, 'isoformat'):
            execution_date = execution_date.isoformat()

        # Use a driver-safe insert path to avoid ODBC SQLBindParameter issues on OUTPUT INSERTED.
        cur.execute("""
            INSERT INTO agr.SprayExecution (SprExecDate, SprExecResponsiblePerson, SprExecModifiedAt)
            VALUES (CONVERT(date, ?), NULL, GETDATE())
        """, (execution_date,))
        cur.execute("SELECT CAST(SCOPE_IDENTITY() AS int) AS execution_id")
        execution_id = get_inserted_id(cur, 'agr.SprayExecution')

        # Link all selected spray headers to this execution in a single update
        cur.execute(f"UPDATE agr.SprayHeader SET SprayHExecutionId = ?, SprayHStatus = 'SCHEDULED', SprayHModifiedAt = ? WHERE IdSprayH IN ({placeholders})", (execution_id, datetime.now()) + tuple(recommendation_ids))

        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Execution created successfully", "execution_id": execution_id})
    except Exception as e:
        print(f"Error creating execution: {e}")
        conn.rollback()
        conn.close()
        return jsonify({"success": False, "message": f"Error creating execution: {str(e)}"}), 500


@agri_bp.route("/executions/pending", methods=["GET"])
@login_required
def get_pending_executions():
    if "SPRAY_EXEC_VIEW" not in current_user.permissions:
        abort(403)
    conn = create_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT b.IdSprExec, b.SprExecDate, b.SprExecResponsiblePerson, p.PersonName,
               COUNT(h.IdSprayH) as rec_count
        FROM agr.SprayExecution b
        LEFT JOIN agr.People p ON p.IdPerson = b.SprExecResponsiblePerson
        LEFT JOIN agr.SprayHeader h ON h.SprayHExecutionId = b.IdSprExec
        WHERE b.SprExecFinalised != 1
        GROUP BY b.IdSprExec, b.SprExecDate, b.SprExecResponsiblePerson, p.PersonName
        ORDER BY b.SprExecDate DESC
    """)
    
    executions = []
    for row in cur.fetchall():
        executions.append({
            "id": row.IdSprExec,
            "date": row.SprExecDate.isoformat() if row.SprExecDate else None,
            "responsible_person": row.PersonName,
            "recommendation_count": row.rec_count
        })
    
    conn.close()
    return jsonify(executions)

@agri_bp.route("/executions/completed", methods=["GET"])
@login_required
def get_completed_executions():
    if "SPRAY_EXEC_VIEW" not in current_user.permissions:
        abort(403)
    conn = create_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT b.IdSprExec, b.SprExecDate, b.SprExecResponsiblePerson, p.PersonName,
               COUNT(h.IdSprayH) as rec_count
        FROM agr.SprayExecution b
        LEFT JOIN agr.People p ON p.IdPerson = b.SprExecResponsiblePerson
        LEFT JOIN agr.SprayHeader h ON h.SprayHExecutionId = b.IdSprExec
        WHERE b.SprExecFinalised = 1
        GROUP BY b.IdSprExec, b.SprExecDate, b.SprExecResponsiblePerson, p.PersonName
        ORDER BY b.SprExecDate DESC
    """)

    executions = []
    for row in cur.fetchall():
        executions.append({
            "id": row.IdSprExec,
            "date": row.SprExecDate.isoformat() if row.SprExecDate else None,
            "responsible_person": row.PersonName,
            "recommendation_count": row.rec_count
        })

    conn.close()
    return jsonify(executions)
