from datetime import date, datetime

from flask import abort, render_template, request, redirect, url_for, jsonify
from flask_login import login_required, current_user
from Core.auth import create_db_connection
from . import agri_bp


def format_setup_date(value):
    """Format database date values regardless of the ODBC driver's return type."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return ""
        for parser in (datetime.fromisoformat,):
            try:
                return parser(cleaned).strftime("%Y-%m-%d")
            except ValueError:
                continue
        for pattern in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(cleaned, pattern).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return cleaned
    return str(value)


def table_column_exists(cur, schema, table, column):
    cur.execute("""
        SELECT 1
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ? AND COLUMN_NAME = ?
    """, schema, table, column)
    return cur.fetchone() is not None


CROP_ICON_DEFAULT = "fa-seedling"
FARM_COLOR_DEFAULT = "#2E7D32"
FARM_COLOUR_PALETTE = (
    ("#2E7D32", "Forest"),
    ("#2563EB", "Ocean"),
    ("#D97706", "Amber"),
    ("#7C3AED", "Purple"),
    ("#0F766E", "Teal"),
    ("#E11D48", "Rose"),
    ("#71852A", "Olive"),
    ("#0284C7", "Sky"),
    ("#8D5A3B", "Brown"),
    ("#64748B", "Slate"),
    ("#4F46E5", "Indigo"),
    ("#D65A45", "Coral"),
)


def row_value(row, name, default=None):
    try:
        return getattr(row, name)
    except (AttributeError, KeyError):
        try:
            return row[name]
        except (KeyError, IndexError, TypeError):
            return default


def _require_agri_setup_permission():
    if "AGR_MAIN" not in set(current_user.permissions or []):
        abort(403)


@agri_bp.route("/setup", methods=["GET"])
@login_required
def setup():
    _require_agri_setup_permission()
    conn = create_db_connection()
    cur = conn.cursor()

    # Farms
    farm_has_colour = table_column_exists(cur, "agr", "Farm", "FarmColour")
    farm_colour_column = (
        ", FarmColour" if farm_has_colour
        else ", CAST(NULL AS nvarchar(7)) AS FarmColour"
    )
    cur.execute("""
        SELECT IdFarm, FarmName
        %s
        FROM agr.Farm
        ORDER BY FarmName
    """ % farm_colour_column)
    farms = cur.fetchall()

    for farm in farms:
        if not farm_has_colour:
            try:
                farm.FarmColour = FARM_COLOR_DEFAULT
            except Exception:
                pass

    # People
    cur.execute("""
        SELECT p.IdPerson, p.PersonName, p.PersonSprayExecutionResponsible
        FROM agr.People p
        ORDER BY p.PersonName
    """)
    people = cur.fetchall()
    
    # Get farm assignments for each person
    people_farms = {}
    for person in people:
        cur.execute("""
            SELECT f.IdFarm, f.FarmName FROM agr.FarmPeople fp
            JOIN agr.Farm f ON f.IdFarm = fp.FarmId
            WHERE fp.PersonId = ?
            ORDER BY f.FarmName
        """, person[0])
        people_farms[person[0]] = cur.fetchall()

    # Crops
    crop_has_icon = table_column_exists(cur, "agr", "Crop", "CropIcon")
    crop_has_theme = table_column_exists(cur, "agr", "Crop", "CropThemeColor")
    cur.execute("""
        SELECT IdCrop, CropCode, CropDescription
        %s
        %s
        FROM agr.Crop
        ORDER BY CropCode
    """ % (
        ", CropIcon" if crop_has_icon else "",
        ", CropThemeColor" if crop_has_theme else "",
    ))
    crops = cur.fetchall()

    for crop in crops:
        if not crop_has_icon:
            try:
                crop.CropIcon = CROP_ICON_DEFAULT
            except Exception:
                pass
        if not crop_has_theme:
            try:
                crop.CropThemeColor = "#4d7c0f"
            except Exception:
                pass

    # Varieties
    cur.execute("""
        SELECT IdVariety, VarietyCode, VarietyDescription
        FROM agr.Variety
        ORDER BY VarietyCode
    """)
    varieties = cur.fetchall()

    cur.execute("""
        SELECT IdField, FieldDescription
        FROM agr.Field
        ORDER BY FieldDescription
    """)
    fields = cur.fetchall()

    # Projects
    cur.execute(f"""
        SELECT ProjectLink, ProjectCode, ProjectName
        FROM [cmn]._uvProject
        WHERE MainProjectLink IN ({','.join(['?'] * len(current_user.projects))}) 
        ORDER BY ProjectCode
    """, current_user.projects)
    projects = cur.fetchall()

    # Warehouses
    cur.execute(f"""
        SELECT WhseLink, WhseDescription
        FROM [cmn]._uvWarehouses WHSE
		JOIN [agr].[WarehouseAttributes] ATTR on ATTR.WhAttrWhseId = WHSE.WhseLink
        where ATTR.WhAttrWhseType = 'Chemical' and WhseLink IN ({','.join(['?'] * len(current_user.warehouses))})
        ORDER BY WhseDescription
    """, current_user.warehouses)
    warehouses = cur.fetchall()

    # Spray Methods
    cur.execute(f"""
        SELECT
            sm.IdSprayMethod,
            sm.SprayMethodFarmId,
            f.FarmName,
            {("f.FarmColour" if farm_has_colour else "CAST(NULL AS nvarchar(7))")} AS FarmColour,
            sm.SprayMethodName,
            sm.SprayMethodWaterPerHa,
            sm.SprayMethodTankSize
        FROM agr.SprayMethod sm
        JOIN agr.Farm f ON f.IdFarm = sm.SprayMethodFarmId
    """)
    spray_methods = cur.fetchall()

    # Block seasons
    cur.execute(f"""
    SELECT
        pa.IdBlockSeason,
        pa.BSProjectId,
        PRJ.ProjectName,
        pa.BSSeasonYear,
        pa.BSFarmId,
        F.FarmName AS BSFarmName,
        {("F.FarmColour" if farm_has_colour else "CAST(NULL AS nvarchar(7))")} AS BSFarmColour,
        pa.BSWhseId,
        WHSE.WhseDescription AS BSWhseName,
        pa.BSCropId,
        CRP.CropCode,
        CRP.CropDescription,
        {("CRP.CropIcon" if crop_has_icon else "CAST(NULL AS nvarchar(50))")} AS CropIcon,
        {("CRP.CropThemeColor" if crop_has_theme else "CAST(NULL AS nvarchar(20))")} AS CropThemeColor,
        CRP.CropIsPerennial,
        pa.BSVarietyId,
        VA.VarietyCode,
        pa.BSHa,
        pa.BSPlantDate,
        pa.BSHarvestDate,
        pa.BS80PercPetalFallDate,
        pa.BSProjectManager,
        pa.BSAgriculturist,
        pa.BSBlockNo,
        pa.BSFieldId,
        FLD.FieldDescription AS BSFieldDescription,
        pa.BSDefaultSprayMethodId,
        pa.BSDefaultDose,
        pa.BSDefaultWaterPerHa,
        pa.BSDefaultWaterPerTank,
        pa.BSIsActive,
        pa.BSIsHarvestFullySold,
        pa.BSIsClosed
    FROM agr.BlockSeasons PA
    JOIN cmn._uvProject PRJ on PRJ.ProjectLink = PA.BSProjectId
    LEFT JOIN agr.Farm F on F.IdFarm = PA.BSFarmId
    LEFT JOIN [cmn]._uvWarehouses WHSE on WHSE.WhseLink = PA.BSWhseId
    LEFT JOIN agr.Field FLD on FLD.IdField = PA.BSFieldId
    LEFT JOIN agr.Crop CRP on CRP.IdCrop = PA.BSCropId
    LEFT JOIN agr.Variety VA on VA.IdVariety = PA.BSVarietyId
    Where PRJ.MainProjectLink IN ({','.join(['?'] * len(current_user.projects))})
    Order BY PRJ.ProjectName, PA.BSSeasonYear DESC, PA.BSBlockNo
    """, current_user.projects)
    block_seasons = cur.fetchall()

    conn.close()
    season_years = sorted(
        {int(row.BSSeasonYear) for row in block_seasons if row.BSSeasonYear is not None}
        | {date.today().year},
        reverse=True,
    )

    return render_template(
        "agri_maintanance.html",
        farms=farms,
        crops=crops,
        varieties=varieties,
        fields=fields,
        warehouses=warehouses,
        spray_methods=spray_methods,
        projects=projects,
        block_seasons=block_seasons,
        season_years=season_years,
        people=people,
        people_farms=people_farms,
        farm_colour_palette=FARM_COLOUR_PALETTE,
        format_setup_date=format_setup_date,
        current_season_year=date.today().year,
    )

# =========================
# INSERInventory.routes
# =========================

@agri_bp.route("/setup/farm", methods=["POST"])
@login_required
def add_farm():
    name = request.form["farm_name"]
    colour = request.form.get("farm_colour")
    if colour not in {value for value, _ in FARM_COLOUR_PALETTE}:
        abort(400, description="Choose a farm colour from the approved palette.")

    conn = create_db_connection()
    cur = conn.cursor()
    has_colour = table_column_exists(cur, "agr", "Farm", "FarmColour")
    columns = ["FarmName"]
    values = [name]
    if has_colour:
        columns.append("FarmColour")
        values.append(colour)
    placeholders = ", ".join(["?"] * len(columns))
    cur.execute(
        "INSERT INTO agr.Farm ({0}) VALUES ({1})".format(
            ", ".join(columns), placeholders
        ),
        tuple(values)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("agri.setup"))

@agri_bp.route("/setup/spraymethod", methods=["POST"])
@login_required
def add_spray_method():
    name = request.form["spray_method_name"]
    farm_id = request.form["farm_id"]
    water = request.form["water_per_ha"]
    tank = request.form["tank_size"]

    conn = create_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO agr.SprayMethod
        (SprayMethodName, SprayMethodFarmId, SprayMethodWaterPerHa, SprayMethodTankSize)
        VALUES (?, ?, ?, ?)
    """, name, farm_id, water, tank)
    conn.commit()
    conn.close()

    return redirect(url_for("agri.setup"))


