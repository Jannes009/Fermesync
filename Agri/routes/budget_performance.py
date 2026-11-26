from flask import abort, render_template
from flask_login import current_user, login_required

from Agri.budgeting_utils import (
    budget_line_total_cost,
    budget_week_periods,
    effective_budget_hectares,
    expense_value_from_transaction_sign,
    format_iso_week_label,
)
from Core.auth import create_db_connection
from . import agri_bp
from .budgeting_common import _format_date, _has_budget_permission



@agri_bp.route("/project-budget/<int:budget_id>/performance")
@login_required
def project_budget_performance(budget_id):
    if not _has_budget_permission("BUDGET_VIEW", "BUDGET_CREATE", "BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    project_groups = list(current_user.projects or [])
    if not project_groups:
        abort(404)

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        group_placeholders = ",".join("?" for _ in project_groups)
        cursor.execute(
            f"""
            SELECT B.IdProjectBudget, B.PBBlockSeasonId, B.PBPlantingDate, B.PBBudgetHa,
                   PRJ.ProjectName, PRJ.ProjectCode,
                   BS.BSProjectId, BS.BSSeasonYear, BS.BSPlantDate, BS.BSHa, BS.BSCropId,
                   C.CropDescription
            FROM agr.ProjectBudgets B
            JOIN agr.BlockSeasons BS ON BS.IdBlockSeason = B.PBBlockSeasonId
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            LEFT JOIN agr.Crop C ON C.IdCrop = BS.BSCropId
            WHERE B.IdProjectBudget = ?
              AND PRJ.MainProjectLink IN ({group_placeholders})
            """,
            [budget_id, *project_groups],
        )
        budget = cursor.fetchone()
        if not budget:
            abort(404)

        budget_ha = effective_budget_hectares(budget.PBBudgetHa, budget.BSHa)
        project_ha = float(budget.BSHa or 0)
        cursor.execute(
            """
            SELECT CS.ChemStockLink AS StockLink, CSC.StkCrpType, UOM.cUnitCode AS StockingUnitCode
            FROM agr.ChemStockCrop CSC
            JOIN agr.ChemStock CS ON CS.IdChemStock = CSC.StkCrpChemStockId
            LEFT JOIN cmn._uvUOM UOM ON UOM.idUnits = CS.ChemStockStockingUnitId
            WHERE CSC.StkCrpCropId = ?
            """,
            (budget.BSCropId,),
        )
        crop_products = cursor.fetchall()
        product_types = {
            row.StockLink: row.StkCrpType or "Unclassified"
            for row in crop_products
        }
        product_units = {
            row.StockLink: row.StockingUnitCode or ""
            for row in crop_products
        }
        cursor.execute(
            """
            SELECT L.PBLinRelationalWeek, L.PBLinWeekStartDate, L.PBLinStockId,
                   L.PBLinQuantityPerHa, L.PBLinBudgetUnitPrice,
                   SI.StockCode, SI.StockDescription
            FROM agr.ProjectBudgetLines L
            LEFT JOIN cmn._uvStockItems SI ON SI.StockLink = L.PBLinStockId
            WHERE L.PBLinProjectBudgetId = ?
            ORDER BY L.PBLinRelationalWeek, SI.StockDescription
            """,
            (budget_id,),
        )
        budget_lines = cursor.fetchall()
        undated_budget_line_count = sum(1 for line in budget_lines if line.PBLinWeekStartDate is None)

        stored_week_starts = {}
        for line in budget_lines:
            if line.PBLinRelationalWeek is not None and line.PBLinWeekStartDate is not None:
                stored_week_starts.setdefault(line.PBLinRelationalWeek, line.PBLinWeekStartDate)
        week_periods = budget_week_periods(stored_week_starts)

        budget_products = {}
        budget_cost_by_week = {period["relational_week"]: 0.0 for period in week_periods}
        weekly_product_data = {period["relational_week"]: {} for period in week_periods}
        budget_total = 0.0
        for line in budget_lines:
            stock_id = line.PBLinStockId
            if stock_id is None:
                continue
            product = budget_products.setdefault(
                stock_id,
                {
                    "stock_id": stock_id,
                    "product_code": line.StockCode or "",
                    "product_description": line.StockDescription or f"Stock {stock_id}",
                    "product_type": product_types.get(stock_id, "Unclassified"),
                    "budget_quantity": 0.0,
                    "budget_cost": 0.0,
                    "weighted_price_total": 0.0,
                    "weighted_price_quantity": 0.0,
                    "fallback_prices": [],
                },
            )
            quantity_per_ha = float(line.PBLinQuantityPerHa or 0)
            unit_price = float(line.PBLinBudgetUnitPrice or 0)
            line_quantity = quantity_per_ha * budget_ha
            line_cost = budget_line_total_cost(quantity_per_ha, budget_ha, unit_price)
            product["budget_quantity"] += line_quantity
            product["budget_cost"] += line_cost
            product["weighted_price_total"] += quantity_per_ha * unit_price
            product["weighted_price_quantity"] += quantity_per_ha
            product["fallback_prices"].append(unit_price)
            budget_total += line_cost
            if line.PBLinRelationalWeek in budget_cost_by_week:
                budget_cost_by_week[line.PBLinRelationalWeek] += line_cost
                weekly_product = weekly_product_data[line.PBLinRelationalWeek].setdefault(
                    stock_id,
                    {
                        "stock_id": stock_id,
                        "product_code": line.StockCode or "",
                        "product_description": line.StockDescription or f"Stock {stock_id}",
                        "stocking_unit_code": product_units.get(stock_id, ""),
                        "budget_quantity": 0.0,
                        "actual_quantity": 0.0,
                        "budget_cost": 0.0,
                        "actual_cost": 0.0,
                    },
                )
                weekly_product["budget_quantity"] += line_quantity
                weekly_product["budget_cost"] += line_cost

        actual_by_product = {}
        actual_by_week = {period["relational_week"]: 0.0 for period in week_periods}
        actual_row_count = 0
        if week_periods:
            values_sql = ", ".join("(CAST(? AS int), CAST(? AS date), CAST(? AS date))" for _ in week_periods)
            week_params = []
            for period in week_periods:
                week_params.extend((
                    period["relational_week"],
                    period["week_start"].isoformat(),
                    period["next_week_start"].isoformat(),
                ))
            cursor.execute(
                f"""
                WITH BudgetWeeks (RelationalWeek, WeekStartDate, NextWeekStartDate) AS (
                    SELECT WeekData.RelationalWeek, WeekData.WeekStartDate, WeekData.NextWeekStartDate
                    FROM (VALUES {values_sql}) AS WeekData(RelationalWeek, WeekStartDate, NextWeekStartDate)
                )
                SELECT BW.RelationalWeek, TX.StockLink,
                       MAX(TX.StockCode) AS StockCode,
                       MAX(TX.Description_1) AS StockDescription,
                       MAX(UOM.cUnitCode) AS StockingUnitCode,
                       SUM(TX.Qty) AS ActualQuantity,
                       SUM(TX.TotalCost) AS ActualCost
                FROM BudgetWeeks BW
                JOIN cmn._uvStockTransactions TX
                  ON TX.TxDate >= BW.WeekStartDate
                 AND TX.TxDate < BW.NextWeekStartDate
                LEFT JOIN agr.ChemStock CS ON CS.ChemStockLink = TX.StockLink
                LEFT JOIN cmn._uvUOM UOM ON UOM.idUnits = CS.ChemStockStockingUnitId
                WHERE TX.ProjectLink = ?
                  AND TX.GroupName IN (?, ?)
                GROUP BY BW.RelationalWeek, TX.StockLink
                """,
                [*week_params, budget.BSProjectId, "Chemicals", "Fertiliser"],
            )
            actual_rows = cursor.fetchall()
            actual_row_count = len(actual_rows)
            for row in actual_rows:
                product = actual_by_product.setdefault(
                    row.StockLink,
                    {
                        "stock_id": row.StockLink,
                        "product_code": row.StockCode or "",
                        "product_description": row.StockDescription or f"Stock {row.StockLink}",
                        "product_type": product_types.get(row.StockLink, "Unclassified"),
                        "actual_quantity": 0.0,
                        "actual_cost": 0.0,
                    },
                )
                actual_quantity = expense_value_from_transaction_sign(row.ActualQuantity)
                actual_cost = expense_value_from_transaction_sign(row.ActualCost)
                product["actual_quantity"] += actual_quantity
                product["actual_cost"] += actual_cost
                actual_by_week[row.RelationalWeek] += actual_cost
                weekly_product = weekly_product_data[row.RelationalWeek].setdefault(
                    row.StockLink,
                    {
                        "stock_id": row.StockLink,
                        "product_code": row.StockCode or "",
                        "product_description": row.StockDescription or f"Stock {row.StockLink}",
                        "stocking_unit_code": row.StockingUnitCode or product_units.get(row.StockLink, ""),
                        "budget_quantity": 0.0,
                        "actual_quantity": 0.0,
                        "budget_cost": 0.0,
                        "actual_cost": 0.0,
                    },
                )
                weekly_product["actual_quantity"] += actual_quantity
                weekly_product["actual_cost"] += actual_cost

        product_ids = set(budget_products) | set(actual_by_product)
        product_comparison = []
        actual_total = 0.0
        for stock_id in product_ids:
            budget_product = budget_products.get(stock_id, {})
            actual_product = actual_by_product.get(stock_id, {})
            budget_quantity = float(budget_product.get("budget_quantity", 0))
            budget_cost = float(budget_product.get("budget_cost", 0))
            actual_quantity = float(actual_product.get("actual_quantity", 0))
            actual_cost = float(actual_product.get("actual_cost", 0))
            weighted_quantity = float(budget_product.get("weighted_price_quantity", 0))
            weighted_price = (
                float(budget_product["weighted_price_total"]) / weighted_quantity
                if weighted_quantity
                else (sum(budget_product.get("fallback_prices", [])) / len(budget_product["fallback_prices"]) if budget_product.get("fallback_prices") else 0.0)
            )
            product_comparison.append(
                {
                    "product_code": budget_product.get("product_code") or actual_product.get("product_code") or "",
                    "product_description": budget_product.get("product_description") or actual_product.get("product_description") or f"Stock {stock_id}",
                    "product_type": budget_product.get("product_type") or actual_product.get("product_type") or "Unclassified",
                    "budget_quantity": budget_quantity,
                    "actual_quantity": actual_quantity,
                    "quantity_difference": budget_quantity - actual_quantity,
                    "budget_unit_price": weighted_price,
                    "budget_cost": budget_cost,
                    "actual_cost": actual_cost,
                    "cost_difference": budget_cost - actual_cost,
                }
            )
            actual_total += actual_cost
        product_comparison.sort(key=lambda product: product["product_description"].lower())
        category_summary_by_type = {}
        for product in product_comparison:
            product_type = product["product_type"]
            summary = category_summary_by_type.setdefault(
                product_type,
                {
                    "product_type": product_type,
                    "product_count": 0,
                    "budget_quantity": 0.0,
                    "actual_quantity": 0.0,
                    "budget_cost": 0.0,
                    "actual_cost": 0.0,
                },
            )
            summary["product_count"] += 1
            summary["budget_quantity"] += product["budget_quantity"]
            summary["actual_quantity"] += product["actual_quantity"]
            summary["budget_cost"] += product["budget_cost"]
            summary["actual_cost"] += product["actual_cost"]
        category_summary = [
            {
                **summary,
                "quantity_difference": summary["budget_quantity"] - summary["actual_quantity"],
                "difference": summary["budget_cost"] - summary["actual_cost"],
            }
            for summary in sorted(category_summary_by_type.values(), key=lambda item: item["product_type"].lower())
        ]

        chart_weeks = [
            {
                "label": f"R{period['relational_week']} · {format_iso_week_label(period['week_start'])}",
                "budget_cost": budget_cost_by_week.get(period["relational_week"], 0.0),
                "actual_cost": actual_by_week.get(period["relational_week"], 0.0),
                "products": [
                    {
                        **product,
                        "quantity_difference": product["budget_quantity"] - product["actual_quantity"],
                    }
                    for product in sorted(
                        weekly_product_data[period["relational_week"]].values(),
                        key=lambda item: item["product_description"].lower(),
                    )
                ],
            }
            for period in week_periods
        ]
        actual_cost_present = actual_row_count > 0
        budget_cost_per_ha = budget_total / budget_ha if budget_ha else 0.0
        return render_template(
            "budget_performance.html",
            project={
                "id": budget.BSProjectId,
                "project_id": budget.BSProjectId,
                "block_season_id": budget.PBBlockSeasonId,
                "season_year": budget.BSSeasonYear,
                "name": budget.ProjectName or budget.ProjectCode or "-",
                "crop": budget.CropDescription or "-",
                "planting_date": _format_date(budget.BSPlantDate or budget.PBPlantingDate),
                "project_hectares": project_ha,
                "budget_hectares": budget_ha,
            },
            budget_total=budget_total,
            actual_total=actual_total,
            difference=budget_total - actual_total,
            budget_cost_per_ha=budget_cost_per_ha,
            chart_weeks=chart_weeks,
            category_summary=category_summary,
            products=product_comparison,
            has_actual_costs=actual_cost_present,
            has_budget_periods=bool(week_periods),
            undated_budget_line_count=undated_budget_line_count,
        )
    finally:
        conn.close()
