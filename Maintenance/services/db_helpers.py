def table_column_exists(cur, schema, table, column):
    cur.execute("""
        SELECT 1
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ? AND COLUMN_NAME = ?
    """, (schema, table, column))
    return cur.fetchone() is not None
