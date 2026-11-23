from datetime import date, datetime

from flask_login import current_user



def _format_timestamp(value):
    if not value:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    try:
        return datetime.fromisoformat(str(value)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return str(value)


def _format_date(value):
    if not value:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    try:
        return datetime.fromisoformat(str(value)).strftime("%Y-%m-%d")
    except ValueError:
        return str(value)


def _sql_date_parameter(value):
    return value.isoformat() if isinstance(value, (date, datetime)) else value


def _has_budget_permission(*permissions):
    user_permissions = set(current_user.permissions or [])
    return any(permission in user_permissions for permission in permissions)


def _fetch_stock_catalog(conn, crop_id):
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT DISTINCT SI.StockLink, SI.StockCode, SI.StockDescription,
               CS.ChemStockName, CSC.StkCrpType, C.CropDescription,
               COALESCE(Cost.LastGRVCost, Cost.AverageCost, 0) AS UnitPrice
        FROM agr.ChemStockCrop CSC
        JOIN agr.ChemStock CS ON CS.IdChemStock = CSC.StkCrpChemStockId
        JOIN cmn._uvStockItems SI ON SI.StockLink = CS.ChemStockLink
        LEFT JOIN agr.Crop C ON C.IdCrop = CSC.StkCrpCropId
        OUTER APPLY (
            SELECT TOP 1 AverageCost, LastGRVCost
            FROM cmn._uvStockCosts
            WHERE StockID = SI.StockLink
            ORDER BY StockID
        ) Cost
        WHERE CSC.StkCrpCropId = ?
          AND SI.ItemActive = 1
          AND SI.StockDescription IS NOT NULL
        ORDER BY SI.StockDescription
        """,
        (crop_id,),
    )
    return [
        {
            "id": row.StockLink,
            "code": row.StockCode,
            "description": row.StockDescription,
            "name": row.ChemStockName,
            "type": row.StkCrpType or "Unclassified",
            "crop_description": row.CropDescription or "",
            "unit_price": float(row.UnitPrice or 0),
        }
        for row in cursor.fetchall()
    ]


def _fetch_template_lines(conn, template_id):
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT L.IdBTPLine, L.BTPLinStockId AS StockId, L.BTPLinRelationalWeek, L.BTPLinQuantityPerHa AS QuantityPerHa,
               I.StockCode, I.StockDescription
        FROM agr.BudgetTemplateLines L
        LEFT JOIN cmn._uvStockItems I ON I.StockLink = L.BTPLinStockId
        WHERE L.BTPLinBudgetTemplateId = ?
        ORDER BY L.IdBTPLine
        """,
        (template_id,),
    )
    return [
        {
            "id": row.IdBTPLine,
            "stock_id": row.StockId,
            "relational_week": row.BTPLinRelationalWeek,
            "quantity_per_ha": float(row.QuantityPerHa or 0),
            "stock_code": row.StockCode,
            "stock_description": row.StockDescription,
        }
        for row in cursor.fetchall()
    ]