@agri_bp.route("/setup/blockseason", methods=["POST"])
@agri_bp.route("/setup/blockseason/", methods=["POST"])
@login_required
def add_block_season():
    _require_agri_setup_permission()
    data = request.get_json(silent=True)
    values = data if data is not None else request.form
    try:
        project_id = int(values.get("project_id"))
        season_year = int(values.get("season_year"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "A valid project and season year are required."}), 400
    if season_year < 1900 or season_year > 2200:
        return jsonify({"success": False, "message": "Season year must be between 1900 and 2200."}), 400
    required_fields = ("farm_id", "warehouse_id", "crop_id", "variety_id", "ha", "plant_date", "field_id", "block_no")
    if any(not values.get(field) for field in required_fields):
        return jsonify({"success": False, "message": "Farm, warehouse, crop, variety, hectares, planting date, field and block are required."}), 400
    if not current_user.projects:
        abort(404)

    field_values = (
        values.get("farm_id") or None,
        values.get("warehouse_id") or None,
        values.get("crop_id") or None,
        values.get("variety_id") or None,
        values.get("ha") or None,
        values.get("plant_date") or None,
        values.get("agriculturist") or None,
        values.get("project_manager") or None,
        values.get("is_active", True),
        values.get("is_harvest_fully_sold", False),
        values.get("field_id") or None,
        values.get("block_no") or None,
        values.get("default_spray_method_id") or None,
        values.get("default_dose") or None,
        values.get("default_water_per_ha") or None,
        values.get("default_water_per_tank") or None,
        values.get("harvest_date") or None,
        values.get("80_perc_petal_fall_date") or None,
    )
    group_placeholders = ",".join("?" for _ in current_user.projects)
    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            f"""
            SELECT 1 FROM cmn._uvProject
            WHERE ProjectLink = ? AND MainProjectLink IN ({group_placeholders})
            """,
            [project_id, *current_user.projects],
        )
        if not cur.fetchone():
            abort(404)
        cur.execute(
            """
            SELECT IdBlockSeason FROM agr.BlockSeasons WITH (UPDLOCK, HOLDLOCK)
            WHERE BSProjectId = ? AND BSSeasonYear = ?
            """,
            (project_id, season_year),
        )
        if cur.fetchone():
            return jsonify({"success": False, "message": "A BlockSeason already exists for this project and production year."}), 409
        cur.execute(
            """
            INSERT INTO agr.BlockSeasons
                (BSProjectId, BSSeasonYear, BSCropId, BSVarietyId, BSBlockNo, BSHa,
                 BSPlantDate, BSAgriculturist, BSProjectManager, BSIsActive,
                 BSIsHarvestFullySold, BSFarmId, BSFieldId, BSWhseId,
                 BSDefaultSprayMethodId, BSDefaultDose, BSDefaultWaterPerHa,
                 BSDefaultWaterPerTank, BSHarvestDate, BS80PercPetalFallDate,
                 BSIsClosed,
                 BSCreatedAt, BSModifiedAt)
            OUTPUT INSERTED.IdBlockSeason
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, GETDATE(), GETDATE())
            """,
            (
                project_id, season_year,
                field_values[2], field_values[3], field_values[11], field_values[4],
                field_values[5], field_values[6], field_values[7],
                1 if str(field_values[8]).lower() in ("1", "true", "on", "yes") else 0,
                1 if str(field_values[9]).lower() in ("1", "true", "on", "yes") else 0,
                field_values[0], field_values[10], field_values[1],
                field_values[12], field_values[13], field_values[14],
                field_values[15], field_values[16], field_values[17],
            ),
        )
        block_season_id = cur.fetchone()[0]
        conn.commit()
        return jsonify({"success": True, "block_season_id": block_season_id})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@agri_bp.route('/setup/farm/update', methods=['POST'])
