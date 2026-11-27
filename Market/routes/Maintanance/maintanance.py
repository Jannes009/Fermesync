from flask import jsonify, request, render_template
from flask_login import login_required
from Core.auth import create_db_connection, close_db_connection
from Market.routes.db_functions import (
    get_production_unit_codes, get_market_codes,
    get_transporter_codes, get_block_season_options
)
from pyodbc import IntegrityError
from Market.routes.db_functions import get_products
import pyodbc as odbc

from Market.routes import market_bp

def fetch_data(cursor):
    # Execute multiple queries in one go
    cursor.execute("""
        SELECT * FROM [mkt].ZZProduct;
        SELECT * FROM [mkt].ZZProductType;
        SELECT * FROM [mkt].ZZProductSize;
        SELECT * FROM [mkt].ZZProductWeight;
        SELECT * FROM [mkt].ZZProductBrand;
        Select * from [mkt].ZZProductClass;
        Select OutputidTaxRate, OutputTaxRate from [mkt].[_uvMarketTaxRates]
    """)

    # Initialize an empty dictionary to store the results
    data = {
        "products": [],
        "types": [],
        "sizes": [],
        "weights": [],
        "brands": [],
        "class": [],
        "tax_rates": [],
    }

    # Fetch the first result set for ZZProduct
    data["products"] = cursor.fetchall()
    cursor.nextset()  # Move to the next result set

    # Fetch the second result set for ZZProductType
    data["types"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the third result set for ZZProductSize
    data["sizes"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the fourth result set for ZZProductWeight
    data["weights"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the fifth result set for ZZProductBrand
    data["brands"] = cursor.fetchall()
    cursor.nextset()

    # fetch the sixth result set for ProductClass
    data["class"] = cursor.fetchall()
    cursor.nextset()

    # fetch the sixth result set for ProductClass
    data["tax_rates"] = cursor.fetchall()


    # Process data into [mkt].structured JSON format
    result = {
        "products": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["products"]],
        "types": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["types"]],
        "sizes": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["sizes"]],
        "weights": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["weights"]],
        "brands": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["brands"]],
        "class": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["class"]],
        "tax_rates": [{"id": row[0], "code": row[1]} for row in data["tax_rates"]],
    }
    return result

@market_bp.route('/maintanance/create-product', methods=['GET'])
def render_create_product():
    return render_template('Maintanance/create_product.html')  # Ensure the path to your HTML is correct

@market_bp.route('/maintanance/fetch-product-data', methods=['GET'])
def fetch_product_data():
    conn = create_db_connection()
    cursor = conn.cursor()
    result = fetch_data(cursor)
    return jsonify(result)

