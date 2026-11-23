# Agri/__init__.py
import os
from flask import Blueprint, render_template

agri_bp = Blueprint(
    'agri',
    __name__,
    template_folder='../templates',
    static_folder='../static'
)

from . import spray_recommendation
from . import spray_execution
from . import setup
from . import settings
from . import spray_instruction
from . import spray_stock_issue
from . import suggested_order
from . import suggested_ibt
from . import product
from . import budget_templates
from . import project_budgets
from . import budget_performance
from .global_gap.uitdraai import spray_execution_instruction
from .global_gap.uitdraai import spray_record
from flask_login import login_required
