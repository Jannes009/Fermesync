import math
import re
from decimal import Decimal, InvalidOperation

from flask import abort, jsonify, render_template, request
from flask_login import current_user, login_required

from . import maintenance_bp
from .services.block_season_service import (
    BLOCK_SEASON_IN_USE,
    get_block_seasons,
    update_availability_flags,
    update_active_status,
    get_block_season_options,
    create_block_season,
    update_block_season,
    delete_block_season,
)
from .services.farm_service import get_farms, update_farm, add_farm
from .services.market_service import get_agents, get_packhouses, get_transporters, update_agent
from .services.agri_service import (
    get_spray_methods,
    add_spray_method,
    update_spray_method,
    get_people,
    add_person,
    update_person,
)


def _require_module(module):
    if module == "market":
        if not current_user.has_feature("MARKET"):
            abort(403)
    elif module == "agri":
        if not current_user.has_feature("INVENTORY") or "AGR_MAIN" not in set(current_user.permissions or []):
            abort(403)
    else:
        abort(404)


def _require_agri_edit():
    if "AGR_MAIN" not in set(current_user.permissions or []):
        abort(403)


def _valid_block_season_flags(data, require_all):
    keys = ("is_active", "allow_spray_instructions", "allow_delivery_notes")
    if require_all and any(key not in data for key in keys):
        return False
    return all(key not in data or isinstance(data[key], bool) for key in keys)


def _farm_ids_from_payload(data):
    farm_ids = data.get("farm_ids", [])
    if not isinstance(farm_ids, list):
        raise ValueError("Farm assignments must be a list.")
    if any(not str(value).isdigit() or int(value) <= 0 for value in farm_ids):
        raise ValueError("Farm assignments must contain valid farm IDs.")
    return list(dict.fromkeys(int(value) for value in farm_ids))


def _farm_colour_from_payload(data):
    colour = (data.get("colour") or "").strip()
    if colour and not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError("Farm colour must be a six-digit hex value.")
    return colour or None


@maintenance_bp.route("/<module>", methods=["GET"])
@login_required
def maintenance_page(module):
    _require_module(module)
    return render_template(
        "maintenance.html",
        active_module=module,
        can_edit_agri=("AGR_MAIN" in set(current_user.permissions or [])),
    )


@maintenance_bp.route("/api/<module>/block-seasons", methods=["GET"])
@login_required
def block_seasons_api(module):
    _require_module(module)
    project_ids = list(current_user.projects or [])
    if not project_ids:
        return jsonify([])
    return jsonify(get_block_seasons(project_ids))


@maintenance_bp.route("/api/market/block-seasons/available", methods=["GET"])
@login_required
def available_block_seasons_api():
    _require_module("market")
    project_ids = list(current_user.projects or [])
    if not project_ids:
        return jsonify([])
    return jsonify(get_block_seasons(project_ids, available_only=True))


@maintenance_bp.route("/api/<module>/farms", methods=["GET"])
@login_required
def farms_api(module):
    _require_module(module)
    return jsonify(get_farms())


@maintenance_bp.route("/api/<module>/farms", methods=["POST"])
@login_required
def farm_create_api(module):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "Farm name is required."}), 400
    try:
        colour = _farm_colour_from_payload(data)
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    try:
        farm_id = add_farm(name, colour)
    except Exception:
        return jsonify({"success": False, "message": "Unable to add the farm."}), 500
    if not farm_id:
        return jsonify({"success": False, "message": "Unable to add the farm."}), 400
    return jsonify({"success": True, "id": farm_id})


@maintenance_bp.route("/api/<module>/block-seasons/options", methods=["GET"])
@login_required
def block_season_options_api(module):
    _require_module(module)
    project_ids = list(current_user.projects or [])
    warehouse_ids = list(current_user.warehouses or [])
    try:
        return jsonify(get_block_season_options(project_ids, warehouse_ids))
    except Exception:
        return jsonify({"success": False, "message": "Unable to load Block Season options."}), 500


@maintenance_bp.route("/api/<module>/block-seasons", methods=["POST"])
@login_required
def block_season_create_api(module):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    required = ("project_id", "season_year", "farm_id", "field_id", "warehouse_id", "crop_id", "variety_id", "block_no", "ha", "plant_date")
    if any(data.get(key) in (None, "") for key in required):
        return jsonify({"success": False, "message": "Project, season, farm, field, warehouse, crop, variety, block, hectares and planting date are required."}), 400
    if not _valid_block_season_flags(data, require_all=False):
        return jsonify({"success": False, "message": "BlockSeason status flags must be boolean values."}), 400
    project_ids = list(current_user.projects or [])
    try:
        season = create_block_season(project_ids, data)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid Block Season values."}), 400
    except Exception:
        return jsonify({"success": False, "message": "Unable to add the Block Season."}), 500
    if season is None:
        return jsonify({"success": False, "message": "Project is not accessible."}), 404
    if season is False:
        return jsonify({"success": False, "message": "A Block Season already exists for this project and season year."}), 409
    try:
        saved_season = get_block_seasons(project_ids, block_season_id=season)
    except Exception:
        return jsonify({"success": False, "message": "Block Season was created but could not be loaded."}), 500
    if not saved_season:
        return jsonify({"success": False, "message": "Block Season was created but could not be loaded."}), 500
    return jsonify({"success": True, "id": season, "season": saved_season[0]})


