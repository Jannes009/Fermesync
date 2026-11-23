from flask import abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from Core.auth import create_db_connection
from . import agri_bp
from .budgeting_common import (
    _fetch_stock_catalog,
    _fetch_template_lines,
    _has_budget_permission,
)



def _template_description_exists(cursor, description, exclude_template_id=None):
    query = """
        SELECT TOP 1 IdBudgetTemplate
        FROM agr.BudgetTemplates
        WHERE LOWER(LTRIM(RTRIM(BTPDescription))) = LOWER(?)
    """
    params = [description]
    if exclude_template_id is not None:
        query += " AND IdBudgetTemplate <> ?"
        params.append(exclude_template_id)
    cursor.execute(query, params)
    return cursor.fetchone() is not None


def _visible_crop_options(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT IdCrop, CropCode, CropDescription FROM agr.Crop ORDER BY CropDescription")
    rows = cursor.fetchall()
    return [
        {"id": row.IdCrop, "code": row.CropCode, "description": row.CropDescription}
        for row in rows
    ]


def _budget_template_line_values(item):
    stock_id = item.get("stock_id")
    if stock_id in (None, ""):
        return None
    try:
        stock_id = int(stock_id)
        relational_week = int(item.get("relational_week"))
        quantity = float(item.get("quantity_per_ha"))
    except (TypeError, ValueError):
        raise ValueError("Each budget line must have a valid product, week, and quantity.")
    if quantity < 0:
        raise ValueError("Quantity per hectare cannot be negative.")
    return stock_id, relational_week, quantity


def _insert_budget_template_lines(cursor, template_id, lines):
    for item in lines:
        values = _budget_template_line_values(item)
        if values is None:
            continue
        cursor.execute(
            """
            INSERT INTO agr.BudgetTemplateLines
            (BTPLinBudgetTemplateId, BTPLinStockId, BTPLinRelationalWeek, BTPLinQuantityPerHa)
            VALUES (?, ?, ?, ?)
            """,
            (template_id, *values),
        )


def _save_budget_template_lines(cursor, template_id, lines):
    cursor.execute(
        "SELECT IdBTPLine FROM agr.BudgetTemplateLines WHERE BTPLinBudgetTemplateId = ?",
        (template_id,),
    )
    existing_ids = {int(row[0]) for row in cursor.fetchall()}
    retained_ids = set()

    for item in lines:
        values = _budget_template_line_values(item)
        if values is None:
            continue
        line_id = item.get("id")
        if line_id in (None, ""):
            cursor.execute(
                """
                INSERT INTO agr.BudgetTemplateLines
                (BTPLinBudgetTemplateId, BTPLinStockId, BTPLinRelationalWeek, BTPLinQuantityPerHa)
                VALUES (?, ?, ?, ?)
                """,
                (template_id, *values),
            )
            continue

        try:
            line_id = int(line_id)
        except (TypeError, ValueError):
            raise ValueError("Each saved budget line must have a valid line ID.")
        if line_id not in existing_ids:
            raise ValueError("A budget line does not belong to this template.")
        if line_id in retained_ids:
            raise ValueError("A budget line cannot be submitted more than once.")
        cursor.execute(
            """
            UPDATE agr.BudgetTemplateLines
            SET BTPLinStockId = ?, BTPLinRelationalWeek = ?, BTPLinQuantityPerHa = ?
            WHERE IdBTPLine = ? AND BTPLinBudgetTemplateId = ?
            """,
            (*values, line_id, template_id),
        )
        retained_ids.add(line_id)

    for line_id in existing_ids - retained_ids:
        cursor.execute(
            "DELETE FROM agr.BudgetTemplateLines WHERE IdBTPLine = ? AND BTPLinBudgetTemplateId = ?",
            (line_id, template_id),
        )


@agri_bp.route("/budget-templates")
@login_required
def budget_templates():
    return redirect(url_for("agri.budgets_overview", tab="templates"))


@agri_bp.route("/budget-template/create", methods=["GET", "POST"])
@login_required
def create_budget_template():
    if not _has_budget_permission("BUDGET_CREATE", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    payload = request.get_json(silent=True) if request.is_json else None
    if payload is not None:
        description = (payload.get("description") or "").strip() or "New budget template"
        crop_id = payload.get("crop_id")
        is_active = bool(payload.get("is_active", True))
        lines = payload.get("lines") or []
        conn = create_db_connection()
        cursor = conn.cursor()
        try:
            if _template_description_exists(cursor, description):
                return jsonify({"success": False, "message": "A budget template with this description already exists."}), 409
            cursor.execute(
                """
                INSERT INTO agr.BudgetTemplates
                (BTPDescription, BTPCropId, BTPIsActive, BTPCreatedBy, BTPCreatedAt, BTPModifiedBy, BTPModifiedAt)
                OUTPUT INSERTED.IdBudgetTemplate
                VALUES (?, ?, ?, ?, GETDATE(), ?, GETDATE())
                """,
                (description, int(crop_id) if crop_id not in (None, "") else None, int(is_active), current_user.id, current_user.id),
            )
            template_id = cursor.fetchone()[0]
            _insert_budget_template_lines(cursor, template_id, lines)
            conn.commit()
            return jsonify({"success": True, "template_id": template_id})
        except ValueError as exc:
            conn.rollback()
            return jsonify({"success": False, "message": str(exc)}), 400
        except Exception as exc:
            conn.rollback()
            return jsonify({"success": False, "message": str(exc)}), 400
        finally:
            conn.close()

    if request.method == "POST":
        description = (request.form.get("description") or "").strip() or "New budget template"
        crop_id = request.form.get("crop_id")
        is_active = request.form.get("is_active") in ("1", "true", "True", "on")
        conn = create_db_connection()
        cursor = conn.cursor()
        try:
            if _template_description_exists(cursor, description):
                abort(409, description="A budget template with this description already exists.")
            cursor.execute(
                """
                INSERT INTO agr.BudgetTemplates
                (BTPDescription, BTPCropId, BTPIsActive, BTPCreatedBy, BTPCreatedAt, BTPModifiedBy, BTPModifiedAt)
                OUTPUT INSERTED.IdBudgetTemplate
                VALUES (?, ?, ?, ?, GETDATE(), ?, GETDATE())
                """,
                (description, int(crop_id) if crop_id and crop_id.isdigit() else None, int(is_active), current_user.id, current_user.id),
            )
            template_id = cursor.fetchone()[0]
            conn.commit()
        finally:
            conn.close()
        return redirect(url_for("agri.edit_budget_template", template_id=template_id))

    conn = create_db_connection()
    template = {"id": None, "description": "", "crop_id": None, "is_active": True}
    try:
        crops = _visible_crop_options(conn)
    finally:
        conn.close()
    return render_template("budget_template_editor.html", template=template, crops=crops, lines=[])


@agri_bp.route("/budget-template/<int:template_id>", methods=["GET"])
@login_required
def edit_budget_template(template_id):
    if not _has_budget_permission("BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT T.IdBudgetTemplate, T.BTPDescription, T.BTPCropId, T.BTPIsActive,
                   C.CropDescription, C.CropCode
            FROM agr.BudgetTemplates T
            LEFT JOIN agr.Crop C ON C.IdCrop = T.BTPCropId
            WHERE T.IdBudgetTemplate = ?
            """,
            (template_id,),
        )
        row = cursor.fetchone()
        if not row:
            abort(404)
        crops = _visible_crop_options(conn)
        lines = _fetch_template_lines(conn, template_id)
        template = {
            "id": row.IdBudgetTemplate,
            "description": row.BTPDescription,
            "crop_id": row.BTPCropId,
            "crop_description": row.CropDescription,
            "crop_code": row.CropCode,
            "is_active": bool(row.BTPIsActive),
        }
        return render_template("budget_template_editor.html", template=template, crops=crops, lines=lines)
    finally:
        conn.close()


@agri_bp.route("/budget-template/stocks/<int:crop_id>")
@login_required
def budget_template_stocks(crop_id):
    if not _has_budget_permission("BUDGET_CREATE", "BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"):
        abort(403)

    conn = create_db_connection()
    try:
        return jsonify(_fetch_stock_catalog(conn, crop_id))
    finally:
        conn.close()


@agri_bp.route("/budget-template/<int:template_id>/save", methods=["POST"])
@login_required
def save_budget_template(template_id):
    if not _has_budget_permission("BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    payload = request.get_json(silent=True) or {}
    description = (payload.get("description") or "").strip() or "New budget template"
    crop_id = payload.get("crop_id")
    is_active = bool(payload.get("is_active", True))
    lines = payload.get("lines") or []
    
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        if _template_description_exists(cursor, description, template_id):
            return jsonify({"success": False, "message": "A budget template with this description already exists."}), 409
        cursor.execute(
            """
            UPDATE agr.BudgetTemplates
            SET BTPDescription = ?, BTPCropId = ?, BTPIsActive = ?, BTPModifiedBy = ?, BTPModifiedAt = GETDATE()
            WHERE IdBudgetTemplate = ?
            """,
            (description, int(crop_id) if crop_id not in (None, "") else None, int(is_active), current_user.id, template_id),
        )
        _save_budget_template_lines(cursor, template_id, lines)
        conn.commit()
        return jsonify({"success": True, "message": "Template saved"})
    except ValueError as exc:
        conn.rollback()
        return jsonify({"success": False, "message": str(exc)}), 400
    except Exception as exc:
        conn.rollback()
        return jsonify({"success": False, "message": str(exc)}), 400
    finally:
        conn.close()


@agri_bp.route("/budget-template/<int:template_id>/duplicate", methods=["POST"])
@login_required
def duplicate_budget_template(template_id):
    if not _has_budget_permission("BUDGET_CREATE", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT BTPDescription, BTPCropId, BTPIsActive
            FROM agr.BudgetTemplates
            WHERE IdBudgetTemplate = ?
            """,
            (template_id,),
        )
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Template not found"}), 404

        description_base = f"Copy of {row.BTPDescription}".strip()
        description = description_base
        copy_number = 2
        while _template_description_exists(cursor, description):
            description = f"{description_base} ({copy_number})"
            copy_number += 1
        cursor.execute(
            """
            INSERT INTO agr.BudgetTemplates
            (BTPDescription, BTPCropId, BTPIsActive, BTPCreatedBy, BTPCreatedAt, BTPModifiedBy, BTPModifiedAt)
            OUTPUT INSERTED.IdBudgetTemplate
            VALUES (?, ?, ?, ?, GETDATE(), ?, GETDATE())
            """,
            (description, row.BTPCropId, bool(row.BTPIsActive), current_user.id, current_user.id),
        )
        new_template_id = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO agr.BudgetTemplateLines
            (BTPLinBudgetTemplateId, BTPLinStockId, BTPLinRelationalWeek, BTPLinQuantityPerHa)
            SELECT ?, BTPLinStockId, BTPLinRelationalWeek, BTPLinQuantityPerHa
            FROM agr.BudgetTemplateLines
            WHERE BTPLinBudgetTemplateId = ?
            """,
            (new_template_id, template_id),
        )
        conn.commit()
        return jsonify({"success": True, "template_id": new_template_id})
    except Exception as exc:
        conn.rollback()
        return jsonify({"success": False, "message": str(exc)}), 400
    finally:
        conn.close()


@agri_bp.route("/budget-template/<int:template_id>/toggle-status", methods=["POST"])
@login_required
def toggle_budget_template_status(template_id):
    if not _has_budget_permission("BUDGET_EDIT", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE agr.BudgetTemplates
            SET BTPIsActive = CASE WHEN BTPIsActive = 1 THEN 0 ELSE 1 END,
                BTPModifiedBy = ?,
                BTPModifiedAt = GETDATE()
            WHERE IdBudgetTemplate = ?
            """,
            (current_user.id, template_id),
        )
        conn.commit()
        return jsonify({"success": True})
    finally:
        conn.close()


@agri_bp.route("/budget-template/<int:template_id>/delete", methods=["POST"])
@login_required
def delete_budget_template(template_id):
    if not _has_budget_permission("BUDGET_DELETE", "BUDGET_TEMPLATE_MANAGE"):
        return jsonify({"success": False, "message": "Permission denied"}), 403

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM agr.BudgetTemplateLines WHERE BTPLinBudgetTemplateId = ?", (template_id,))
        cursor.execute("DELETE FROM agr.BudgetTemplates WHERE IdBudgetTemplate = ?", (template_id,))
        conn.commit()
        return jsonify({"success": True})
    finally:
        conn.close()
