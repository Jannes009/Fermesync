from Core.auth import create_db_connection, close_db_connection
from Core.block_season_rules import block_season_availability_sql
from .db_helpers import table_column_exists


BLOCK_SEASON_IN_USE = "in_use"


def _rows(cursor):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _has_operational_records(cursor, block_season_id):
    cursor.execute("""
        SELECT CASE WHEN EXISTS (
            SELECT 1 FROM agr.SprayProjects SP WITH (HOLDLOCK)
            WHERE SP.SprayPBlockSeasonId = ?
        ) OR EXISTS (
            SELECT 1 FROM mkt.ZZDeliveryNoteLines DN WITH (HOLDLOCK)
            WHERE DN.DelLineBlockSeasonId = ?
        ) THEN 1 ELSE 0 END
    """, (block_season_id, block_season_id))
    result = cursor.fetchone()
    return bool(result and result[0])


def get_block_seasons(project_ids, available_only=False, block_season_id=None):
    if not project_ids:
        return []
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        has_farm_colour = table_column_exists(cursor, "agr", "Farm", "FarmColour")
        has_crop_theme = table_column_exists(cursor, "agr", "Crop", "CropThemeColor")
        farm_colour_select = "F.FarmColour" if has_farm_colour else "CAST(NULL AS nvarchar(7))"
        placeholders = ",".join("?" for _ in project_ids)
        availability_where = ""
        if available_only:
            availability_where = f"AND {block_season_availability_sql('delivery', 'PA')}"
        id_where = ""
        params = list(project_ids)
        if block_season_id is not None:
            id_where = "AND PA.IdBlockSeason = ?"
            params.append(block_season_id)
        cursor.execute(f"""
            SELECT
                PA.IdBlockSeason, PA.BSProjectId, PRJ.ProjectName, PRJ.ProjectCode,
                PRJ.ActiveProject AS BSProjectActive,
                PA.BSSeasonYear, PA.BSFarmId, F.FarmName AS BSFarmName,
                {farm_colour_select} AS BSFarmColour,
                PA.BSWhseId, WHSE.WhseDescription AS BSWhseName,
                PA.BSCropId, CRP.CropCode, CRP.CropDescription,
                {("CRP.CropThemeColor" if has_crop_theme else "CAST(NULL AS nvarchar(20))")} AS CropThemeColor,
                PA.BSVarietyId, VA.VarietyCode, PA.BSHa, PA.BSPlantDate,
                PA.BSHarvestDate, PA.BS80PercPetalFallDate, PA.BSBlockNo,
                PA.BSFieldId, FLD.FieldDescription AS BSFieldDescription,
                PA.BSProjectManager, PA.BSAgriculturist,
                PA.BSDefaultSprayMethodId, PA.BSDefaultDose,
                PA.BSDefaultWaterPerHa, PA.BSDefaultWaterPerTank,
                PA.BSIsActive, PA.BSAllowSprayInstructions,
                PA.BSAllowDeliveryNotes,
                CASE WHEN EXISTS (
                    SELECT 1 FROM agr.SprayProjects SP
                    WHERE SP.SprayPBlockSeasonId = PA.IdBlockSeason
                ) OR EXISTS (
                    SELECT 1 FROM mkt.ZZDeliveryNoteLines DN
                    WHERE DN.DelLineBlockSeasonId = PA.IdBlockSeason
                ) THEN CAST(1 AS bit) ELSE CAST(0 AS bit) END AS BSHasOperationalRecords
            FROM agr.BlockSeasons PA
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = PA.BSProjectId
            LEFT JOIN agr.Farm F ON F.IdFarm = PA.BSFarmId
            LEFT JOIN cmn._uvWarehouses WHSE ON WHSE.WhseLink = PA.BSWhseId
            LEFT JOIN agr.Field FLD ON FLD.IdField = PA.BSFieldId
            LEFT JOIN agr.Crop CRP ON CRP.IdCrop = PA.BSCropId
            LEFT JOIN agr.Variety VA ON VA.IdVariety = PA.BSVarietyId
            WHERE PRJ.MainProjectLink IN ({placeholders})
            {availability_where}
            {id_where}
            ORDER BY PA.BSSeasonYear DESC, PRJ.ProjectName, PA.BSBlockNo
        """, tuple(params))
        rows = _rows(cursor)
        for season in rows:
            project = season.get("ProjectName") or season.get("ProjectCode") or str(season["BSProjectId"])
            crop = season.get("CropDescription") or season.get("CropCode") or "-"
            variety = season.get("VarietyCode") or "-"
            block = season.get("BSBlockNo") or "-"
            hectares = season.get("BSHa")
            season["display_name"] = (
                f"{project} | Block {block} | {crop} | {variety} | "
                f"{season.get('BSSeasonYear') or '-'} | "
                f"{hectares if hectares is not None else '-'} ha"
            )
        return rows
    finally:
        close_db_connection(conn, cursor)


