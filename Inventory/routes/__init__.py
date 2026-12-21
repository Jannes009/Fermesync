# inventory/__init__.py
import os
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

inventory_bp = Blueprint(
    'inventory',
    __name__,
    template_folder='../templates',
    static_folder='../static'
)

# Your existing imports
from . import GRV
from .import purchase_order
from . import IBT
from .StockCount import stock_count, stock_count_summary
from .StockIssue import stock_issue_summary, create_stock_issue
from . import offline
from .Adjustments import stock_adjustment
from .Adjustments import cost_adjustment
from . import warehouse_transfer
from . import qty
from . import product_detail
from . import edit_product
from flask_login import current_user, login_required
from .module_settings import (
    ModuleSettingsError,
    SETTING_KEYS,
    get_inventory_price_settings,
    save_inventory_price_settings,
)

@inventory_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    if not current_user.has_feature("INVENTORY"):
        abort(403)
    return render_template('inventory_dashboard.html')


@inventory_bp.route('/settings')
@login_required
def settings():
    permissions = current_user.permissions or []
    can_manage = "MANAGE_USERS" in permissions
    if not can_manage and not any(permission in permissions for permission in ("PO_CREATE", "GRV_CREATE")):
        abort(403)
    try:
        values = get_inventory_price_settings()
    except ModuleSettingsError as exc:
        return render_template(
            'inventory_settings.html',
            settings={},
            setting_keys=SETTING_KEYS,
            can_manage=can_manage,
            settings_error=str(exc),
        ), 500
    return render_template(
        'inventory_settings.html',
        settings=values,
        setting_keys=SETTING_KEYS,
        can_manage=can_manage,
    )


@inventory_bp.route('/settings', methods=['POST'])
@login_required
def save_settings():
    if "MANAGE_USERS" not in (current_user.permissions or []):
        abort(403)
    try:
        save_inventory_price_settings(request.form, current_user.id)
    except ModuleSettingsError as exc:
        return render_template(
            'inventory_settings.html',
            settings=request.form,
            setting_keys=SETTING_KEYS,
            can_manage=True,
            settings_error=str(exc),
        ), 400
    flash("Inventory price variance settings saved.", "success")
    return redirect(url_for("inventory.settings"))