@login_required
def update_farm():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Missing payload"}), 400

    farm_id = data.get('id')
    name = (data.get('name') or '').strip()
    requested_colour = data.get('farm_colour', data.get('colour'))
    if not farm_id or not name:
        return jsonify({"success": False, "message": "Farm ID and name are required"}), 400

    conn = create_db_connection()
    cur = conn.cursor()
    assignments = ["FarmName = ?"]
    values = [name]
    has_colour = table_column_exists(cur, "agr", "Farm", "FarmColour")
    if requested_colour not in (None, ""):
        approved_colour = (
            isinstance(requested_colour, str)
            and requested_colour in {value for value, _ in FARM_COLOUR_PALETTE}
        )
        if approved_colour:
            if has_colour:
                assignments.append("FarmColour = ?")
                values.append(requested_colour)
        else:
            if not has_colour:
                conn.close()
                return jsonify({
                    "success": False,
                    "message": "Choose a farm colour from the approved palette."
                }), 400
            cur.execute("SELECT FarmColour FROM agr.Farm WHERE IdFarm = ?", farm_id)
            existing = cur.fetchone()
            existing_colour = existing[0] if existing and existing[0] else None
            if requested_colour != existing_colour:
                conn.close()
                return jsonify({
                    "success": False,
                    "message": "Choose a farm colour from the approved palette."
                }), 400
    values.append(farm_id)
    cur.execute(
        "UPDATE agr.Farm SET {0} WHERE IdFarm = ?".format(", ".join(assignments)),
        tuple(values)
    )
    conn.commit()
    conn.close()

    return jsonify({"success": True})


