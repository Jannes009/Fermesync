from flask import render_template, request, jsonify
from Core.auth import create_db_connection, close_db_connection
from Core.block_season_rules import block_season_availability_sql
from Market.routes.db_functions import agent_code_to_agent_name, get_stock_name, get_invoice_id, del_note_number_to_del_id

from Market.routes import market_bp
import pyodbc as odbc

@market_bp.route('/create_sales_order')
def invoice_page():
    return render_template('Invoice page/base.html')

def get_delivery_note_details(note_number):
    conn = create_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        HEA.DelNoteNo,
        AGENT.AgentName,
        PROD.ProductDescription,
        PRJ.ProjectName AS BlockSeasonName,
        SALLIN.SalesQty,
        SALLIN.SalesPrice,
        SALLIN.DiscountPercent,
        SALLIN.SalesAmnt,
        LIN.DelLineIndex,
        LIN.DelLineStockId,
        HEA.DeliClientId,
        SALLIN.SalesLineIndex,
        SALLIN.SalesDate--,
        --CASE 
            --WHEN INVLIN.InvoiceSaleLineIndex IS NOT NULL THEN 1
            ---ELSE 0
        --END AS HasInvoice
    FROM [mkt].DeliveryNoteHeader HEA
    JOIN (SELECT DCLink, Name AgentName, MarketComm, AgentComm FROM [mkt]._uvMarketAgent) AGENT 
        ON AGENT.DCLink = HEA.DeliClientId
    JOIN (SELECT DelHeaderId, DelLineIndex, DelLineBlockSeasonId, DelLineStockId
        FROM [mkt].DeliveryNoteLines) LIN 
        ON LIN.DelHeaderId = HEA.DelIndex
    JOIN (SELECT StockLink, ProductDescription FROM [mkt]._uvMarketStockItem) PROD 
        ON PROD.StockLink = LIN.DelLineStockId
    LEFT JOIN [agr].[BlockSeasons] BS
        ON BS.IdBlockSeason = LIN.DelLineBlockSeasonId
    LEFT JOIN [cmn]._uvProject PRJ
        ON PRJ.ProjectLink = BS.BSProjectId
    LEFT JOIN (SELECT SalesDelLineId, SalesQty, SalesPrice, DiscountPercent, SalesAmnt, SalesLineIndex, SalesDate 
            FROM [mkt].SalesLines) SALLIN 
        ON SALLIN.SalesDelLineId = LIN.DelLineIndex
    LEFT JOIN (SELECT InvoiceSaleLineIndex FROM [mkt].InvoiceLines) INVLIN 
        ON INVLIN.InvoiceSaleLineIndex = SALLIN.SalesLineIndex
    WHERE InvoiceSaleLineIndex IS NULL and HEA.DelNoteNo = ?
    """, (note_number,))
    rows = cursor.fetchall()

    if not rows:
        close_db_connection(cursor, conn)
        return None

    # Header info from first row
    del_note_no = rows[0][0]
    agent_name = rows[0][1]
    del_client_id = rows[0][10]

    # Commissions
    cursor.execute("""
        SELECT MarketComm, AgentComm
        FROM [mkt]._uvMarketAgent
        WHERE DCLink = ?
    """, (del_client_id,))
    commissions = cursor.fetchone() or (0, 0)
    market_comm, agent_comm = commissions

    result = {
        "note_number": del_note_no,
        "market_id": agent_name,
        "production_units": list({r[3] for r in rows if r[3]}),  # ProjectName
        "market_comm": market_comm,
        "agent_comm": agent_comm,
        "lines": []
    }

    # Group by delivery line
    lines_dict = {}
    for row in rows:
        product_desc = row[2]
        prod_unit = row[3]
        qty = row[4]
        price = row[5]
        discount = row[6]
        amount = row[7]
        line_id = row[8]
        stock_id = row[9]
        sales_line_id = row[11]
        sales_date = row[12]

        if line_id not in lines_dict:
            lines_dict[line_id] = {
                "line_id": line_id,
                "stock": product_desc,
                "prod_unit": prod_unit,
                "sales_lines": []
            }

        if qty is not None:
            lines_dict[line_id]["sales_lines"].append({
                "sales_line_id": sales_line_id,
                "date": sales_date,
                "quantity": qty,
                "price": price,
                "discount": discount,
                "amount": amount
            })

    result["lines"] = list(lines_dict.values())

    close_db_connection(cursor, conn)
    return result



@market_bp.route('/get_delivery_note_lines', methods=['POST'])
def get_delivery_note_lines():
    # Get the delivery note number from the POST request
    data = request.get_json()  # For handling JSON data
    note_number = data.get('note_number')

    # Fetch delivery note details and associated lines
    delivery_note_details = get_delivery_note_details(note_number)

    if delivery_note_details is None:
        return "No delivery header found with that number", 400
    elif isinstance(delivery_note_details, tuple) and delivery_note_details[1] == 310:
        return jsonify(delivery_note_details[0]), 310
    else:
        return jsonify(delivery_note_details)

    

@market_bp.route('/submit_invoice', methods=['POST'])
def submit_invoice():
    try:
        data = request.json
    
        # Extract data from request
        InvoiceDate = data.get('InvoiceDate')
        InvoiceNo = data.get('InvoiceNo')
        InvoiceDelNoteNo = data.get('InvoiceDelNoteNo')
        InvoiceQty = data.get('InvoiceQty')
        InvoiceGross = data.get('InvoiceGross')
        InvoiceTotalDeducted = data.get('InvoiceTotalDeducted')
        InvoiceMarketCommIncl = data.get('InvoiceMarketCommIncl')
        InvoiceAgentCommIncl = data.get('InvoiceAgentCommIncl')
        InvoiceOtherCostsIncl = data.get('InvoiceOtherCostsIncl')
        SalesLines = data.get('tickedLines')
        TaxRate = data.get('TaxRate')
    
        # Insert into database
        conn = create_db_connection()
        cursor = conn.cursor()

        DelNoteId = del_note_number_to_del_id(InvoiceDelNoteNo, cursor)
        query = """
        Select [DeliClientId] From [mkt].[DeliveryNoteHeader]
        Where [DelNoteNo] = ?
        """
        cursor.execute(query, (InvoiceDelNoteNo, ))
        clientId = cursor.fetchone()

        query = """
        INSERT INTO [mkt].[InvoiceHeader] (
            [InvoiceDate], [InvoiceNo], [InvoiceDelNoteId], [InvoiceDelNoteNo],
            [InvoiceQty], [InvoiceGross], [InvoiceTotalDeducted],
            [InvoiceMarketCommIncl], [InvoiceAgentCommIncl], [InvoiceOtherCostsIncl], 
            [InvoiceiClientId], [InvoiceTaxRate]
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            InvoiceDate, InvoiceNo, DelNoteId[0], InvoiceDelNoteNo,
            InvoiceQty, InvoiceGross, InvoiceTotalDeducted,
            InvoiceMarketCommIncl, InvoiceAgentCommIncl, InvoiceOtherCostsIncl,
            clientId[0], TaxRate,
        ))

        headerId = get_invoice_id(InvoiceNo, cursor)

        for line in SalesLines:
            line = dict(line)
            print(headerId, type(headerId))
            query = """
            INSERT INTO [mkt].[InvoiceLines] (
                [InvoiceHeaderId], [InvoiceSaleLineIndex] 
            ) VALUES (?, ?)
            """
            cursor.execute(query, (
                headerId, line['salesLineId'],
            ))
        print("Inserted invoice header and lines successfully.")  
        # create invoice
        cursor.execute("EXEC [mkt].[SIGCreateSalesOrder]")
        print("Executed SIGCreateSalesOrder successfully.")
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True})

    except odbc.IntegrityError as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'error': "This invoice is already captured. Please change the invoice number."})
    
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'error': str(e)})


