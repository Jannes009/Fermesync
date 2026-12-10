from flask import jsonify, request, render_template, redirect
from flask_login import login_required
from Core.auth import create_db_connection, close_db_connection
from pyodbc import IntegrityError
from Market.routes.db_functions import get_products
import pyodbc as odbc

from Market.routes import market_bp

def fetch_data(cursor):
    # Execute multiple queries in one go
    cursor.execute("""
        SELECT IdCrop, CropCode, CropDescription FROM agr.Crop;
        SELECT IdVariety, VarietyCode, VarietyDescription FROM agr.Variety;
        SELECT ProductSizeIndex, ProductSizeCode, ProductSizeDescription FROM [mkt].ProductSize;
        SELECT ProductWeightIndex, ProductWeightCode, ProductWeightDescription FROM [mkt].ProductWeight;
        SELECT ProductBrandIndex, ProductBrandCode, ProductBrandDescription FROM [mkt].ProductBrand;
        Select ProductClassIndex, ProductClassCode, ProductClassDescription from [mkt].ProductClass;
        Select OutputidTaxRate, OutputTaxRate from [mkt].[_uvMarketTaxRates]
    """)

    # Initialize an empty dictionary to store the results
    data = {
        "crops": [],
        "varieties": [],
        "sizes": [],
        "weights": [],
        "brands": [],
        "class": [],
        "tax_rates": [],
    }

    # Fetch the first result set for ZZProduct
    data["crops"] = cursor.fetchall()
    cursor.nextset()  # Move to the next result set

    # Fetch the second result set for ZZProductType
    data["varieties"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the third result set for ProductSize
    data["sizes"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the fourth result set for ProductWeight
    data["weights"] = cursor.fetchall()
    cursor.nextset()

    # Fetch the fifth result set for ProductBrand
    data["brands"] = cursor.fetchall()
    cursor.nextset()

    # fetch the sixth result set for ProductClass
    data["class"] = cursor.fetchall()
    cursor.nextset()

    # fetch the sixth result set for ProductClass
    data["tax_rates"] = cursor.fetchall()


    # Process data into [mkt].structured JSON format
    result = {
        "crops": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["crops"]],
        "varieties": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["varieties"]],
        "sizes": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["sizes"]],
        "weights": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["weights"]],
        "brands": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["brands"]],
        "class": [{"id": row[0], "code": row[1], "description": row[2]} for row in data["class"]],
        "tax_rates": [{"id": row[0], "code": row[1]} for row in data["tax_rates"]],
    }
    return result

@market_bp.route('/maintanance/create-product', methods=['GET'])
@login_required
def render_create_product():
    return render_template('Maintanance/create_product.html')  # Ensure the path to your HTML is correct

@market_bp.route('/maintanance/fetch-product-data', methods=['GET'])
@login_required
def fetch_product_data():
    conn = create_db_connection()
    cursor = conn.cursor()
    result = fetch_data(cursor)
    print(result)
    return jsonify(result)

@market_bp.route('/maintanance/create-product', methods=['POST'])
@login_required
def create_product():
    # Connect to SQL Server
    conn = create_db_connection()
    cursor = conn.cursor()

    # Collect data from [mkt].the form
    stock_item_code = request.form.get('generatedProductCode')
    crop_code = request.form.get('cropCode')
    variety_code = request.form.get('varietyCode')
    class_code = request.form.get('classCode')
    size_code = request.form.get('sizeCode')
    weight_code = request.form.get('weightCode')
    brand_code = request.form.get('brandCode')
    output_tax_rate = request.form.get('taxRate')

    print(output_tax_rate, stock_item_code, crop_code, variety_code)
    query = "SELECT InputidTaxRate FROM [mkt].[_uvTaxRates] WHERE OutputidTaxRate = ?"
    cursor.execute(query, (output_tax_rate,))
    input_tax_rate = cursor.fetchone()

    if not all([crop_code, variety_code, class_code, size_code, weight_code, brand_code]):
        print("Not all fields entered")
        return jsonify({"error": "All fields are required"}), 400

    # SQL Insert Query
    query = """
    INSERT INTO [mkt].[ProductStockItem] (ProductStockItemCode, CropId, ProductClassIndex, ProductWeightIndex,
    ProductSizeIndex, VarietyId, ProductBrandIndex,
    [ProductOutputidTaxRate], [ProductInputidTaxRate])
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    values = (stock_item_code, crop_code, class_code, weight_code, size_code, variety_code, brand_code,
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
@login_required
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
            query = "INSERT INTO [agr].Crop (CropCode, CropDescription) VALUES (?, ?)"
            id_query = "SELECT IdCrop FROM [agr].Crop WHERE CropCode = ?"
        elif field_type in ('type', 'variety'):
            query = "INSERT INTO [agr].Variety (VarietyCode, VarietyDescription) VALUES (?, ?)"
            id_query = "SELECT IdVariety FROM [agr].Variety WHERE VarietyCode = ?"
        elif field_type == 'class':
            query = "INSERT INTO [mkt].ProductClass(ProductClassCode, ProductClassDescription) VALUES (?, ?)"
            id_query = "Select ProductClassIndex from [mkt].ProductClass Where ProductClassCode = ?"
        elif field_type == 'size':
            query = "INSERT INTO [mkt].ProductSize(ProductSizeCode, ProductSizeDescription) VALUES (?, ?)"
            id_query = "Select ProductSizeIndex from [mkt].ProductSize Where ProductSizeCode = ?"
        elif field_type == 'weight':
            query = "INSERT INTO [mkt].ProductWeight(ProductWeightCode, ProductWeightDescription) VALUES (?, ?)"
            id_query = "Select ProductWeightIndex from [mkt].ProductWeight Where ProductWeightCode = ?"
        elif field_type == 'brand':
            query = "INSERT INTO [mkt].ProductBrand(ProductBrandCode, ProductBrandDescription) VALUES (?, ?)"
            id_query = "Select ProductBrandIndex from [mkt].ProductBrand Where ProductBrandCode = ?"
        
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
    return redirect('/maintenance/market')



