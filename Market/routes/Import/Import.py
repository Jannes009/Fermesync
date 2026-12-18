from flask import render_template, request, jsonify, Response, stream_with_context
import logging
import os
import tempfile
import threading
from flask_login import current_user
from Market.routes.Import.freshlinq import Freshlinq, process_excel as process_freshlinq_excel
from Market.routes.Import.technofresh import Technofresh, insert_data as insert_technofresh_data
from flask_login import current_user
from Market.routes import market_bp
from Market.routes.Import.user_services import get_services_for_user
from Core.auth import create_db_connection, close_db_connection

@market_bp.route('/import/main', methods=['GET'])
def import_page():
    services = get_services_for_user(current_user.id)

    # normalize to a simple list of service_type strings for the template
    if isinstance(services, dict):
        service_list = services.get('service_type') or []
        if isinstance(service_list, str):
            service_list = [service_list]
    elif isinstance(services, list):
        service_list = [s.get('service_type') if isinstance(s, dict) else s for s in services]
    else:
        service_list = []

    return render_template("Import/import.html", services=service_list)

logging.basicConfig(level=logging.INFO)

@market_bp.route('/import/get_imported_results', methods=['GET'])
def get_import_results():
    conn = create_db_connection()
    cursor = conn.cursor()

    # Fetch data from _uvMarketTrnConsignments
    cursor.execute("""
    SELECT LINConsignmentIDExist, HEADelNoteNoExist, DelNoteNo, 
    ConsignmentID, Agent, Product, 
    Variety, Size, Class, Mass_kg,
    Brand, QtySent, TotalSalesValue,
    TotalQtySold,
    AveragePrice FROM [mkt]._uvMarketTrnConsignments
    """)
    rows = cursor.fetchall()

    # Get column names
    column_names = [column[0] for column in cursor.description]

    # Process data into [mkt].list of dictionaries
    results = [dict(zip(column_names, row)) for row in rows]
    # Close connections
    cursor.close()
    conn.close()

    return jsonify(results)


@market_bp.route('/import/get_dockets', methods=['GET'])
def get_dockets():
    consignment_id = request.args.get('consignment_id')
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DocketNumber, QtySold, Price, SalesValue, DateSold
        FROM [mkt].MarketDataTrn
        WHERE ConsignmentID = ?
    """, (consignment_id,))

    dockets = cursor.fetchall()
    conn.close()

    return jsonify([{
        "DocketNumber": row[0],
        "QtySold": row[1],
        "Price": row[2],
        "SalesValue": row[3],
        "Date": row[4], 
    } for row in dockets])


@market_bp.route("/import/update_market_del_note_no", methods=["POST"])
def update_market_del_note_no():
    data = request.json  # Extract JSON data from the frontend
    new_del_note_no = data.get("newDelNoteNo")  # Ensure key matches frontend
    old_del_note_no = data.get("oldDelNoteNo")  # Ensure key matches frontend

    if not new_del_note_no or not old_del_note_no:
        return jsonify({"status": "error", "message": "Missing required fields"}), 400

    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE [mkt].MarketDataTrn SET DelNoteNo = ?
            FROM [mkt].MarketDataTrn
            WHERE DelNoteNo = ?
        """, (new_del_note_no, old_del_note_no))
        
        conn.commit()  # Commit changes
        return jsonify({"status": "success", "message": "Market Del Note No updated successfully"})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

    finally:
        cursor.close()
        conn.close()

        
# @import_bp.route('/import/upload_excel', methods=['POST'])
# @role_required()
# def upload_excel():
#     file = request.files.get('file')
#     if not file:
#         return jsonify({"results": [{"file": "N/A", "status": "Failed", "message": "No file selected!"}]}), 400

#     try:
#         count = insert_data(file)  # Import the data and get the count of inserted rows

#         return jsonify({
#             "results": [{
#                 "file": file.filename,
#                 "status": "Success" if count > 0 else "Failed",
#                 "message": f"{count} lines imported successfully!" if count > 0 else "No lines imported"
#             }]
#         }), 200

#     except Exception as e:
#         return jsonify({
#             "results": [{
#                 "file": file.filename if file else "Unknown",
#                 "status": "Failed",
#                 "message": str(e)
#             }]
#         }), 500

