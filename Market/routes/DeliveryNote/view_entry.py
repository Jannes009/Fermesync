from flask import Blueprint, render_template, request, jsonify
from Core.auth import create_db_connection
from Core.block_season_rules import block_season_availability_sql
from datetime import datetime
from Market.routes.db_functions import get_agent_codes, get_transporter_codes, get_market_codes, get_destinations, get_block_season_options
from Market.routes import market_bp


@market_bp.route('/delivery-note/<del_note_no>')
def delivery_note(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()
    
    # Fetch delivery note header (distinct values for the header info)
    cursor.execute("""
    SELECT DelNoteNo, DelDate, 
    AGENT.Account AgentAccount,AGENT.Name AgentName, 
    DelQuantityBags DelTotalQuantity
    ,PackhouseCode, PackhouseName,
    TransporterAccount, TransporterName, 
    DelTransportCostExcl, idDestination DestinationId, DestinationDescription
    FROM mkt.DeliveryNoteHeader HEA
    JOIN mkt.[_uvMarketAgent] AGENT on AGENT.DCLink = HEA.DeliClientId
    JOIN mkt.[_uvPackhouses] PAC on PAC.WhseLink = HEA.DelMarketId
    JOIN mkt.[_uvMarketTransporter] TRANS on TRANS.TransporterAccount = HEA.DelTransporter
    JOIN mkt.[_uvDestination] DEST on DEST.idDestination = HEA.DelDestinationId
    WHERE DelNoteNo = ?
    """, (del_note_no,))
    header = cursor.fetchone()

    if not header:
        return "Delivery note not found", 404

    # Get linked count
    cursor.execute("""
        Select Count(ConsignmentID) 
        from [mkt].DeliveryNoteLines LIN
        JOIN [mkt].DeliveryNoteHeader HEA on HEA.DelIndex = LIN.DelHeaderId
        where DelNoteNo = ? AND ConsignmentID Is Not NULL
    """, (del_note_no,))
    linked_count = cursor.fetchone()[0] or 0

    # Get matched count
    cursor.execute("""
        SELECT Count(TrnConsignmentID)
        FROM [mkt]._uvDelNoteVSMktTrn
        WHERE TrnDelNoteNo = ? AND DelNoteNo IS NULL
    """, (del_note_no,))
    matched_count = cursor.fetchone()[0] or 0

    # Get discount percent
    cursor.execute("""
    Select DiscountPercent from [mkt]._uvMarketAgent
    WHERE Account = ?
    """, ( header[2],))
    discount_percent = cursor.fetchone()

    return render_template(
        'DeliveryNote/View_Delivery_note.html',
        header=header,
        linked_count=linked_count,
        matched_count=matched_count,
        discount_percent=discount_percent[0]
    )

@market_bp.route('/api/fetch_delivery_note_lines/<del_note_no>')
def fetch_delivery_note_lines(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            L.DelLineIndex,
            P.ProductDescription,
            COALESCE(PRJ.ProjectName, 'Unmapped BlockSeason') AS BlockSeasonName,
            L.DelLineBlockSeasonId,
            BS.BSSeasonYear,
            BS.BSBlockNo,
            BS.BSHa,
            C.CropDescription,
            V.VarietyCode,
            L.DelLineQuantityBags,
            ISNULL(T.DelLineTotalTotalQtySold, 0),
            ISNULL(T.DelLineTotalTotalQtySoldInv, 0)
        FROM [mkt].[DeliveryNoteHeader] H
        JOIN [mkt].[DeliveryNoteLines] L ON L.DelHeaderId = H.DelIndex
        LEFT JOIN mkt.DeliveryNoteLineTotals T on T.DelLineId = L.DelLineIndex
        LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
        LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
        LEFT JOIN [mkt]._uvMarketStockItem P ON P.StockLink = L.DelLineStockId
        LEFT JOIN [agr].[Crop] C ON C.IdCrop = BS.BSCropId
        LEFT JOIN [agr].[Variety] V ON V.IdVariety = BS.BSVarietyId
        WHERE H.DelNoteNo = ?
        ORDER BY L.DelLineIndex
    """, (del_note_no,))
    lines = cursor.fetchall()
    # Convert to list of dicts for JSON
    lines_dict = [
        {
            'dellineindex': row[0],
            'productdescription': row[1],
            'produnitname': row[2],
            'blockseasonid': row[3],
            'seasonyear': row[4],
            'blockno': row[5],
            'hectares': float(row[6]) if row[6] is not None else None,
            'crop': row[7],
            'variety': row[8],
            'dellinequantitybags': row[9],
            'totalqtysold': row[10],
            'totalqtyinvoiced': row[11]
        }
        for row in lines
    ]
    return jsonify({'lines': lines_dict})

@market_bp.route('/api/fetch_sales_note_lines/<del_note_no>')
def fetch_sales_lines(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            SalesDate,
            Product,
            SalesQty,
            SalesPrice,
            DiscountPercent,
            DiscountAmnt,
            GrossSalesAmnt,
            SalesAmnt,
            NettSalesAmnt,
            SalesLineIndex,
            InvStatus,
            InvoiceNo,
            AutoSale,
            SalesDelLineId
        FROM [mkt]._uvMarketSales
        WHERE DelNoteNo = ?
        ORDER BY AutoSale DESC, SalesDate
    """, (del_note_no,))
    sales_rows = cursor.fetchall()
    sales = []
    for row in sales_rows:
        sales.append({
            'sales_date': row[0].strftime('%Y-%m-%d') if isinstance(row[0], datetime) else row[0],
            'product': row[1],
            'qty': row[2],
            'price': row[3],
            'discount_percent': row[4],
            'discount_amount': row[5],
            'gross_amount': row[6],
            'sales_amount': row[7],
            'net_amount': row[8],
            'sales_line_index': row[9],
            'inv_status': row[10],
            'invoice_no': row[11],
            'auto_sale': row[12],
            'del_line_id': row[13]
        })
    cursor.close()
    conn.close()
    return jsonify({'lines': sales})

@market_bp.route('/submit_sales_entries', methods=['POST'])
def submit_sales_entry():
    data = request.get_json()
    lines = data.get('salesEntries')

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        total_quantity = sum(float(item['quantity']) for item in lines)
    
        # cursor.execute("Select TotalQtyInvoiced, TotalQtyDelivered from [mkt].[_uvDelQuantities] WHERE DelLineIndex = ?",
        # (lines[0]['lineId'],))
        # quantities = cursor.fetchone()
        # if(quantities[1] - quantities[0] - total_quantity < 0):
        #     print("Not enough stock")
        #     return jsonify({'success': False, 'message': 'Not enough stock'})

        print(f"Total quantity to be processed: {total_quantity}")
        # try:
        for item in lines:
            lineId = item['lineId']
            salesId = item['salesId']
            date = item['date']
            price = item['price']
            quantity = item['quantity']
            discount = item['discount']
            destroyed = 1 if item['destroyed'] else 0

            cursor.execute("""
            SELECT [DelLineStockId] 
            FROM [mkt].[DeliveryNoteLines] 
            WHERE [DelLineIndex] = ?""", 
            (lineId,))
            stockId = cursor.fetchone()[0]

            # workout price or amount
            gross_amount = float(price) * float(quantity)
            amount = gross_amount * (1 - float(discount) / 100)
            discountAmnt = gross_amount * (float(discount) / 100)

            cursor.execute("""
            SELECT AgentComm, MarketComm FROM [mkt].[_uvDelLinCommission]
            WHERE DelLineIndex = ?
            """,(lineId,))
            row = cursor.fetchone()
            agent_commission = row[0]
            market_commission = row[1]
            net_sales = float(amount) - (float(amount) * (float(agent_commission) + float(market_commission)) / 100)
            if salesId != None:
                cursor.execute("""
                UPDATE [mkt].SalesLines
                    SET SalesDate = ?, SalesQty = ?, DiscountPercent = ?, DiscountAmnt = ?, 
                    SalesAmnt = ?, SalesStockId = ?, SalesPrice = ?, GrossSalesAmnt = ?, 
                    SalesMarketComPercent = ?, SalesAgentComPercent = ?, NettSalesAmnt = ?,
                    Destroyed = ?, SalesLineTransportCostExcl = NULL
                    WHERE SalesLineIndex = ?
                """, (date, quantity, discount, discountAmnt, amount, stockId, price, 
                      gross_amount, market_commission, agent_commission, net_sales, destroyed, salesId, ))
            else:  
                cursor.execute("""
                INSERT INTO [mkt].SalesLines (
                SalesDelLineId, SalesDate, SalesQty, SalesAmnt,
                SalesPrice, SalesStockId, AutoSale, DiscountPercent,
                DiscountAmnt, GrossSalesAmnt,
                SalesMarketComPercent, SalesAgentComPercent, NettSalesAmnt,
                Destroyed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (lineId, date, quantity, amount, 
                        price, stockId, 0, discount, 
                        discountAmnt, gross_amount,
                        market_commission, agent_commission, net_sales, destroyed,))
        print("Sales entries processed successfully.")
        cursor.execute("EXEC [mkt].[SIGUpdatePackagingCost]")
        cursor.execute("EXEC [mkt].[SIGUpdateWeightTransport]")
        cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")
        print("Executed SIGUpdatePackagingCost, SIGUpdateWeightTransport, and SIGUpdateDeliveryNoteLineTotals successfully.")
        conn.commit()
    finally:
        cursor.close()
        conn.close()
    return jsonify({'success': True})

@market_bp.route('/api/available-lines/<del_note_no>')
def get_available_lines(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()

    # Fetch lines that aren't fully sold
    cursor.execute("""
        SELECT 
            DelLineIndex,
            ProductDescription,
            DelLineQuantityBags,
            TotalQtySold,
            (DelLineQuantityBags - ISNULL(TotalQtySold,0)) as available_qty
        FROM [mkt].[_uvMarketDeliveryNote]
        WHERE DelNoteNo = ?
        AND (DelLineQuantityBags - ISNULL(TotalQtySold,0)) > 0
        ORDER BY DelLineIndex
    """, (del_note_no,))
    
    lines = []
    for row in cursor.fetchall():
        lines.append({
            'dellineindex': row[0],
            'productdescription': row[1],
            'total_qty': row[2],
            'sold_qty': row[3],
            'available_qty': row[4]
        })

    cursor.close()
    conn.close()

    return jsonify({'lines': lines})

@market_bp.route('/delete_sales_entry/<int:sales_id>', methods=['DELETE'])
def delete_sales_entry(sales_id):
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            Select DocketNumber 
            from [mkt].[SalesLines]
            where SalesLineIndex = ?
        """,(sales_id,))
        docket_number = cursor.fetchone()
        rowcount = cursor.rowcount
        # Delete the entry from [mkt].the database
        cursor.execute("""
            Delete
            from [mkt].[SalesLines]
            where SalesLineIndex = ?

            Update [mkt].TRN SET Deleted = 1
            from [mkt].[MarketDataTrn] TRN 
            where DocketNumber = ?;
        """, (sales_id, docket_number[0]))
        cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")
        conn.commit()

        # Check if any rows were deleted
        if rowcount == 0:
            return jsonify({'success': False, 'message': 'No entry found to delete'}), 404

        return jsonify({'success': True, 'message': 'Entry deleted successfully'}), 200
    except Exception as e:
        print(f"Error deleting entry: {e}")
        return jsonify({'success': False, 'message': 'Failed to delete entry'}), 500
    finally:
        cursor.close()
        conn.close()

@market_bp.route('/api/unlink-consignment/<consignment_id>', methods=['POST'])
def unlink_consignment(consignment_id):
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        # Execute the stored procedure to unlink the consignment
        cursor.execute("EXEC [mkt].SIGUnlinkConsignment @ConsignmentID = ?", (consignment_id,))
        cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")
        conn.commit()

        return jsonify({'success': True, 'message': 'Consignment unlinked successfully'})
    except Exception as e:
        print(f"Error unlinking consignment: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@market_bp.route('/api/update-counts/<del_note_no>')
def update_counts(del_note_no):
    conn = create_db_connection()
    cursor = conn.cursor()

    # Get linked count
    cursor.execute("""
        Select Count(ConsignmentID) 
        from [mkt].DeliveryNoteLines LIN
        JOIN [mkt].DeliveryNoteHeader HEA on HEA.DelIndex = LIN.DelHeaderId
        where DelNoteNo = ? AND ConsignmentID Is Not NULL
    """, (del_note_no,))
    linked_count = cursor.fetchone()[0] or 0

    # Get matched count
    cursor.execute("""
        SELECT Count(TrnConsignmentID)
        FROM [mkt]._uvDelNoteVSMktTrn
        WHERE TrnDelNoteNo = ? AND DelNoteNo IS NULL
    """, (del_note_no,))
    matched_count = cursor.fetchone()[0] or 0

    cursor.close()
    conn.close()

    return jsonify({
        'linked_count': linked_count,
        'matched_count': matched_count
    })

@market_bp.route('/api/save_product', methods=['POST'])
def save_product():
    data = request.get_json()
    line_id = data.get('line_id')
    product_id = data.get('product_id')
    conn = create_db_connection()
    cursor = conn.cursor()

    try:
        query = """
        EXEC [mkt].[SIGChangeDelNoteStockItem]
            @NewStockLink = ?,
            @LineId = ?;
        """
        cursor.execute(query, (product_id, line_id))
        conn.commit()
        return jsonify({'message': 'Product updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@market_bp.route('/api/save_production_unit', methods=['POST'])
def save_production_unit():
    data = request.get_json()
    line_id = data.get('line_id')
    block_season_id = data.get('unit_id') or data.get('block_season_id')
    del_note_no = data.get('del_note_no')
    conn = create_db_connection()
    cursor = conn.cursor()

    try:
        if del_note_no:
            cursor.execute("""
                SELECT L.DelLineBlockSeasonId,
                       ISNULL(DN.TotalQtyInvoiced, 0)
                FROM [mkt].DeliveryNoteLines L
                JOIN [mkt].DeliveryNoteHeader H ON H.DelIndex = L.DelHeaderId
                LEFT JOIN [mkt]._uvMarketDeliveryNote DN ON DN.DelLineIndex = L.DelLineIndex
                WHERE H.DelNoteNo = ? AND L.DelLineIndex = ?
            """, (del_note_no, line_id))
            current_line = cursor.fetchone()
            if not current_line:
                return jsonify({'error': 'Delivery note line not found'}), 404
            if str(current_line[0]) == str(block_season_id):
                cursor.execute("""
                    SELECT BS.BSProjectId
                    FROM [agr].[BlockSeasons] BS
                    WHERE BS.IdBlockSeason = ?
                """, (block_season_id,))
            else:
                availability = block_season_availability_sql("delivery", "BS")
                cursor.execute(f"""
                    SELECT BS.BSProjectId
                    FROM [agr].[BlockSeasons] BS
                    JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
                    WHERE BS.IdBlockSeason = ?
                      AND {availability}
                      AND PRJ.ActiveProject = 1
                """, (block_season_id,))
            new_season = cursor.fetchone()
            if not new_season:
                return jsonify({'error': 'Invalid, closed, fully sold or inactive BlockSeason'}), 400
            if not current_line[1]:
                return jsonify({'error': 'The selected delivery note line has no invoiced quantity'}), 400

            cursor.execute("""
                EXEC [mkt].[SIGChangeProcessedProject]
                    @DelNoteNo = ?,
                    @DelLineIndex = ?,
                    @NewBlockSeasonId = ?
            """, (del_note_no, line_id, block_season_id))
            conn.commit()
            return jsonify({'message': 'BlockSeason updated for the selected delivery note line'})

        query = """
            UPDATE [mkt].DeliveryNoteLines
            SET DelLineBlockSeasonId = ?
            WHERE DelLineIndex = ?
        """
        availability = block_season_availability_sql("delivery", "BS")
        cursor.execute(f"""
            SELECT BS.BSProjectId
            FROM [agr].[BlockSeasons] BS
            JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            WHERE BS.IdBlockSeason = ?
              AND {availability}
              AND PRJ.ActiveProject = 1
        """, (block_season_id,))
        new_season = cursor.fetchone()
        if not new_season:
            return jsonify({'error': 'Invalid, fully sold or inactive BlockSeason'}), 400
        cursor.execute(query, (block_season_id, line_id))
        conn.commit()
        return jsonify({'message': 'Production unit updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@market_bp.route('/api/delivery-note-project-lines')
def get_delivery_note_project_lines():
    del_note_no = request.args.get('del_note_no')
    line_id = request.args.get('line_id')
    if not del_note_no or not line_id:
        return jsonify({'error': 'del_note_no and line_id are required'}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT BS.IdBlockSeason, PRJ.ProjectName,
                   BS.BSSeasonYear, BS.BSBlockNo,
                   BS.BSHa, C.CropDescription, V.VarietyCode
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            LEFT JOIN [agr].[BlockSeasons] BS ON BS.IdBlockSeason = L.DelLineBlockSeasonId
            LEFT JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
            LEFT JOIN [agr].[Crop] C ON C.IdCrop = BS.BSCropId
            LEFT JOIN [agr].[Variety] V ON V.IdVariety = BS.BSVarietyId
            WHERE H.DelNoteNo = ? AND L.DelLineIndex = ?
        """, (del_note_no, line_id))
        season = cursor.fetchone()
        if not season:
            return jsonify({'error': 'Delivery note line not found'}), 404
        cursor.execute("""
            SELECT L.DelLineIndex, P.ProductDescription
            FROM [mkt].DeliveryNoteHeader H
            JOIN [mkt].DeliveryNoteLines L ON L.DelHeaderId = H.DelIndex
            LEFT JOIN [mkt]._uvMarketStockItem P ON P.StockLink = L.DelLineStockId
            WHERE H.DelNoteNo = ? AND L.DelLineIndex = ?
        """, (del_note_no, line_id))
        lines = [{'line_id': row[0], 'product': row[1]} for row in cursor.fetchall()]
        season_name = (
            f"{season[1] or '-'} | Block {season[3] or '-'} | "
            f"{season[5] or '-'} | {season[6] or '-'} | "
            f"{season[2] or '-'} | {season[4] if season[4] is not None else '-'} ha"
        )
        return jsonify({
            'block_season_id': season[0],
            'project_name': season_name,
            'lines': lines
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@market_bp.route('/api/products')
def get_products_api():

    conn = create_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT StockLink, [ProductCode] + '-' + [ProductDescription] AS display_name 
    FROM [mkt].[_uvMarketStockItem]
    ORDER BY display_name
    """)
    products = cursor.fetchall()
    
    # Convert to list of dictionaries
    product_list = [{
        'StockLink': p.StockLink,
        'display_name': p.display_name
    } for p in products]
    
    return jsonify(product_list)


@market_bp.route('/api/production_units')
def get_producttion_units_api():
    
    conn = create_db_connection()
    cursor = conn.cursor()

    try:
        # Get products using the existing function
        block_seasons = get_block_season_options(cursor)
        
        # Convert to list of dictionaries
        production_unit_list = [{
            'UnitId': p['IdBlockSeason'],
            'UnitName': p['display_name']
        } for p in block_seasons]
        
        return jsonify(production_unit_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@market_bp.route('/api/delivery-header/<delnote_no>')
def get_delivery_header(delnote_no):
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        
        # Get header data from [mkt].the view
        cursor.execute("""
        SELECT DelNoteNo, DelDate, DeliClientId, DelMarketId,
               DelTransporter, DelQuantityBags, DelTransportCostExcl, DelDestinationId
        From [mkt].DeliveryNoteHeader	
        WHERE DelNoteNo = ?
        """, (delnote_no,))
        
        header = cursor.fetchone()
        if not header:
            return jsonify({'error': 'Delivery note not found'}), 404
        return jsonify({
            'delnoteno': header[0],
            'deldate': header[1],
            'deliclientid': header[2],
            'delmarketid': header[3],
            'deltransporter': header[4],
            'delquantitybags': header[5],
            'deltransportcostexcl': header[6],
            'destinationid': header[7]
        })
        
    except Exception as e:
        print(f"Error in get_delivery_header: {str(e)}")  # Add logging
        return jsonify({'error': str(e)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/api/save-delivery-header/<delnote_no>', methods=['POST'])
def save_delivery_header(delnote_no):
    data = request.get_json()
    new_delnoteno = data['delnoteno']
    conn = create_db_connection()
    cursor = conn.cursor()

    # If the delivery note number is being changed, update [mkt].it everywhere
    if new_delnoteno != delnote_no:
        # Check if the new DelNoteNo already exists (prevent duplicates)
        cursor.execute("SELECT COUNT(*) FROM [mkt].DeliveryNoteHeader WHERE DelNoteNo = ?", (new_delnoteno,))
        if cursor.fetchone()[0] > 0:
            return jsonify({'success': False, 'message': 'A delivery note with this number already exists.'}), 400

        # Update [mkt].the header
        cursor.execute("""
            UPDATE [mkt].DeliveryNoteHeader
            SET DelNoteNo = ?
            WHERE DelNoteNo = ?
        """, (new_delnoteno, delnote_no))

    delnote_no = new_delnoteno  # For the next update
    # Update [mkt].the rest of the fields
    cursor.execute("""
        UPDATE [mkt].DeliveryNoteHeader
        SET DelDate = ?,
            DeliClientId = ?,
            DelMarketId = ?,
            DelTransporter = ?,
            DelQuantityBags = ?,
            DelTransportCostExcl = ?,
            DelDestinationId = ?
        WHERE DelNoteNo = ? 
    """, (
        data['deldate'],
        data['deliclientid'],
        data['delmarketid'],
        data['deltransporter'],
        data['delquantitybags'],
        data['deltransportcostexcl'],
        data['destinationid'],
        delnote_no
    ))
    cursor.execute("""
    EXEC [mkt].[SIGUpdateProcessedAgentAccount]
        @DelNoteNumber = ?,
        @NewAgentId = ?;
            """,(delnote_no, data['deliclientid']))
    conn.commit()

    # Edit Transport PO
    cursor.execute("EXEC [mkt].[SIGCreateTransportPO]")
    cursor.execute("EXEC [mkt].[SIGUpdateWeightTransport]")
    cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")

    conn.commit()
    conn.close()
    return jsonify({'success': True})

@market_bp.route('/api/agents')
def get_agents():
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        
        agents = get_agent_codes(cursor)
        
        # Convert to list of dictionaries with proper format
        agent_list = [{
            'DCLink': agent[0],
            'display_name': agent[1]
        } for agent in agents]
        
        return jsonify(agent_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/api/packhouses')
def get_packhouses_api():
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        markets = get_market_codes(cursor)
        
        # Convert to list of dictionaries with proper format
        market_list = [{
            'WhseLink': market[0],
            'display_name': market[1]
        } for market in markets]
        
        return jsonify(market_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/api/transporters')
def get_transporters_api():
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        
        transporters = get_transporter_codes(cursor)
        
        # Convert to list of dictionaries with proper format
        transporter_list = [{
            'TransporterAccount': transporter[0],
            'display_name': transporter[1]
        } for transporter in transporters]
        
        return jsonify(transporter_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@market_bp.route('/api/destinations')
def get_destination_api():
    
    conn = create_db_connection()
    cursor = conn.cursor()
    
    destinations = get_destinations(cursor)
    
    # Convert to list of dictionaries with proper format
    destination_list = [{
        'DestinationId': destination[0],
        'display_name': destination[1]
    } for destination in destinations]
    
    return jsonify(destination_list)
  
    #     return jsonify({'error': str(e)}), 500
    # finally:
    #     if 'conn' in locals():
    #         conn.close()

@market_bp.route('/api/update-line-quantities', methods=['POST'])
def update_line_quantities():
    import traceback
    data = request.get_json()
    quantities = data.get('quantities', {})
    new_line_info = data.get('new_line_info', {})
    new_line_id = None

    if not quantities:
        return jsonify({'success': False, 'message': 'No quantities provided'}), 400

    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        # Insert new line if present
        if 'new' in quantities and new_line_info:
            cursor.execute("SELECT TOP 1 DelIndex FROM [mkt].DeliveryNoteHeader WHERE DelNoteNo = ?", (new_line_info['delNoteNo'],))
            header_row = cursor.fetchone()
            if not header_row:
                return jsonify({'success': False, 'message': 'Delivery note not found'}), 404
            header_id = header_row[0]
            block_season_id = new_line_info.get('block_season_id')
            availability = block_season_availability_sql("delivery", "BS")
            cursor.execute(f"""
                SELECT BS.BSProjectId
                FROM [agr].[BlockSeasons] BS
                JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
                WHERE BS.IdBlockSeason = ?
                  AND {availability}
                  AND PRJ.ActiveProject = 1
            """, (block_season_id,))
            season = cursor.fetchone()
            if not season:
                return jsonify({'success': False, 'message': 'Invalid, fully sold or inactive BlockSeason'}), 400
            production_unit_id = season[0]
            cursor.execute(
                "INSERT INTO [mkt].DeliveryNoteLines (DelHeaderId, DelLineStockId, DelLineBlockSeasonId, DelLineQuantityBags) VALUES (?, ?, ?, ?)",
                (header_id, new_line_info['product_id'], block_season_id, new_line_info['quantity'])
            )
            conn.commit()  # commit insert so subsequent select finds it
            cursor.execute("SELECT TOP 1 DelLineIndex FROM [mkt].DeliveryNoteLines WHERE DelHeaderId = ? ORDER BY DelLineIndex DESC", (header_id,))
            new_line_id = cursor.fetchone()[0]
            quantities[new_line_id] = quantities['new']
            del quantities['new']

        # Validate header exists and totals
        first_line_id = next(iter(quantities.keys()))
        cursor.execute("""
            SELECT DelHeaderId, DelQuantityBags
            FROM [mkt].DeliveryNoteLines LIN
            JOIN [mkt].DeliveryNoteHeader HEA ON HEA.DelIndex = LIN.DelHeaderId
            WHERE DelLineIndex = ?
        """, (first_line_id,))
        result = cursor.fetchone()
        if not result:
            return jsonify({'success': False, 'message': 'Line not found'}), 404
        header_id, header_total = result

        total_new_quantity = sum(float(v) for v in quantities.values())
        if total_new_quantity != float(header_total):
            return jsonify({'success': False, 'message': f'Total quantity must equal {header_total} bags'}), 400

        # Validate individual line constraints
        for line_id, new_qty in quantities.items():
            cursor.execute("SELECT TotalQtySold, TotalQtyInvoiced FROM [mkt]._uvMarketDeliveryNote WHERE DelLineIndex = ?", (line_id,))
            row = cursor.fetchone()
            if not row:
                return jsonify({'success': False, 'message': f'Line {line_id} not found'}), 404
            sold_qty, invoiced_qty = row
            min_qty = sold_qty or 0
            if float(new_qty) < float(min_qty):
                return jsonify({'success': False, 'message': f'Quantity for line {line_id} cannot be less than {min_qty} bags (sold quantity)'}), 400

        # Perform updates inside transaction and run maintenance stored procs individually
        for line_id, new_qty in quantities.items():
            cursor.execute("UPDATE [mkt].DeliveryNoteLines SET DelLineQuantityBags = ? WHERE DelLineIndex = ?", (new_qty, line_id))

        # run maintenance procedures one by one and check for errors
        try:
            cursor.execute("EXEC [mkt].[SIGUpdatePackagingCost]")
            cursor.execute("EXEC [mkt].[SIGUpdateWeightTransport]")
            cursor.execute("EXEC [mkt].[SIGUpdateDeliveryNoteLineTotals]")
            conn.commit()
        except Exception as dbexc:
            conn.rollback()
            tb = traceback.format_exc()
            print("DB maintenance/commit failed:", dbexc, tb)
            # try to surface helpful message
            return jsonify({'success': False, 'message': 'Database error during maintenance/commit', 'detail': str(dbexc)}), 500

        return jsonify({
            'success': True,
            'quantities': {str(k): v for k, v in quantities.items()},
            'new_line_id': new_line_id,
            'message': 'Quantities updated successfully'
        })
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        tb = traceback.format_exc()
        print("Error in update_line_quantities:", e, tb)
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        try:
            cursor.close()
        except Exception:
            pass
        try:
            conn.close()
        except Exception:
            pass

@market_bp.route('/api/delete-delivery-line/<int:line_id>', methods=['DELETE'])
def delete_delivery_line(line_id):
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        # Optionally, add safety checks here (e.g., not deleting if sold/invoiced qty > 0)
        cursor.execute("""
            DELETE FROM [mkt].DeliveryNoteLines WHERE DelLineIndex = ?
            DELETE FROM [mkt].DeliveryNoteLineTotals WHERE DelLineId = ?
        """, (line_id, line_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return jsonify({'success': False, 'message': 'No line found to delete'}), 404
        return jsonify({'success': True, 'message': 'Line deleted successfully'})
    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close() 

@market_bp.route('/api/linked_lines')
def api_linked_lines():
    delnote_no = request.args.get('delnote_no')
    conn = create_db_connection()
    cursor = conn.cursor()
    query = '''
    SELECT DelHeaderId, DelNoteNo, DelLineStockId, DelProductDescription, DelQtySent, TotalSalesQty, TotalInvoicedQty,
           TrnConsignmentID, TrnDelNoteNo, TrnProduct, TrnVariety, TrnSize, TrnClass, TrnMass, TrnBrand, TrnQtySent,
           DelLineIndex
    FROM [mkt]._uvDelNoteVSMktTrn
    WHERE DelNoteNo = ? OR TrnDelNoteNo = ?
    '''
    cursor.execute(query, (delnote_no, delnote_no))
    columns = [col[0] for col in cursor.description]
    lines = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(lines)

    
@market_bp.route('/api/dockets')
def api_dockets():
    consignment_id = request.args.get('consignment_id')
    conn = create_db_connection()
    cursor = conn.cursor()
    # Replace DocketsTable and fields with your actual table/fields
    query = '''
    SELECT DocketNumber, QtySold, Price, SalesValue, DateSold
    FROM [mkt].MarketDataTrn
    WHERE ConsignmentID = ?
    '''
    cursor.execute(query, (consignment_id,))
    columns = [col[0] for col in cursor.description]
    dockets = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(dockets)


@market_bp.route('/api/delivery_note_lines')
def api_delivery_note_lines():
    del_line_index = request.args.get('del_line_index')
    conn = create_db_connection()
    cursor = conn.cursor()
    query = '''
    SELECT SalesQty, SalesPrice, GrossSalesAmnt, DiscountPercent, DiscountAmnt, AutoSale, SalesDate, InvoiceNo
    FROM [mkt]._uvMarketSales
    WHERE SalesDelLineId = ?
    ORDER BY AutoSale DESC
    '''
    cursor.execute(query, (del_line_index,))
    columns = [col[0] for col in cursor.description]
    lines = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify(lines)

@market_bp.route('/api/order-status/<delnote_no>')
def get_order_status(delnote_no):
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        # Transport PO Status
        cursor.execute("""
            SELECT TOP 1 Status
            FROM [mkt]._uvTransportPOStatus
            WHERE DelNoteNo = ?
        """, (delnote_no,))
        result = cursor.fetchone()
        status = result[0] if result else None

        # Invoice existence
        cursor.execute("""
            SELECT COUNT(1) 
            FROM mkt.DeliveryNoteHeader DNH
            JOIN mkt.DeliveryNoteLines DNL on DNL.DelHeaderId = DNH.DelIndex
            JOIN mkt.SalesLines SAL on SAL.SalesDelLineId = DNL.DelLineIndex
            WHERE DelNoteNo = ?
        """, (delnote_no,))
        invoice_count = cursor.fetchone()[0]

        return jsonify({
            'status': status,
            'isProcessed': status == 'Processed',
            'hasInvoice': invoice_count > 0
        })

    except Exception as e:
        print(f"Error in get_order_status: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if 'conn' in locals():
            conn.close()



