from Core.auth import create_db_connection, close_db_connection
from .db_helpers import table_column_exists


def get_farms():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        has_colour = table_column_exists(cursor, "agr", "Farm", "FarmColour")
        select_colour = "FarmColour" if has_colour else "CAST(NULL AS nvarchar(7)) AS FarmColour"
        cursor.execute(f"""
            SELECT IdFarm, FarmName, {select_colour}
            FROM agr.Farm
            ORDER BY FarmName
        """)
        return [dict(zip([c[0] for c in cursor.description], row)) for row in cursor.fetchall()]
    finally:
        close_db_connection(conn, cursor)


def update_farm(farm_id, name, colour):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        if not name:
            return False
        has_colour = table_column_exists(cursor, "agr", "Farm", "FarmColour")
        if has_colour and colour:
            cursor.execute("""
                UPDATE agr.Farm SET FarmName = ?, FarmColour = ?
                WHERE IdFarm = ?
            """, (name, colour, farm_id))
        else:
            cursor.execute("UPDATE agr.Farm SET FarmName = ? WHERE IdFarm = ?", (name, farm_id))
        if cursor.rowcount == 0:
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def add_farm(name, colour):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        if not name:
            return False
        has_colour = table_column_exists(cursor, "agr", "Farm", "FarmColour")
        if has_colour and colour:
            cursor.execute(
                "INSERT INTO agr.Farm (FarmName, FarmColour) OUTPUT INSERTED.IdFarm VALUES (?, ?)",
                (name, colour),
            )
        else:
            cursor.execute(
                "INSERT INTO agr.Farm (FarmName) OUTPUT INSERTED.IdFarm VALUES (?)",
                (name,),
            )
        farm_id = cursor.fetchone()[0]
        conn.commit()
        return farm_id
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)
