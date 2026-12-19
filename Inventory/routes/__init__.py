# inventory/__init__.py
import os
from flask import Blueprint, abort, render_template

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

@inventory_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    if not current_user.has_feature("INVENTORY"):
        abort(403)
    return render_template('inventory_dashboard.html')