@market_bp.route('/get-tax-rate', methods=['GET'])
def get_tax_rate():
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({'error': 'Date parameter is required'}), 400

    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        print(date_str)
        cursor.execute("EXEC mkt.SIGGetTaxRateByDate @InputDate = ?", [date_str])
        result = cursor.fetchone()

        if result:
            return jsonify({'date': date_str, 'tax_rate': float(result[0])})
        else:
            return jsonify({'date': date_str, 'message': 'No tax rate found for the given date'}), 404

    except Exception as e:
        return jsonify({'error': str(e)}), 500

    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/check_invoice_no', methods=['POST'])
def check_invoice_no():
    data = request.json
    invoice_number = data.get('salesOrderNo')

    conn = create_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM [mkt].InvoiceHeader WHERE InvoiceNo = ?", (invoice_number,))
    exists = cursor.fetchone()[0] > 0

    conn.close()
    return jsonify({'exists': exists})

@market_bp.route('/sales-orders')
def sales_order_summary_page():
    return render_template('Invoice page/sales_order_summary.html')

@market_bp.route('/purchase-orders')
def purchase_order_summary_page():
    return render_template('Invoice page/purchase_order_summary.html')

@market_bp.route('/api/purchase-orders')
def api_purchase_orders():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DelIndex, DelNoteNo, DelTransporter, DelTransportCostExcl, TransportEvoPONumber, Status FROM [mkt]._uvTransportPOStatus ORDER BY DelIndex DESC")
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    purchase_orders = [dict(zip(columns, row)) for row in rows]
    close_db_connection(cursor, conn)
    return jsonify(purchase_orders)

