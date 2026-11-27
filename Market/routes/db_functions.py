from Core.block_season_rules import block_season_availability_sql


def get_header_by_id(entry_id, cursor):
    # Fetch the entry data from [mkt].the header table
    cursor.execute("SELECT * FROM [mkt].[ZZDeliveryNoteHeader] WHERE [DelIndex] = ?", (entry_id,))
    entry = cursor.fetchone()
    return entry

def del_note_number_to_del_id(header_number, cursor):
    # Fetch the entry data from [mkt].the header table
    cursor.execute("SELECT DelIndex FROM [mkt].[ZZDeliveryNoteHeader] WHERE [DelNoteNo] = ?", (header_number,))
    entry = cursor.fetchone()
    return entry

def get_lines_by_foreign_key(foreign_key, cursor):
    cursor.execute("SELECT * FROM [mkt].[ZZDeliveryNoteLines] WHERE [ZZIDelNoteId] = ?", (foreign_key,))
    products = cursor.fetchall()
    return products

def get_agent_codes(cursor):
    query = """
    SELECT DCLink, [Account] + '-' + [Name] AS display_name FROM [mkt].[_uvMarketAgent]
    ORDER BY display_name 
    """
    cursor.execute(query)
    agent_codes = cursor.fetchall()
    return agent_codes


def get_transporter_codes(cursor):
    query = """
    SELECT [TransporterAccount], [TransporterAccount] + '-' + [TransporterName] AS display_name FROM [mkt]._uvMarketTransporter
    ORDER BY display_name 
    """
    cursor.execute(query)
    transporter_codes = cursor.fetchall()
    return transporter_codes

def get_market_codes(cursor):
    query = """
    SELECT WhseLink, [MarketCode] + '-' + [MarketName] AS display_name FROM [mkt].[_uvMarkets]
    ORDER BY display_name 
    """
    cursor.execute(query)
    market_codes = cursor.fetchall()
    return market_codes


def get_destinations(cursor):
    query = """
    SELECT idDestination, DestinationCode FROM [mkt]._uvDestination
    ORDER BY DestinationCode
    """
    cursor.execute(query)
    destinations = cursor.fetchall()
    return destinations

def get_production_unit_codes(cursor):
    query = """
    SELECT ProjectLink, [ProjectCode] + '-' + [ProjectName] AS display_name FROM [mkt].[_uvMarketProdUnit]
    ORDER BY display_name 
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def get_block_season_options(cursor, project_ids=None):
    project_filter = ""
    params = []
    if project_ids is not None:
        if not project_ids:
            return []
        project_filter = f"AND PRJ.MainProjectLink IN ({','.join('?' for _ in project_ids)})"
        params.extend(project_ids)
    availability = block_season_availability_sql("delivery", "BS")
    cursor.execute(f"""
        SELECT
            BS.IdBlockSeason,
            BS.BSProjectId,
            BS.BSSeasonYear,
            BS.BSBlockNo,
            BS.BSHa,
            BS.BSPlantDate,
            BS.BSHarvestDate,
            PRJ.ProjectCode,
            PRJ.ProjectName,
            C.CropDescription,
            V.VarietyCode,
            BS.BSIsActive,
            BS.BSAllowDeliveryNotes
        FROM [agr].[BlockSeasons] BS
        JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
        LEFT JOIN [agr].[Crop] C ON C.IdCrop = BS.BSCropId
        LEFT JOIN [agr].[Variety] V ON V.IdVariety = BS.BSVarietyId
        WHERE {availability}
          AND PRJ.ActiveProject = 1
          {project_filter}
        ORDER BY BS.BSSeasonYear DESC, PRJ.ProjectName, BS.BSBlockNo
    """, tuple(params))
    rows = cursor.fetchall()
    columns = [column[0] for column in cursor.description]
    options = [dict(zip(columns, row)) for row in rows]
    for option in options:
        project = option.get("ProjectName") or option.get("ProjectCode") or str(option["BSProjectId"])
        crop = option.get("CropDescription") or "-"
        variety = option.get("VarietyCode") or "-"
        block_no = option.get("BSBlockNo") or "-"
        season = option.get("BSSeasonYear")
        hectares = option.get("BSHa")
        option["display_name"] = (
            f"{project} | Block {block_no} | {crop} | {variety} | "
            f"{season} | {hectares if hectares is not None else '-'} ha"
        )
    return options


def get_block_season_project(cursor, block_season_id, project_ids=None):
    project_filter = ""
    params = [block_season_id]
    if project_ids is not None:
        if not project_ids:
            return None
        project_filter = f"AND PRJ.MainProjectLink IN ({','.join('?' for _ in project_ids)})"
        params.extend(project_ids)
    availability = block_season_availability_sql("delivery", "BS")
    cursor.execute(f"""
        SELECT BS.IdBlockSeason, BS.BSProjectId
        FROM [agr].[BlockSeasons] BS
        JOIN [cmn]._uvProject PRJ ON PRJ.ProjectLink = BS.BSProjectId
        WHERE BS.IdBlockSeason = ?
          AND {availability}
          AND PRJ.ActiveProject = 1
          {project_filter}
    """, tuple(params))
    return cursor.fetchone()


def get_products(cursor):
    query = """
    SELECT StockLink, [ProductCode] + '-' + [ProductDescription] AS display_name 
    FROM [mkt].[_uvMarketProduct]
    ORDER BY display_name
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in rows]

