from Core.auth import create_db_connection, close_db_connection


def get_spray_methods():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT SM.IdSprayMethod, SM.SprayMethodFarmId, F.FarmName,
                   SM.SprayMethodName, SM.SprayMethodWaterPerHa, SM.SprayMethodTankSize
            FROM agr.SprayMethod SM
            JOIN agr.Farm F ON F.IdFarm = SM.SprayMethodFarmId
            ORDER BY F.FarmName, SM.SprayMethodName
        """)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        close_db_connection(conn, cursor)


def add_spray_method(farm_id, name, water_per_ha, tank_size):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO agr.SprayMethod
            (SprayMethodName, SprayMethodFarmId, SprayMethodWaterPerHa, SprayMethodTankSize)
            OUTPUT INSERTED.IdSprayMethod
            VALUES (?, ?, ?, ?)
        """, (name, farm_id, water_per_ha, tank_size))
        method_id = cursor.fetchone()[0]
        conn.commit()
        return method_id
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def update_spray_method(method_id, farm_id, name, water_per_ha, tank_size):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE agr.SprayMethod
            SET SprayMethodFarmId = ?, SprayMethodName = ?, SprayMethodWaterPerHa = ?, SprayMethodTankSize = ?
            WHERE IdSprayMethod = ?
        """, (farm_id, name, water_per_ha, tank_size, method_id))
        if cursor.rowcount == 0:
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def get_people():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT
                P.IdPerson,
                P.PersonName,
                P.PersonSprayExecutionResponsible
            FROM agr.People P
            ORDER BY P.PersonName
        """)
        people = []
        for row in cursor.fetchall():
            people.append({
                "id": row[0],
                "name": row[1],
                "is_responsible": bool(row[2]),
                "farm_ids": [],
            })
        if people:
            person_placeholders = ",".join("?" for _ in people)
            cursor.execute(f"""
                SELECT FP.PersonId, FP.FarmId
                FROM agr.FarmPeople FP
                WHERE FP.PersonId IN ({person_placeholders})
            """, tuple(person["id"] for person in people))
            assignments = {person["id"]: [] for person in people}
            for person_id, farm_id in cursor.fetchall():
                assignments[person_id].append(farm_id)
            for person in people:
                person["farm_ids"] = assignments[person["id"]]
        return people
    finally:
        close_db_connection(conn, cursor)


def add_person(name, is_responsible, farm_ids):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO agr.People (PersonName, PersonSprayExecutionResponsible)
            OUTPUT INSERTED.IdPerson
            VALUES (?, ?)
        """, (name, 1 if is_responsible else 0))
        person_id = cursor.fetchone()[0]
        for farm_id in farm_ids:
            cursor.execute("""
                INSERT INTO agr.FarmPeople (PersonId, FarmId)
                VALUES (?, ?)
            """, (person_id, farm_id))
        conn.commit()
        return person_id
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def update_person(person_id, name, is_responsible, farm_ids):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE agr.People
            SET PersonName = ?, PersonSprayExecutionResponsible = ?
            WHERE IdPerson = ?
        """, (name, 1 if is_responsible else 0, person_id))
        if cursor.rowcount == 0:
            return False
        cursor.execute("DELETE FROM agr.FarmPeople WHERE PersonId = ?", (person_id,))
        for farm_id in farm_ids:
            cursor.execute("""
                INSERT INTO agr.FarmPeople (PersonId, FarmId)
                VALUES (?, ?)
            """, (person_id, farm_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)
