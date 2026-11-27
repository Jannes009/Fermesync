from flask import redirect, url_for
from flask_login import login_required

from . import agri_bp


@agri_bp.route("/setup", methods=["GET"])
@login_required
def setup():
    return redirect(url_for("maintenance.maintenance_page", module="agri"))