@maintenance_bp.route("/api/<module>/block-seasons/<int:block_season_id>", methods=["POST"])
@login_required
def block_season_update_api(module, block_season_id):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    required = ("project_id", "season_year", "farm_id", "field_id", "warehouse_id", "crop_id", "variety_id", "block_no", "ha", "plant_date")
    if any(data.get(key) in (None, "") for key in required):
        return jsonify({"success": False, "message": "Project, season, farm, field, warehouse, crop, variety, block, hectares and planting date are required."}), 400
    if not _valid_block_season_flags(data, require_all=True):
        return jsonify({"success": False, "message": "BlockSeason status flags must be provided as boolean values."}), 400
    project_ids = list(current_user.projects or [])
    try:
        result = update_block_season(block_season_id, project_ids, data)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid Block Season values."}), 400
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the Block Season."}), 500
    if result is None:
        return jsonify({"success": False, "message": "Block Season not found."}), 404
    if result == BLOCK_SEASON_IN_USE:
        return jsonify({
            "success": False,
            "message": "Block Identification cannot be changed because this Block Season is used by a Spray instruction or Delivery note."
        }), 409
    if result is False:
        return jsonify({"success": False, "message": "A Block Season already exists for this project and season year."}), 409
    try:
        saved_season = get_block_seasons(project_ids, block_season_id=block_season_id)
    except Exception:
        return jsonify({"success": False, "message": "Block Season was updated but could not be loaded."}), 500
    if not saved_season:
        return jsonify({"success": False, "message": "Block Season was updated but could not be loaded."}), 500
    return jsonify({"success": True, "season": saved_season[0]})


@maintenance_bp.route("/api/<module>/block-seasons/<int:block_season_id>", methods=["DELETE"])
@login_required
def block_season_delete_api(module, block_season_id):
    _require_module(module)
    _require_agri_edit()
    project_ids = list(current_user.projects or [])
    try:
        result = delete_block_season(block_season_id, project_ids)
    except Exception:
        return jsonify({"success": False, "message": "Unable to delete the Block Season."}), 500
    if result == BLOCK_SEASON_IN_USE:
        return jsonify({
            "success": False,
            "message": "This Block Season cannot be deleted because it is used by a Spray instruction or Delivery note."
        }), 409
    if not result:
        return jsonify({"success": False, "message": "Block Season not found."}), 404
    return jsonify({"success": True})


@maintenance_bp.route("/api/<module>/block-seasons/<int:block_season_id>/availability", methods=["POST"])
@login_required
def block_season_availability_api(module, block_season_id):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    flags = {
        key: data[key]
        for key in ("allow_spray_instructions", "allow_delivery_notes")
        if key in data
    }
    if not flags or any(not isinstance(value, bool) for value in flags.values()):
        return jsonify({"success": False, "message": "At least one valid availability flag is required."}), 400
    project_ids = list(current_user.projects or [])
    if not project_ids:
        return jsonify({"success": False, "message": "No accessible projects."}), 404
    try:
        found = update_availability_flags(block_season_id, project_ids, flags)
    except Exception:
        return jsonify({"success": False, "message": "Unable to update BlockSeason availability."}), 500
    if not found:
        return jsonify({"success": False, "message": "Block Season not found."}), 404
    return jsonify({"success": True, **flags})


@maintenance_bp.route("/api/<module>/block-seasons/<int:block_season_id>/active", methods=["POST"])
@login_required
def active_status_api(module, block_season_id):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("is_active"), bool):
        return jsonify({"success": False, "message": "A valid active status is required."}), 400
    project_ids = list(current_user.projects or [])
    if not project_ids:
        return jsonify({"success": False, "message": "No accessible projects."}), 404
    try:
        found = update_active_status(block_season_id, project_ids, data["is_active"])
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the Block Season."}), 500
    if not found:
        return jsonify({"success": False, "message": "Block Season not found."}), 404
    return jsonify({"success": True, "is_active": data["is_active"]})


@maintenance_bp.route("/api/<module>/farms/<int:farm_id>", methods=["POST"])
@login_required
def farm_update_api(module, farm_id):
    _require_module(module)
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "Farm name is required."}), 400
    try:
        colour = _farm_colour_from_payload(data)
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    try:
        found = update_farm(farm_id, name, colour)
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the farm."}), 500
    if not found:
        return jsonify({"success": False, "message": "Farm not found."}), 404
    return jsonify({"success": True})