def update_availability_flags(block_season_id, project_ids, flags):
    allowed_columns = {
        "allow_spray_instructions": "BSAllowSprayInstructions",
        "allow_delivery_notes": "BSAllowDeliveryNotes",
    }
    updates = [
        (allowed_columns[key], value)
        for key, value in flags.items()
        if key in allowed_columns
    ]
    if not project_ids or not updates:
        return False
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join("?" for _ in project_ids)
        cursor.execute(f"""
            SELECT BS.IdBlockSeason
            FROM agr.BlockSeasons BS
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND PRJ.MainProjectLink IN ({placeholders})
        """, (block_season_id, *project_ids))
        if not cursor.fetchone():
            return False
        set_clause = ", ".join(f"{column} = ?" for column, _ in updates)
        values = [1 if value else 0 for _, value in updates]
        cursor.execute(f"""
            UPDATE agr.BlockSeasons
            SET {set_clause}, BSModifiedAt = GETDATE()
            WHERE IdBlockSeason = ?
        """, (*values, block_season_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def update_active_status(block_season_id, project_ids, active):
    if not project_ids:
        return False
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join("?" for _ in project_ids)
        cursor.execute(f"""
            SELECT BS.IdBlockSeason
            FROM agr.BlockSeasons BS
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ? AND PRJ.MainProjectLink IN ({placeholders})
        """, (block_season_id, *project_ids))
        if not cursor.fetchone():
            return False
        cursor.execute("""
            UPDATE agr.BlockSeasons
            SET BSIsActive = ?, BSModifiedAt = GETDATE()
            WHERE IdBlockSeason = ?
        """, (1 if active else 0, block_season_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def get_block_season_options(project_ids, warehouse_ids):
    empty_options = {
        "farms": [], "fields": [], "crops": [], "varieties": [],
        "projects": [], "warehouses": [], "spray_methods": [],
    }
    if not project_ids or not warehouse_ids:
        return empty_options
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join("?" for _ in project_ids)

        cursor.execute("""
            SELECT IdFarm, FarmName FROM agr.Farm ORDER BY FarmName
        """)
        farms = [{"id": row[0], "name": row[1]} for row in cursor.fetchall()]

        cursor.execute("""
            SELECT IdField, FieldDescription FROM agr.Field ORDER BY FieldDescription
        """)
        fields = [{"id": row[0], "name": row[1]} for row in cursor.fetchall()]

        cursor.execute("""
            SELECT IdCrop, CropCode, CropDescription
            FROM agr.Crop ORDER BY CropCode
        """)
        crops = [{"id": row[0], "code": row[1], "name": row[2]} for row in cursor.fetchall()]

        cursor.execute("""
            SELECT IdVariety, VarietyCode, VarietyDescription
            FROM agr.Variety ORDER BY VarietyCode
        """)
        varieties = [{"id": row[0], "code": row[1], "name": row[2]} for row in cursor.fetchall()]

        cursor.execute(f"""
            SELECT ProjectLink, ProjectCode, ProjectName
            FROM cmn._uvProject
            WHERE ActiveProject = 1
              AND MainProjectLink IN ({placeholders})
            ORDER BY ProjectCode
        """, tuple(project_ids))
        projects = [{"id": row[0], "code": row[1], "name": row[2]} for row in cursor.fetchall()]

        warehouse_placeholders = ",".join("?" for _ in warehouse_ids)
        cursor.execute(f"""
            SELECT WhseLink, WhseDescription
            FROM cmn._uvWarehouses
            WHERE WhseLink IN ({warehouse_placeholders})
              AND WhseLink IN (
                  SELECT WhAttrWhseId FROM agr.WarehouseAttributes
                  WHERE WhAttrWhseType = 'Chemical'
              )
            ORDER BY WhseDescription
        """, tuple(warehouse_ids))
        warehouses = [{"id": row[0], "name": row[1]} for row in cursor.fetchall()]

        cursor.execute("""
            SELECT SM.IdSprayMethod, SM.SprayMethodName, SM.SprayMethodFarmId
            FROM agr.SprayMethod SM
            ORDER BY SM.SprayMethodName
        """)
        spray_methods = [
            {"id": row[0], "name": row[1], "farm_id": row[2]}
            for row in cursor.fetchall()
        ]

        return {
            "farms": farms,
            "fields": fields,
            "crops": crops,
            "varieties": varieties,
            "projects": projects,
            "warehouses": warehouses,
            "spray_methods": spray_methods,
        }
    finally:
        close_db_connection(conn, cursor)


def create_block_season(project_ids, data):
    if not project_ids:
        return None
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        project_id = int(data["project_id"])
        season_year = int(data["season_year"])
        placeholders = ",".join("?" for _ in project_ids)
        cursor.execute(f"""
            SELECT 1 FROM cmn._uvProject
            WHERE ProjectLink = ? AND ActiveProject = 1
              AND MainProjectLink IN ({placeholders})
        """, (project_id, *project_ids))
        if not cursor.fetchone():
            return None
        cursor.execute("""
            SELECT IdBlockSeason FROM agr.BlockSeasons
            WHERE BSProjectId = ? AND BSSeasonYear = ?
        """, (project_id, season_year))
        if cursor.fetchone():
            return False
        cursor.execute("""
            INSERT INTO agr.BlockSeasons (
                BSProjectId, BSSeasonYear, BSCropId, BSVarietyId, BSBlockNo, BSHa,
                BSPlantDate, BSAgriculturist, BSProjectManager, BSIsActive,
                BSAllowSprayInstructions, BSAllowDeliveryNotes,
                BSFarmId, BSFieldId, BSWhseId,
                BSDefaultSprayMethodId, BSDefaultDose, BSDefaultWaterPerHa,
                BSDefaultWaterPerTank, BSHarvestDate, BS80PercPetalFallDate,
                BSCreatedAt, BSModifiedAt
            )
            OUTPUT INSERTED.IdBlockSeason
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETDATE(), GETDATE())
        """, (
            project_id, season_year, data["crop_id"], data["variety_id"], data["block_no"], data["ha"],
            data.get("plant_date") or None, data.get("agriculturist"), data.get("project_manager"),
            1 if data.get("is_active", True) else 0,
            1 if data.get("allow_spray_instructions", True) else 0,
            1 if data.get("allow_delivery_notes", True) else 0,
            data["farm_id"], data["field_id"], data["warehouse_id"],
            data.get("default_spray_method_id"), data.get("default_dose"),
            data.get("default_water_per_ha"), data.get("default_water_per_tank"),
            data.get("harvest_date"), data.get("petal_fall_date"),
        ))
        block_season_id = cursor.fetchone()[0]
        conn.commit()
        return block_season_id
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def update_block_season(block_season_id, project_ids, data):
    if not project_ids:
        return None
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        season_year = int(data["season_year"])
        placeholders = ",".join("?" for _ in project_ids)
        cursor.execute(f"""
            SELECT BS.BSProjectId, BS.BSSeasonYear, BS.BSFarmId, BS.BSFieldId,
                   BS.BSWhseId, BS.BSCropId, BS.BSVarietyId, BS.BSBlockNo
            FROM agr.BlockSeasons BS WITH (UPDLOCK, HOLDLOCK)
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND PRJ.MainProjectLink IN ({placeholders})
        """, (block_season_id, *project_ids))
        existing = cursor.fetchone()
        if not existing:
            return None
        if _has_operational_records(cursor, block_season_id):
            requested_identity = (
                int(data["project_id"]), int(data["season_year"]), int(data["farm_id"]),
                int(data["field_id"]), int(data["warehouse_id"]), int(data["crop_id"]),
                int(data["variety_id"]), str(data["block_no"]),
            )
            for index, (current, requested) in enumerate(zip(existing, requested_identity)):
                if current is None or (isinstance(current, str) and not current.strip()):
                    continue
                if index == 7:
                    unchanged = str(current) == str(requested)
                else:
                    unchanged = int(current) == int(requested)
                if not unchanged:
                    return BLOCK_SEASON_IN_USE
        project_id = existing[0]
        cursor.execute("""
            SELECT IdBlockSeason FROM agr.BlockSeasons
            WHERE BSProjectId = ? AND BSSeasonYear = ? AND IdBlockSeason <> ?
        """, (project_id, season_year, block_season_id))
        if cursor.fetchone():
            return False
        cursor.execute("""
            UPDATE agr.BlockSeasons
            SET BSProjectId = ?, BSSeasonYear = ?, BSCropId = ?, BSVarietyId = ?,
                BSBlockNo = ?, BSHa = ?, BSPlantDate = ?, BSAgriculturist = ?,
                BSProjectManager = ?, BSIsActive = ?, BSAllowSprayInstructions = ?,
                BSAllowDeliveryNotes = ?,
                BSFarmId = ?, BSFieldId = ?, BSWhseId = ?, BSDefaultSprayMethodId = ?,
                BSDefaultDose = ?, BSDefaultWaterPerHa = ?, BSDefaultWaterPerTank = ?,
                BSHarvestDate = ?, BS80PercPetalFallDate = ?, BSModifiedAt = GETDATE()
            WHERE IdBlockSeason = ?
        """, (
            int(data["project_id"]), season_year, data["crop_id"], data["variety_id"], data["block_no"], data["ha"],
            data.get("plant_date") or None, data.get("agriculturist"), data.get("project_manager"),
            1 if data["is_active"] else 0,
            1 if data["allow_spray_instructions"] else 0,
            1 if data["allow_delivery_notes"] else 0,
            data["farm_id"], data["field_id"], data["warehouse_id"],
            data.get("default_spray_method_id"), data.get("default_dose"),
            data.get("default_water_per_ha"), data.get("default_water_per_tank"),
            data.get("harvest_date"), data.get("petal_fall_date"), block_season_id,
        ))
        if cursor.rowcount == 0:
            return None
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def delete_block_season(block_season_id, project_ids):
    if not project_ids:
        return None
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ",".join("?" for _ in project_ids)
        cursor.execute(f"""
            SELECT BS.IdBlockSeason
            FROM agr.BlockSeasons BS WITH (UPDLOCK, HOLDLOCK)
            JOIN cmn._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND PRJ.MainProjectLink IN ({placeholders})
        """, (block_season_id, *project_ids))
        if not cursor.fetchone():
            return None
        if _has_operational_records(cursor, block_season_id):
            return BLOCK_SEASON_IN_USE
        cursor.execute("""
            DELETE FROM agr.BlockSeasons
            WHERE IdBlockSeason = ?
              AND NOT EXISTS (
                  SELECT 1 FROM agr.SprayProjects SP WITH (HOLDLOCK)
                  WHERE SP.SprayPBlockSeasonId = ?
              )
              AND NOT EXISTS (
                  SELECT 1 FROM mkt.ZZDeliveryNoteLines DN WITH (HOLDLOCK)
                  WHERE DN.DelLineBlockSeasonId = ?
              )
        """, (block_season_id, block_season_id, block_season_id))
        if cursor.rowcount == 0:
            if _has_operational_records(cursor, block_season_id):
                return BLOCK_SEASON_IN_USE
            return None
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)
