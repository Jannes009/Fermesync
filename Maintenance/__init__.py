from flask import Blueprint

maintenance_bp = Blueprint(
    "maintenance",
    __name__,
    template_folder="templates",
    static_folder="static",
)

from . import routes  # noqa: E402,F401