@market_bp.route('/api/invoices-for-delivery-note/<del_note_no>')
def api_invoices_for_delivery_note(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT InvoiceIndex, InvoiceNo, InvoiceDate, InvoiceGross, InvoiceNett, Status
        FROM [mkt]._uvInvoiceSOStatus
        WHERE InvoiceDelNoteNo = ?
        ORDER BY InvoiceDate DESC, InvoiceIndex DESC
    """, (del_note_no,))
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    invoices = [dict(zip(columns, row)) for row in rows]

    close_db_connection(cursor, conn)
    return jsonify(invoices)

@market_bp.route('/api/refresh-invoices', methods=['POST'])
def refresh_invoices():
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC [mkt].[SIGUpdateMarketFromEvoInvoices]" \
        "; EXEC [mkt].[SIGRemoveCreditNotedInvoice];")
        conn.commit()
        return jsonify({'success': True, 'message': 'Invoices refreshed successfully.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

# =========================
# Correct Invoice workflow
# =========================

@market_bp.route('/api/correct-invoice/agents')
def correct_invoice_agents():
    """List available agents (markets)."""
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT Account, Name FROM [mkt]._uvMarketAgent ORDER BY Name")
        rows = cursor.fetchall()
        return jsonify([{"id": r[0], "name": r[1]} for r in rows])
    finally:
        close_db_connection(cursor, conn)




@market_bp.route('/api/correct-invoice/old-prod-units-and-invoices/<del_note_no>')
def correct_invoice_old_prod_units_and_invoices(del_note_no):
    """
    Return production units currently used in delivery note and invoices for that delivery note.
    """
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch production units currently used in the delivery note
        cursor.execute(
            """
            SELECT DISTINCT BS.IdBlockSeason,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE H.DelNoteNo = ?
            ORDER BY BlockSeasonName
            """,
            (del_note_no,)
        )
        old_prod_units = [{"id": r[0], "name": r[1]} for r in cursor.fetchall()]
        
        # Fetch invoices for the delivery note (same as agent step)
        cursor.execute("""
            SELECT InvoiceIndex, InvoiceNo, InvoiceDate, InvoiceGross, InvoiceNett, Status
            FROM [mkt]._uvInvoiceSOStatus
            WHERE InvoiceDelNoteNo = ?
            ORDER BY InvoiceDate DESC, InvoiceIndex DESC
        """, (del_note_no,))
        invoice_rows = cursor.fetchall()
        invoice_columns = [desc[0] for desc in cursor.description]
        invoices = [dict(zip(invoice_columns, row)) for row in invoice_rows]
        
        return jsonify({"old_prod_units": old_prod_units, "invoices": invoices})
    finally:
        close_db_connection(cursor, conn)


@market_bp.route('/api/correct-invoice/all-prod-units')
def correct_invoice_all_prod_units():
    """
    Return all available production units from [mkt]._uvMarketProdUnit.
    """
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        availability = block_season_availability_sql("delivery", "BS")
        cursor.execute(f"""
            SELECT BS.IdBlockSeason,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [agr].[BlockSeasons] BS
            JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE {availability}
              AND PRJ.ActiveProject = 1
            ORDER BY BlockSeasonName
        """)
        rows = cursor.fetchall()
        return jsonify([{"id": r[0], "name": r[1]} for r in rows])
    finally:
        close_db_connection(cursor, conn)


@market_bp.route('/api/correct-invoice/lines-and-invoices')
def correct_invoice_lines_and_invoices():
    """
    Given del_note_no and old_prod_unit_id, return lines under that prod unit and the invoices
    that contain sales lines for those delivery lines.
    """
    del_note_no = request.args.get('del_note_no')
    old_prod_unit_id = request.args.get('old_prod_unit_id')
    if not del_note_no or not old_prod_unit_id:
        return jsonify({"error": "del_note_no and old_prod_unit_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Fetch delivery lines for the given production unit
        cursor.execute(
            """
            SELECT L.DelLineIndex, P.ProductDescription,
                   COALESCE(PRJ.ProjectName, CAST(BS.BSProjectId AS varchar), '-') AS BlockSeasonName
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            JOIN [mkt]._uvMarketStockItem P ON P.StockLink = L.DelLineStockId
            LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE H.DelNoteNo = ? AND L.DelLineBlockSeasonId = ?
            ORDER BY L.DelLineIndex
            """,
            (del_note_no, old_prod_unit_id,)
        )
        line_rows = cursor.fetchall()

        invoices = []
        # Find invoices containing sales lines that reference these delivery lines
        cursor.execute(
            """
        SELECT DISTINCT
            INV.InvoiceIndex,
            INV.InvoiceNo,
            INV.InvoiceDate,
            INV.InvoiceNett,
            INV.Status,
            DELL.DelLineIndex
        FROM [mkt]._uvInvoiceSOStatus INV
        JOIN [mkt].InvoiceLines ZIL
            ON ZIL.InvoiceHeaderId = INV.InvoiceIndex
        JOIN [mkt].SalesLines ZSL
            ON ZSL.SalesLineIndex = ZIL.InvoiceSaleLineIndex
        JOIN [mkt].DeliveryNoteLines DELL
            ON DELL.DelLineIndex = ZSL.SalesDelLineId
        JOIN [mkt].DeliveryNoteHeader DELH
            ON DELH.DelIndex = DELL.DelHeaderId
        WHERE DELH.DelNoteNo = ?;
            """, (del_note_no,)
        )
        invoices = [
            {"InvoiceIndex": r[0], "InvoiceNo": r[1], "InvoiceDate": r[2], "InvoiceNett": r[3], "InvoiceStatus": r[4], "DelLineIndex": r[5]}
            for r in cursor.fetchall()
        ]

        lines = [{"DelLineIndex": r[0], "ProductDescription": r[1], "ProdUnitName": r[2]} for r in line_rows]
        return jsonify({"lines": lines, "invoices": invoices})
    finally:
        close_db_connection(cursor, conn)


@market_bp.route('/api/correct-invoice/submit-agent-change', methods=['POST'])
def submit_agent_change():
    data = request.get_json(force=True)
    del_note_no = data.get('del_note_no')
    new_agent_id = data.get('new_agent_id')
    if not del_note_no or not new_agent_id:
        return jsonify({"error": "del_note_no and new_agent_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Update [mkt].the delivery note header agent (client)
        cursor.execute("""
            EXEC [SIGUpdateProcessedAgentAccount]
                @DelNoteNo = ?,
                @NewAgentAccount = ?;
            """,(del_note_no,new_agent_id,)
        )
        conn.commit()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@market_bp.route('/api/correct-invoice/submit-produnit-change', methods=['POST'])
def submit_produnit_change():
    data = request.get_json(force=True)
    del_note_no = data.get('del_note_no')
    old_prod_unit_id = data.get('old_prod_unit_id')
    new_prod_unit_id = data.get('new_prod_unit_id')
    if not del_note_no or not old_prod_unit_id or not new_prod_unit_id:
        return jsonify({"error": "del_note_no, old_prod_unit_id, new_prod_unit_id are required"}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    
    try:
        availability = block_season_availability_sql("delivery", "BS")
        cursor.execute(f"""
            SELECT BS.BSProjectId
            FROM [agr].[BlockSeasons] BS
            JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND {availability}
              AND PRJ.ActiveProject = 1
        """, (new_prod_unit_id,))
        if not cursor.fetchone():
            return jsonify({"success": False, "error": "The selected BlockSeason is not active."}), 400

        cursor.execute("""
            SELECT L.DelLineIndex
            FROM [mkt].[DeliveryNoteHeader] H
            JOIN [mkt].[DeliveryNoteLines] L ON L.DelHeaderId = H.DelIndex
            WHERE H.DelNoteNo = ? AND L.DelLineBlockSeasonId = ?
        """, (del_note_no, old_prod_unit_id))
        line_ids = [row[0] for row in cursor.fetchall()]
        if not line_ids:
            return jsonify({"success": False, "error": "No delivery lines found for the old BlockSeason"}), 404
        for line_id in line_ids:
            cursor.execute(
                """
            EXEC [mkt].[SIGChangeProcessedProject]
                @DelNoteNo = ?,
                @DelLineIndex = ?,
                @NewBlockSeasonId = ?;
                """,
                (del_note_no, line_id, new_prod_unit_id)
            )
        conn.commit()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@market_bp.route('/api/open-delivery-notes')
def api_open_delivery_notes():
    """Fetch all open (not fully invoiced) delivery notes."""
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT DISTINCT
                H.DelNoteNo,
                A.Name,
                H.DelIndex
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt]._uvMarketAgent A ON A.DCLink = H.DeliClientId
            WHERE NOT EXISTS (
                SELECT 1
                FROM [mkt].InvoiceHeader INV
                WHERE INV.InvoiceDelNoteNo = H.DelNoteNo
            )
            ORDER BY H.DelNoteNo DESC
        """)
        rows = cursor.fetchall()
        delivery_notes = [
            {"DelNoteNo": row[0], "AgentName": row[1], "DelIndex": row[2]}
            for row in rows
        ]
        return jsonify(delivery_notes)
    except Exception as e:
        print(f"Error fetching delivery notes: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        close_db_connection(cursor, conn)