@market_bp.route('/maintanance/create-product', methods=['POST'])
def create_product():
    # Connect to SQL Server
    conn = create_db_connection()
    cursor = conn.cursor()

    # Collect data from [mkt].the form
    stock_item_code = request.form.get('generatedProductCode')
    product_code = request.form.get('productCode')
    type_code = request.form.get('typeCode')
    class_code = request.form.get('classCode')
    size_code = request.form.get('sizeCode')
    weight_code = request.form.get('weightCode')
    brand_code = request.form.get('brandCode')
    output_tax_rate = request.form.get('taxRate')

    print(output_tax_rate, stock_item_code, product_code, type_code)
    query = "SELECT InputidTaxRate FROM [mkt].[_uvTaxRates] WHERE OutputidTaxRate = ?"
    cursor.execute(query, (output_tax_rate,))
    input_tax_rate = cursor.fetchone()

    if not all([product_code, type_code, class_code, size_code, weight_code, brand_code]):
        print("Not all fields entered")
        return jsonify({"error": "All fields are required"}), 400

    # SQL Insert Query
    query = """
    INSERT INTO [mkt].[ZZProductStockItem] (ProductStockItemCode, ProductIndex, ProductClassIndex, ProductWeightIndex, 
    ProductSizeIndex, ProductTypeIndex, ProductBrandIndex,
    [ProductOutputidTaxRate], [ProductInputidTaxRate])
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    values = (stock_item_code, product_code, class_code, weight_code, size_code, type_code, brand_code,
              output_tax_rate, input_tax_rate[0])

    try:

        cursor.execute(query, values)
        conn.commit()
        cursor.execute("EXEC [mkt].[SIGCreateEvoStockItem]")
        conn.commit()
    except IntegrityError as e:
        print(e)
        if "Violation of UNIQUE KEY constraint" in str(e):
            return jsonify({
                "error": f"Product with code '{stock_item_code}' already exists."
            }), 409  # 409 Conflict
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Retrieve updated product options
    try:
        product_options = get_products(cursor)
        print(product_options)
    finally:
        cursor.close()
        conn.close()

    # Return success message and updated product options
    return jsonify({
        "success": "Product created successfully",
        "productOptions": [{"value": row['StockLink'], "text": row['display_name']} for row in product_options]
    }), 200


@market_bp.route('/maintanance/add-item', methods=['POST'])
def add_item():
    try:
        data = request.get_json()

        field_type = data['fieldType']
        new_code = data['newCode']
        new_description = data['newDescription']
        
        conn = create_db_connection()
        cursor = conn.cursor()
        
        # Prepare your SQL based on the field_type
        if field_type == 'product':
            query = "INSERT INTO [mkt].ZZProduct (ProductCode, ProductDescription) VALUES (?, ?)"
            id_query = "Select ProductIndex from [mkt].ZZProduct Where ProductCode = ?"
        elif field_type == 'type':
            query = "INSERT INTO [mkt].ZZProductType (ProductTypeCode, ProductTypeDescription) VALUES (?, ?)"
            id_query = "Select ProductTypeIndex from [mkt].ZZProductType Where ProductTypeCode = ?"
        elif field_type == 'class':
            query = "INSERT INTO [mkt].ZZProductClass(ProductClassCode, ProductClassDescription) VALUES (?, ?)"
            id_query = "Select ProductClassIndex from [mkt].ZZProductClass Where ProductClassCode = ?"
        elif field_type == 'size':
            query = "INSERT INTO [mkt].ZZProductSize(ProductSizeCode, ProductSizeDescription) VALUES (?, ?)"
            id_query = "Select ProductSizeIndex from [mkt].ZZProductSize Where ProductSizeCode = ?"
        elif field_type == 'weight':
            query = "INSERT INTO [mkt].ZZProductWeight(ProductWeightCode, ProductWeightDescription) VALUES (?, ?)"
            id_query = "Select ProductWeightIndex from [mkt].ZZProductWeight Where ProductWeightCode = ?"
        elif field_type == 'brand':
            query = "INSERT INTO [mkt].ZZProductBrand(ProductBrandCode, ProductBrandDescription) VALUES (?, ?)"
            id_query = "Select ProductBrandIndex from [mkt].ZZProductBrand Where ProductBrandCode = ?"
        
        cursor.execute(query, (new_code, new_description))
        cursor.execute(id_query,(new_code,))
        item_id = cursor.fetchone()
        conn.commit()
        
        conn.close()
        data = [ field_type + "Code", field_type + "Description", [item_id[0], new_code, new_description],]
        return jsonify({'success': True, "message": "Item added successfully!", "data":data}), 201
    
    except odbc.IntegrityError as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'error': "Item Code already exists"})
    
    except odbc.ProgrammingError as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'error': "Description exceeded the maximum character count"})
    
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@market_bp.route('/maintanance/update_tax_rate', methods=['POST'])
@login_required
def update_tax_rate():
    data = request.get_json()
    tax_rate = data.get('taxRate')
    return jsonify(success=True, message="Tax rate updated successfully")

@market_bp.route('/maintanance/', methods=['GET'])
@login_required
def maintanance_page():
    return render_template('Maintanance/maintanance.html')

@market_bp.route('/maintanance/get_agents_full', methods=['GET'])
@login_required
def get_agents_full():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            DCLink, Account, Name, GroupCode, MarketComm, AgentComm, 
            DiscountPercent 
        FROM [mkt]._uvMarketAgent
    """)
    agents = cursor.fetchall()
    close_db_connection(cursor, conn)
    result = [
        {
            "DCLink": row[0],
            "Account": row[1],
            "Name": row[2],
            "GroupCode": row[3],
            "MarketComm": row[4],
            "AgentComm": row[5],
            "DiscountPercent": row[6]
        }
        for row in agents
    ]
    return jsonify(result)

@market_bp.route('/maintanance/get_production_units', methods=['GET'])
@login_required
def get_production_units():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT ProjectLink, [ProjectCode] + '-' + [ProjectName] AS display_name
    FROM [mkt].[_uvMarketProdUnit]
    ORDER BY display_name
    """)
    units = cursor.fetchall()
    close_db_connection(cursor, conn)
    result = [
        {"Code": row.ProjectLink, "Name": row.display_name} for row in units
    ]
    return jsonify(result)


@market_bp.route('/maintanance/get_block_seasons', methods=['GET'])
@login_required
def get_block_seasons():
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        return jsonify(get_block_season_options(cursor))
    finally:
        close_db_connection(cursor, conn)

@market_bp.route('/maintanance/get_packhouses', methods=['GET'])
@login_required
def get_packhouses():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT WhseLink, [MarketCode] + '-' + [MarketName] AS display_name FROM [mkt].[_uvMarkets]
    ORDER BY display_name
    """)
    packhouses = cursor.fetchall()
    close_db_connection(cursor, conn)
    result = [
        {"Code": row.WhseLink, "Name": row.display_name} for row in packhouses
    ]
    return jsonify(result)

@market_bp.route('/maintanance/get_transporters', methods=['GET'])
@login_required
def get_transporters():
    conn = create_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
                   SELECT [TransporterAccount], [TransporterName], GroupCode
                   FROM [mkt]._uvMarketTransporter
                    ORDER BY [TransporterName]
                   """)
    transporters = cursor.fetchall()
    close_db_connection(cursor, conn)
    result = [
        {"Code": row[0], "Name": row[1], "Group": row[2]} for row in transporters
    ]
    return jsonify(result)

@market_bp.route('/maintanance/update_agent', methods=['POST'])
@login_required
def update_agent_maintenance():
    data = request.get_json()
    dclink = data.get('DCLink')
    agent_comm = data.get('AgentComm')
    market_comm = data.get('MarketComm')
    discount = data.get('DiscountPercent')
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC mkt.SIGUpdateClient @DCLink = ?, @AgentComm = ?, @MarketComm = ?, @DiscountPercent = ?", (dclink, agent_comm, market_comm, discount))
        conn.commit()
        close_db_connection(cursor, conn)
        return jsonify(success=True, message="Agent updated successfully")
    except Exception as e:
        if 'conn' in locals():
            close_db_connection(cursor, conn)
        return jsonify(success=False, error=str(e)), 500


