from Core.auth import create_db_connection, close_db_connection


def get_packhouses():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT WhseLink, [MarketCode] + '-' + [MarketName] AS Name
            FROM mkt._uvMarkets
            ORDER BY Name
        """)
        return [{"Code": r[0], "Name": r[1]} for r in cursor.fetchall()]
    finally:
        close_db_connection(conn, cursor)


def get_agents():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT DCLink, Account, Name, GroupCode, MarketComm, AgentComm, DiscountPercent
            FROM mkt._uvMarketAgent
        """)
        return [
            {"DCLink": r[0], "Account": r[1], "Name": r[2], "Group": r[3],
             "MarketComm": r[4], "AgentComm": r[5], "DiscountPercent": r[6]}
            for r in cursor.fetchall()
        ]
    finally:
        close_db_connection(conn, cursor)


def update_agent(dclink, market_comm, agent_comm, discount):
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "EXEC mkt.SIGUpdateClient @DCLink = ?, @AgentComm = ?, @MarketComm = ?, @DiscountPercent = ?",
            (dclink, agent_comm, market_comm, discount),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn, cursor)


def get_transporters():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT TransporterAccount, TransporterName, GroupCode
            FROM mkt._uvMarketTransporter
            ORDER BY TransporterName
        """)
        return [{"Code": r[0], "Name": r[1], "Group": r[2]} for r in cursor.fetchall()]
    finally:
        close_db_connection(conn, cursor)