def agent_code_to_agent_name(agent_code,cursor):
    query = "SELECT DCLink, [Account] + '-' + [Name] AS display_name, [Name] FROM [mkt].[_uvMarketAgent] WHERE [DCLink] = ?"
    cursor.execute(query,(agent_code,))
    agent_name = cursor.fetchone()
    return agent_name

def market_Id_to_market_name(marketId,cursor):
    query = "SELECT WhseLink, [MarketCode] + '-' + [MarketName] AS display_name FROM [mkt].[_uvMarkets] WHERE [WhseLink] = ?"
    cursor.execute(query,(marketId,))
    market_name = cursor.fetchone()
    return market_name

def transporter_account_to_transporter_name(transporterAccount,cursor):
    query = "SELECT [TransporterAccount], [TransporterAccount] + '-' + [TransporterName] AS display_name FROM [mkt]._uvMarketTransporter WHERE [TransporterAccount] = ?"
    cursor.execute(query,(transporterAccount,))
    transporter_name = cursor.fetchone()
    return transporter_name

def project_link_to_production_unit_name(projectLink,cursor):
    query = "SELECT ProjectLink, [ProjectCode] + '-' + [ProjectName] AS display_name FROM [mkt].[_uvMarketProdUnit] WHERE [ProjectLink] = ?"
    cursor.execute(query,(projectLink,))
    production_unit_name = cursor.fetchone()
    return production_unit_name

def get_stock_id(lineId, cursor):
    query = "SELECT [DelLineStockId] FROM [mkt].[ZZDeliveryNoteLines] WHERE [DelLineIndex] = ?"
    cursor.execute(query, (lineId,))
    row = cursor.fetchone()
    
    if row:
        return row[0]  # Extract the first column value (DelLineStockId)
    return None  # Return None if no matching row is found

def get_stock_name(stockId, cursor):
    query = "Select ProductDescription from [mkt].[_uvMarketProduct] Where StockLink = ?"
    cursor.execute(query,(stockId,))
    name = cursor.fetchone()
    return name

def get_invoice_id(invoiceNumber, cursor):
    query = "Select InvoiceIndex from [mkt].[ZZInvoiceHeader] Where InvoiceNo = ?"
    cursor.execute(query,(invoiceNumber,))
    invoice_id = cursor.fetchone()
    return int(invoice_id[0])

def production_unit_name_to_production_unit_id(productionUnitName, cursor):
    query = "Select ProjectLink from [mkt].[_uvMarketProdUnit] Where ProjectName = ?"
    cursor.execute(query,(productionUnitName,))
    production_unit_id = cursor.fetchone()
    return int(production_unit_id[0])