@agri_bp.route('/setup/spraymethod/update', methods=['POST'])
@login_required
def update_spray_method():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Missing payload"}), 400

    method_id = data.get('id')
    farm_id = data.get('farm_id')
    name = (data.get('name') or '').strip()
    water_per_ha = data.get('water_per_ha')
    tank_size = data.get('tank_size')

    if not method_id or not farm_id or not name:
        return jsonify({"success": False, "message": "Spray method ID, farm, and name are required"}), 400

    conn = create_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE agr.SprayMethod
        SET SprayMethodFarmId = ?, SprayMethodName = ?, SprayMethodWaterPerHa = ?, SprayMethodTankSize = ?
        WHERE IdSprayMethod = ?
    """, farm_id, name, water_per_ha, tank_size, method_id)
    conn.commit()
    conn.close()

    return jsonify({"success": True})


@agri_bp.route('/setup/blockseason/update', methods=['POST'])
@login_required
def update_block_season():
    _require_agri_setup_permission()
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Missing payload"}), 400

    block_season_id = data.get("id")
    try:
        block_season_id = int(block_season_id)
        season_year = int(data.get("season_year"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "A valid BlockSeason and production year are required."}), 400
    if season_year < 1900 or season_year > 2200:
        return jsonify({"success": False, "message": "Season year must be between 1900 and 2200."}), 400
    required_fields = ("farm_id", "warehouse_id", "crop_id", "variety_id", "ha", "plant_date", "field_id", "block_no")
    if any(not data.get(field) for field in required_fields):
        return jsonify({"success": False, "message": "Farm, warehouse, crop, variety, hectares, planting date, field and block are required."}), 400
    project_groups = list(current_user.projects or [])
    if not project_groups:
        abort(404)

    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT BSProjectId, BSIsClosed FROM agr.BlockSeasons
            WHERE IdBlockSeason = ?
              AND BSProjectId IN (
                  SELECT ProjectLink FROM cmn._uvProject
                  WHERE MainProjectLink IN ({})
              )
            """.format(",".join("?" for _ in project_groups)),
            [block_season_id, *project_groups],
        )
        existing = cur.fetchone()
        if not existing:
            abort(404)
        if existing.BSIsClosed:
            return jsonify({"success": False, "message": "This Block Season is closed. Reopen it before editing."}), 409
        cur.execute(
            """
            SELECT IdBlockSeason FROM agr.BlockSeasons WITH (UPDLOCK, HOLDLOCK)
            WHERE BSProjectId = ? AND BSSeasonYear = ? AND IdBlockSeason <> ?
            """,
            (existing.BSProjectId, season_year, block_season_id),
        )
        if cur.fetchone():
            return jsonify({"success": False, "message": "A BlockSeason already exists for this project and production year."}), 409
        cur.execute(
            """
            UPDATE agr.BlockSeasons
            SET BSSeasonYear = ?, BSCropId = ?, BSVarietyId = ?, BSBlockNo = ?,
                BSHa = ?, BSPlantDate = ?, BSAgriculturist = ?, BSProjectManager = ?,
                BSIsActive = ?, BSIsHarvestFullySold = ?, BSFarmId = ?, BSFieldId = ?,
                BSWhseId = ?, BSDefaultSprayMethodId = ?, BSDefaultDose = ?,
                BSDefaultWaterPerHa = ?, BSDefaultWaterPerTank = ?, BSHarvestDate = ?,
                BS80PercPetalFallDate = ?, BSModifiedAt = GETDATE()
            OUTPUT INSERTED.IdBlockSeason
            WHERE IdBlockSeason = ? AND ISNULL(BSIsClosed, 0) = 0
            """,
            (
                season_year, data.get("crop_id") or None, data.get("variety_id") or None,
                data.get("block_no") or None, data.get("ha") or None, data.get("plant_date") or None,
                (data.get("agriculturist") or "").strip() or None,
                (data.get("project_manager") or "").strip() or None,
                1 if str(data.get("is_active", False)).lower() in ("1", "true", "on", "yes") else 0,
                1 if str(data.get("is_harvest_fully_sold", False)).lower() in ("1", "true", "on", "yes") else 0,
                data.get("farm_id") or None, data.get("field_id") or None,
                data.get("warehouse_id") or None, data.get("default_spray_method_id") or None,
                data.get("default_dose") or None, data.get("default_water_per_ha") or None,
                data.get("default_water_per_tank") or None, data.get("harvest_date") or None,
                data.get("80_perc_petal_fall_date") or None, block_season_id,
            ),
        )
        if not cur.fetchone():
            conn.rollback()
            return jsonify({"success": False, "message": "This Block Season was closed before the update completed."}), 409
        conn.commit()
        return jsonify({"success": True})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@agri_bp.route("/setup/blockseason/<int:block_season_id>/harvest-status", methods=["POST"])