@maintenance_bp.route("/api/market/packhouses", methods=["GET"])
@login_required
def packhouses_api():
    _require_module("market")
    try:
        return jsonify(get_packhouses())
    except Exception:
        return jsonify({"success": False, "message": "Unable to load packhouses."}), 500


@maintenance_bp.route("/api/market/agents", methods=["GET"])
@login_required
def agents_api():
    _require_module("market")
    try:
        return jsonify(get_agents())
    except Exception:
        return jsonify({"success": False, "message": "Unable to load agents."}), 500


@maintenance_bp.route("/api/market/agents/<int:dclink>", methods=["POST"])
@login_required
def agent_update_api(dclink):
    _require_module("market")
    data = request.get_json(silent=True) or {}
    values = {}
    try:
        for key in ("MarketComm", "AgentComm", "DiscountPercent"):
            value = Decimal(str(data[key]))
            if not value.is_finite() or value < 0:
                raise InvalidOperation
            values[key] = value
    except (KeyError, InvalidOperation, TypeError, ValueError):
        return jsonify({"success": False, "message": "Commission and discount values must be valid non-negative numbers."}), 400
    try:
        update_agent(
            dclink,
            values["MarketComm"],
            values["AgentComm"],
            values["DiscountPercent"],
        )
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the agent."}), 500
    return jsonify({"success": True, "message": "Agent updated successfully"})


@maintenance_bp.route("/api/market/transporters", methods=["GET"])
@login_required
def transporters_api():
    _require_module("market")
    try:
        return jsonify(get_transporters())
    except Exception:
        return jsonify({"success": False, "message": "Unable to load transporters."}), 500


@maintenance_bp.route("/api/agri/spray-methods", methods=["GET"])
@login_required
def spray_methods_api():
    _require_module("agri")
    try:
        return jsonify(get_spray_methods())
    except Exception:
        return jsonify({"success": False, "message": "Unable to load spray methods."}), 500


@maintenance_bp.route("/api/agri/spray-methods", methods=["POST"])
@login_required
def spray_method_create_api():
    _require_module("agri")
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        farm_id = int(data.get("farm_id"))
        water = float(data.get("water_per_ha"))
        tank = float(data.get("tank_size"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "A valid farm, water and tank size are required."}), 400
    if not name or not math.isfinite(water) or not math.isfinite(tank) or water <= 0 or tank <= 0:
        return jsonify({"success": False, "message": "A name and positive finite water and tank values are required."}), 400
    try:
        method_id = add_spray_method(farm_id, name, water, tank)
    except Exception:
        return jsonify({"success": False, "message": "Unable to add the spray method."}), 500
    return jsonify({"success": True, "id": method_id})


@maintenance_bp.route("/api/agri/spray-methods/<int:method_id>", methods=["POST"])
@login_required
def spray_method_update_api(method_id):
    _require_module("agri")
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        farm_id = int(data.get("farm_id"))
        water = float(data.get("water_per_ha"))
        tank = float(data.get("tank_size"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "A valid farm, water and tank size are required."}), 400
    if not name or not math.isfinite(water) or not math.isfinite(tank) or water <= 0 or tank <= 0:
        return jsonify({"success": False, "message": "A name and positive finite water and tank values are required."}), 400
    try:
        found = update_spray_method(method_id, farm_id, name, water, tank)
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the spray method."}), 500
    if not found:
        return jsonify({"success": False, "message": "Spray method not found."}), 404
    return jsonify({"success": True})


@maintenance_bp.route("/api/agri/people", methods=["GET"])
@login_required
def people_api():
    _require_module("agri")
    try:
        return jsonify(get_people())
    except Exception:
        return jsonify({"success": False, "message": "Unable to load people."}), 500


@maintenance_bp.route("/api/agri/people", methods=["POST"])
@login_required
def people_create_api():
    _require_module("agri")
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "Person name is required."}), 400
    try:
        farm_ids = _farm_ids_from_payload(data)
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    if "is_responsible" in data and not isinstance(data["is_responsible"], bool):
        return jsonify({"success": False, "message": "Spray responsibility must be a boolean value."}), 400
    try:
        person_id = add_person(name, bool(data.get("is_responsible", False)), farm_ids)
    except Exception:
        return jsonify({"success": False, "message": "Unable to add the person."}), 500
    return jsonify({"success": True, "id": person_id})


@maintenance_bp.route("/api/agri/people/<int:person_id>", methods=["POST"])
@login_required
def person_update_api(person_id):
    _require_module("agri")
    _require_agri_edit()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "Person name is required."}), 400
    try:
        farm_ids = _farm_ids_from_payload(data)
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    if "is_responsible" in data and not isinstance(data["is_responsible"], bool):
        return jsonify({"success": False, "message": "Spray responsibility must be a boolean value."}), 400
    try:
        found = update_person(person_id, name, bool(data.get("is_responsible", False)), farm_ids)
    except Exception:
        return jsonify({"success": False, "message": "Unable to update the person."}), 500
    if not found:
        return jsonify({"success": False, "message": "Person not found."}), 404
    return jsonify({"success": True})
