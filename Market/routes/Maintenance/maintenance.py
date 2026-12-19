from flask import jsonify, request, render_template, redirect, current_app
from flask_login import login_required
from Core.auth import create_db_connection, close_db_connection
from pyodbc import IntegrityError
from Market.routes.db_functions import get_products
import pyodbc as odbc
import re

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

@market_bp.route('/maintenance/create-product', methods=['GET'])
@login_required
def render_create_product():
    return render_template('Maintenance/create_product.html')  # Ensure the path to your HTML is correct

@market_bp.route('/maintenance/fetch-product-data', methods=['GET'])
@login_required
def fetch_product_data():
    conn = create_db_connection()
    cursor = conn.cursor()
    result = fetch_data(cursor)
    print(result)
    return jsonify(result)

@market_bp.route('/maintenance/create-product', methods=['POST'])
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


@market_bp.route('/maintenance/add-item', methods=['POST'])
@login_required
def add_item():
    try:
        data = request.get_json()

        field_type = data['fieldType']
        new_code = data['newCode']
        new_description = data['newDescription']

        if field_type == 'product':
            return create_crop_record(new_code, new_description)
        
        conn = create_db_connection()
        cursor = conn.cursor()
        
        # Prepare your SQL based on the field_type
        if field_type in ('type', 'variety'):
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


def create_crop_record(new_code, new_description):
    if not isinstance(new_description, str) or not new_description.strip():
        return jsonify({'success': False, 'error': 'Crop description is required.'}), 400
    description = new_description.strip()
    supplied_code = isinstance(new_code, str) and bool(new_code.strip())
    if new_code not in (None, '') and not isinstance(new_code, str):
        return jsonify({'success': False, 'error': 'Crop code must be text.'}), 400
    code = new_code.strip() if supplied_code else None

    conn = create_db_connection()
    if not conn:
        return jsonify({'success': False, 'error': 'Database connection failed.'}), 500
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COLUMN_NAME, CHARACTER_MAXIMUM_LENGTH
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'agr' AND TABLE_NAME = 'Crop'
              AND COLUMN_NAME IN ('CropCode', 'CropDescription')
        """)
        column_lengths = {row[0]: row[1] for row in cursor.fetchall()}
        if set(column_lengths) != {'CropCode', 'CropDescription'}:
            raise RuntimeError('Could not inspect the Crop table schema.')
        description_limit = column_lengths['CropDescription']
        code_limit = column_lengths['CropCode']
        if description_limit not in (None, -1) and len(description) > description_limit:
            return jsonify({'success': False, 'error': 'Crop description is too long.'}), 400
        if code and code_limit not in (None, -1) and len(code) > code_limit:
            return jsonify({'success': False, 'error': 'Crop code is too long.'}), 400

        cursor.execute("""
            DECLARE @lock_result int;
            EXEC @lock_result = sys.sp_getapplock
                @Resource = 'Crop-master-data-create',
                @LockMode = 'Exclusive',
                @LockOwner = 'Transaction',
                @LockTimeout = 10000;
            SELECT @lock_result;
        """)
        if cursor.fetchone()[0] < 0:
            conn.rollback()
            return jsonify({'success': False, 'error': 'Crop creation is busy. Please try again.'}), 409

        cursor.execute("""
            SELECT IdCrop, CropCode, CropDescription
            FROM agr.Crop
            WHERE LOWER(LTRIM(RTRIM(CropDescription))) = LOWER(?)
        """, (description,))
        existing = cursor.fetchone()
        if existing:
            conn.rollback()
            if supplied_code:
                return jsonify({'success': False, 'error': 'A crop with this description already exists.'}), 409
            return jsonify({
                'success': True,
                'created': False,
                'crop': {'id': existing[0], 'code': existing[1], 'description': existing[2]},
            }), 200

        if not code:
            slug = re.sub(r'[^A-Z0-9]+', '_', description.upper()).strip('_') or 'CROP'
            if code_limit not in (None, -1):
                if code_limit < 2:
                    raise RuntimeError('CropCode column is too short for generated codes.')
                slug = slug[:code_limit]
            code = slug
            suffix = 2
            while True:
                cursor.execute("""
                    SELECT 1
                    FROM agr.Crop
                    WHERE UPPER(LTRIM(RTRIM(CropCode))) = UPPER(?)
                """, (code,))
                if not cursor.fetchone():
                    break
                suffix_text = str(suffix)
                code = (
                    slug[:max(1, code_limit - len(suffix_text))] + suffix_text
                    if code_limit not in (None, -1)
                    else slug + '_' + suffix_text
                )
                suffix += 1
        else:
            cursor.execute("""
                SELECT 1
                FROM agr.Crop
                WHERE UPPER(LTRIM(RTRIM(CropCode))) = UPPER(?)
            """, (code,))
            if cursor.fetchone():
                conn.rollback()
                return jsonify({'success': False, 'error': 'Crop code already exists.'}), 409

        cursor.execute("""
            INSERT INTO agr.Crop (CropCode, CropDescription)
            OUTPUT INSERTED.IdCrop
            VALUES (?, ?)
        """, (code, description))
        crop_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({
            'success': True,
            'created': True,
            'crop': {'id': crop_id, 'code': code, 'description': description},
            'data': ['productCode', 'productDescription', [crop_id, code, description]],
        }), 201
    except odbc.IntegrityError:
        conn.rollback()
        current_app.logger.exception('Crop creation violated a database constraint.')
        return jsonify({'success': False, 'error': 'A crop with this code or description already exists.'}), 409
    except Exception:
        conn.rollback()
        current_app.logger.exception('Failed to create a crop master-data record.')
        return jsonify({'success': False, 'error': 'Failed to create crop.'}), 500
    finally:
        close_db_connection(conn, cursor)

@market_bp.route('/maintenance/update_tax_rate', methods=['POST'])
@login_required
def update_tax_rate():
    data = request.get_json()
    tax_rate = data.get('taxRate')
    return jsonify(success=True, message="Tax rate updated successfully")

@market_bp.route('/maintenance/', methods=['GET'])
@login_required
def maintenance_page():
    return redirect('/maintenance/market')