@login_required
def update_block_season_harvest_status(block_season_id):
    _require_agri_setup_permission()
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("is_harvest_fully_sold"), bool):
        return jsonify({"success": False, "message": "A valid harvest status is required."}), 400

    project_groups = list(current_user.projects or [])
    if not project_groups:
        abort(404)
    placeholders = ",".join("?" for _ in project_groups)
    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            f"""
            SELECT BS.BSIsClosed
            FROM agr.BlockSeasons BS WITH (UPDLOCK, ROWLOCK)
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND PRJ.MainProjectLink IN ({placeholders})
            """,
            [block_season_id, *project_groups],
        )
        season = cur.fetchone()
        if not season:
            abort(404)
        if season.BSIsClosed:
            return jsonify({"success": False, "message": "This Block Season is closed. Reopen it before changing harvest status."}), 409
        cur.execute(
            """
            UPDATE agr.BlockSeasons
            SET BSIsHarvestFullySold = ?, BSModifiedAt = GETDATE()
            OUTPUT INSERTED.IdBlockSeason
            WHERE IdBlockSeason = ? AND ISNULL(BSIsClosed, 0) = 0
            """,
            (1 if data["is_harvest_fully_sold"] else 0, block_season_id),
        )
        if not cur.fetchone():
            conn.rollback()
            return jsonify({"success": False, "message": "This Block Season was closed before the update completed."}), 409
        conn.commit()
        return jsonify({"success": True, "is_harvest_fully_sold": data["is_harvest_fully_sold"]})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _set_block_season_closed(block_season_id, is_closed):
    _require_agri_setup_permission()
    project_groups = list(current_user.projects or [])
    if not project_groups:
        abort(404)
    placeholders = ",".join("?" for _ in project_groups)
    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            f"""
            SELECT BS.BSIsClosed
            FROM agr.BlockSeasons BS WITH (UPDLOCK, ROWLOCK)
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND PRJ.MainProjectLink IN ({placeholders})
            """,
            [block_season_id, *project_groups],
        )
        season = cur.fetchone()
        if not season:
            abort(404)
        if bool(season.BSIsClosed) == is_closed:
            return jsonify({"success": True, "is_closed": is_closed})
        cur.execute(
            """
            UPDATE agr.BlockSeasons
            SET BSIsClosed = ?, BSModifiedAt = GETDATE()
            OUTPUT INSERTED.IdBlockSeason
            WHERE IdBlockSeason = ?
              AND ISNULL(BSIsClosed, 0) = ?
            """,
            (1 if is_closed else 0, block_season_id, 0 if is_closed else 1),
        )
        if not cur.fetchone():
            conn.rollback()
            return jsonify({"success": False, "message": "The Block Season status changed before this update completed."}), 409
        conn.commit()
        return jsonify({"success": True, "is_closed": is_closed})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@agri_bp.route("/setup/blockseason/<int:block_season_id>/close", methods=["POST"])
