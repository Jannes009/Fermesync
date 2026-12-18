from flask import jsonify, current_app, request
from datetime import datetime, timedelta
from Core.auth import create_db_connection, close_db_connection
from flask_login import login_required, current_user

from Market.routes import market_bp


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        return datetime.strptime(value, '%Y-%m-%d').date()
    return value  # already a date


@market_bp.route('/dashboard/summary')
def dashboard_summary():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("EXEC [mkt].SIGGetDashboardSummary")
    row = cursor.fetchone()
    conn.close()

    return jsonify({
        "month_deliveries": row[0],
        "total_unsold_qty": row[1],
        "total_sold_this_week": row[2],
        "total_uninvoiced_qty": row[3],
    })


@market_bp.route('/dashboard/incomplete')
def dashboard_incomplete():
    conn = create_db_connection()
    cursor = conn.cursor()
    query = """
        SELECT TOP 5 DelNoteNo, AgentName, DelDate, QtyLoaded, QtySold, QtyInvoiced
        FROM [mkt].[_uvViewEntriesPage]
        WHERE QtyInvoiced < QtyLoaded
        ORDER BY DelDate ASC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "note": r[0],
            "agent_name": r[1],
            "del_date": r[2],
            "qty_delivered": r[3],
            "qty_sold": r[4],
            "qty_invoiced": r[5],
        }
        for r in rows
    ])


@market_bp.route('/dashboard/invoices')
def dashboard_invoices():
    conn = create_db_connection()
    cursor = conn.cursor()
    query = """
        SELECT TOP 5 S.SalesDate AS InvoiceDate,
                      S.SalesInvNumber AS InvoiceNo,
                      H.DelNoteNo,
                      SUM(COALESCE(S.SalesQty, 0)) AS TotalQty,
                      SUM(COALESCE(S.SalesAmnt, 0)) AS TotalAmount
        FROM [mkt].SalesLines S
        JOIN [mkt].DeliveryNoteLines L ON L.DelLineIndex = S.SalesDelLineId
        JOIN [mkt].DeliveryNoteHeader H ON H.DelIndex = L.DelHeaderId
        WHERE S.SalesInvNumber IS NOT NULL
        GROUP BY S.SalesDate, S.SalesInvNumber, H.DelNoteNo
        ORDER BY S.SalesDate DESC;
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "invoice_no": r[1],
            "delivery_note": r[2],
            "amount": float(r[4]),
            "date": r[0],
        }
        for r in rows
    ])