@market_bp.route('/import/manual_import', methods=['POST'])
def manual_import():
    service = request.form.get('service')
    upload = request.files.get('file')

    if service not in {'Technofresh', 'FreshLinq'}:
        return jsonify({"success": False, "message": "Select a valid import service."}), 400
    if not upload or not upload.filename:
        return jsonify({"success": False, "message": "Select an Excel file to import."}), 400

    file_path = None
    try:
        suffix = os.path.splitext(upload.filename)[1].lower()
        if suffix not in {'.xls', '.xlsx'}:
            return jsonify({"success": False, "message": "Only .xls and .xlsx files are supported."}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temporary_file:
            upload.save(temporary_file)
            file_path = temporary_file.name

        if service == 'Technofresh':
            count = insert_technofresh_data(file_path, current_user)
            message = f"{count} records imported successfully."
        else:
            messages = list(process_freshlinq_excel(file_path, current_user))
            errors = [message for message in messages if 'ERROR' in message]
            if errors:
                return jsonify({"success": False, "message": errors[-1].replace('data: ', '').strip()}), 400
            message = 'FreshLinq file imported successfully.'

        return jsonify({"success": True, "message": message})
    except Exception as ex:
        logging.exception("Manual %s import failed", service)
        return jsonify({"success": False, "message": str(ex)}), 400
    finally:
        if file_path:
            try:
                os.remove(file_path)
            except OSError:
                logging.warning("Could not remove manual import file %s", file_path)

@market_bp.route('/import/auto_import', methods=['GET'])
def auto_import():
    def generate_status():
        def yield_status(message):
            # Yield message in SSE format and give a small delay for delivery
            yield f"data: {message}\n\n"

        service = request.args.get('service')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        if not service:
            yield from yield_status("ERROR: Missing service parameter.")
            return
        if not start_date or not end_date:
            yield from yield_status("ERROR: Missing start_date or end_date.")
            return

        if service == "Technofresh":
            # extract_technofresh should also be updated similarly (not shown here)
            yield from Technofresh(current_user, start_date, end_date)
        elif service == "FreshLinq":
            yield from Freshlinq(current_user, start_date)

        else:
            yield from yield_status("ERROR: Invalid service type.")

    return Response(stream_with_context(generate_status()), content_type="text/event-stream")

def get_consignment_details(consignment_id):
    query = """
    SELECT DISTINCT 
        Product ,Variety ,Class ,Mass_kg ,Size ,QtySent ,Brand ,DelNoteNo
    FROM [mkt].[MarketDataTrn]
    WHERE ConsignmentID = ?
    """
    
    matches_query = """
    Select 
    LIN.DelLineIndex ,Crop ,Variety ,Class ,Mass
	,Size ,Brand ,DelLineQuantityBags	
    from [mkt].[DeliveryNoteHeader] HEA
    JOIN [mkt].[DeliveryNoteLines] LIN on LIN.DelHeaderId = HEA.DelIndex
    JOIN [mkt].[ProductStockItem] STK
    on STK.ProductEvoStockLink = LIN.DelLineStockId
    Where DelNoteNo = ? and ConsignmentID is NULL
    """
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        # Get consignment details
        cursor.execute(query, (consignment_id,))
        consignment = cursor.fetchone()
        if not consignment:
            return jsonify({"error": "Consignment not found"}), 404

        consignment_details = {
            "ImportProduct": consignment[0],
            "ImportVariety": consignment[1],
            "ImportClass": consignment[2],
            "ImportMass": consignment[3],
            "ImportSize": consignment[4],
            "ImportQty": consignment[5],
            "ImportBrand": consignment[6]
        }
        DelNoteNo = consignment[7]

        # Get top matches
        cursor.execute(matches_query, (DelNoteNo,))
        matches = cursor.fetchall()

        matches_list = [
            {
                "DelLineIndex": row[0],
                "LineProduct": row[1],
                "LineMass": row[4],
                "LineClass": row[3],
                "LineSize": row[5],
                "LineVariety": row[2],
                "LineQty": row[7],
                "LineBrand": row[6]
            }
            for row in matches
        ]

        return jsonify({
            "consignment_details": consignment_details,
            "matches": matches_list
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        try: cursor.close()
        except Exception: pass
        try: conn.close()
        except Exception: pass

@market_bp.route("/import/get_consignment_details", methods=["GET"])
def fetch_consignment_details():
    consignment_id = request.args.get("consignment_id")

    if not consignment_id:
        return jsonify({"error": "Consignment ID is required"}), 400

    return get_consignment_details(consignment_id)


def run_match_followup_procedures():
    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC [mkt].[SIGUpdatePackagingCost]")
        cursor.execute("EXEC [mkt].[SIGUpdateWeightTransport]")
        cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")
        conn.commit()
        logging.info("Finished background procedures after matching a consignment.")
    except Exception:
        if conn:
            conn.rollback()
        logging.exception("Background procedures failed after matching a consignment.")
    finally:
        close_db_connection(conn, cursor)


@market_bp.route("/import/match_consignment", methods=["POST"])
def match_consignment():
    data = request.get_json()
    
    consignment_id = data.get('consignment_id')
    line_id = data.get('line_id')
    query = """
    UPDATE [mkt].DeliveryNoteLines
    SET ConsignmentID = ?
    WHERE DelLineIndex = ?
    """

    try:
        conn = create_db_connection() 
        cursor = conn.cursor()

        # Execute the update query
        cursor.execute(query, (consignment_id, line_id))
        conn.commit()

        # Check if any rows were affected
        if cursor.rowcount == 0:
            return jsonify({"error": "No matching line found for the given line ID."}), 404
        
        cursor.execute("EXEC mkt.SIGCreateSalesFromTrn")
        conn.commit()

        threading.Thread(
            target=run_match_followup_procedures,
        ).start()

        return jsonify({
            "message": "Match saved. Packaging, transport, and delivery note totals are updating in the background."
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        conn.close()

@market_bp.route("/import/discard_consignment", methods=["POST"])
def discard_consignment(consignment_id=None):
    # Try to get from JSON body first
    data = request.get_json()
    if data:
        consignment_id = data.get('consignment_id')
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE [mkt].MarketDataTrn
            SET Deleted = 1
            WHERE ConsignmentID = ?
        """, (consignment_id,))
        conn.commit()
        affected = cursor.rowcount
        if affected == 0:
            return jsonify({"status": "error", "message": "No consignment found to discard."}), 404
        return jsonify({"status": "success", "message": "Consignment discarded successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