@login_required
def close_block_season(block_season_id):
    return _set_block_season_closed(block_season_id, True)


@agri_bp.route("/setup/blockseason/<int:block_season_id>/reopen", methods=["POST"])
@login_required
def reopen_block_season(block_season_id):
    return _set_block_season_closed(block_season_id, False)


@agri_bp.route('/setup/field', methods=['POST'])
@login_required
def add_field():
    data = request.get_json(silent=True) or {}
    description = (data.get('description') or '').strip()
    if not description:
        return jsonify({"success": False, "message": "Field description is required"}), 400

    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO agr.Field (FieldDescription)
            OUTPUT INSERTED.IdField
            VALUES (?)
        """, description)
        field_id = cur.fetchone()[0]
        conn.commit()
        return jsonify({"success": True, "field": {"id": field_id, "description": description}})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@agri_bp.route('/setup/farm/<int:farm_id>/spray-methods', methods=['GET'])
@login_required
def get_farm_spray_methods(farm_id):
    conn = create_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT IdSprayMethod, SprayMethodName
            FROM agr.SprayMethod
            WHERE SprayMethodFarmId = ?
            ORDER BY SprayMethodName
        """, farm_id)
        methods = [
            {"id": row.IdSprayMethod, "name": row.SprayMethodName}
            for row in cur.fetchall()
        ]
        return jsonify({"success": True, "methods": methods})
    except Exception as e:
        return jsonify({"success": False, "message": str(e), "methods": []}), 500
    finally:
        conn.close()


# =========================
# People Management
# =========================

@agri_bp.route("/setup/person", methods=["POST"])
@login_required
def add_person():
    data = request.get_json(silent=True)
    if data:
        name = (data.get('name') or '').strip()
        is_responsible = data.get('is_spray_execution_responsible', False)
        farm_ids = data.get('farms', [])
    else:
        name = (request.form.get('person_name') or '').strip()
        is_responsible = request.form.get('person_spray_responsible') == 'on'
        farm_ids = request.form.getlist('person_farms')

    if not name:
        if data:
            return jsonify({"success": False, "message": "Person name is required"}), 400
        return redirect(url_for("agri.setup"))

    conn = create_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO agr.People (PersonName, PersonSprayExecutionResponsible)
        VALUES (?, ?)
    """, name, 1 if is_responsible else 0)
    
    # Get the inserted person's ID
    cur.execute("SELECT SCOPE_IDENTITY()")
    person_id = cur.fetchone()[0]
    
    # Insert farm assignments
    for farm_id in farm_ids:
        cur.execute("""
            INSERT INTO agr.FarmPeople (PersonId, FarmId)
            VALUES (?, ?)
        """, person_id, farm_id)
    
    conn.commit()
    conn.close()

    if data:
        return jsonify({"success": True})
    return redirect(url_for("agri.setup"))


@agri_bp.route('/setup/person/update', methods=['POST'])
@login_required
def update_person():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Missing payload"}), 400

    person_id = data.get('id')
    name = (data.get('name') or '').strip()
    is_responsible = data.get('is_spray_execution_responsible', False)
    farm_ids = data.get('farms', [])

    if not person_id or not name:
        return jsonify({"success": False, "message": "Person ID and name are required"}), 400

    conn = create_db_connection()
    cur = conn.cursor()
    
    # Update person
    cur.execute("""
        UPDATE agr.People
        SET PersonName = ?, PersonSprayExecutionResponsible = ?
        WHERE IdPerson = ?
    """, name, 1 if is_responsible else 0, person_id)
    
    # Delete existing farm assignments
    cur.execute("""
        DELETE FROM agr.FarmPeople WHERE PersonId = ?
    """, person_id)
    
    # Insert new farm assignments
    for farm_id in farm_ids:
        cur.execute("""
            INSERT INTO agr.FarmPeople (PersonId, FarmId)
            VALUES (?, ?)
        """, person_id, farm_id)
    
    conn.commit()
    conn.close()

    return jsonify({"success": True})


@agri_bp.route('/setup/person/<int:person_id>/farms', methods=['GET'])
@login_required
def get_person_farms(person_id):
    conn = create_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT FarmId FROM agr.FarmPeople WHERE PersonId = ?
    """, person_id)
    farm_ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return jsonify({"success": True, "farm_ids": farm_ids})