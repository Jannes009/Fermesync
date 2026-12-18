import math
from flask import request, jsonify, render_template, abort, current_app
from . import inventory_bp
from Core.auth import create_db_connection, close_db_connection
from flask_login import login_required, current_user
from Instance.local_settings import DEFAULT_TRANSFER_PROJECT_ID
from System import DateTime

from Core.sdk_connection import EvolutionConnection, EvolutionAgentNotFoundError, EvolutionConnectionError
import Pastel.Evolution as Evo

@inventory_bp.route('/SDK/IBT_issue', methods=['GET'])
@login_required
def IBT_issue():
    _require_requisition_access()
    return render_template('EvolutionSDK/IBT_create.html')

@inventory_bp.route("/fetch_whses_with_same_type", methods=["GET"])
@login_required
def fetch_whses_with_same_type():
    _require_requisition_access()
    whse_id = request.args.get("whse_id")
    _require_user_warehouse(whse_id)
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT WhseLink, WhseCode, WhseDescription
        FROM cmn.[_uvWarehouses] WHSE
        JOIN [agr].[WarehouseAttributes] 
            ATTR on ATTR.WhAttrWhseId = WHSE.WhseLink
            AND ATTR.WhAttrWhseType = (Select TOP 1 WhAttrWhseType from [agr].[WarehouseAttributes] where WhAttrWhseId = ?)
        """, (whse_id,))

        warehouses = [
            {"id": row.WhseLink, "code": row.WhseCode, "name": row.WhseDescription}
            for row in cursor.fetchall()
        ]
        conn.close()

        return jsonify({"success": True, "warehouses": warehouses})
    except Exception as e:
        print("Error fetching warehouses with same type:", str(e))
        return jsonify({"success": False, "message": str(e)}), 500

@inventory_bp.route("/fetch_products_in_both_whses", methods=["POST"])
@login_required
def fetch_products_in_both_whses():
    _require_requisition_access()
    whse_from_id = request.json.get("whse_from_id")
    whse_to_id = request.json.get("whse_to_id")
    _require_user_warehouse(whse_from_id)
    try:
        print(whse_from_id, whse_to_id)
        conn = create_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT FROMQTY.StockLink FromStockLink,
            FROMQTY.StockDescription,
            FROMQTY.QtyOnHand / CONV.ConversionFactor PurchaseQtyOnHand,
            FROMQTY.PurchaseUnitId,
            FROMQTY.PurchaseUnitCode,
            CONV.iUOMStockingUnitID,
            CONV.StockingUnitCode,
            CONV.ConversionFactor
        FROM [stk]._uvInventoryQty FROMQTY
        JOIN [cmn].[_uvStockUnitConversion] CONV on CONV.StockLink = FROMQTY.StockLink
        WHERE EXISTS(
            SELECT StockLink ToStockLink
            FROM [stk]._uvInventoryQty TOQTY
            WHERE TOQTY.WhseLink = ? AND TOQTY.StockLink = FROMQTY.StockLink
        )
        AND FROMQTY.WhseLink = ? AND FROMQTY.ItemActive = 1
        Order by FROMQTY.StockDescription
        """, (whse_to_id, whse_from_id,))

        rows = cursor.fetchall()
        conn.close()

        products_list = [
            {
                "product_id": row.FromStockLink,
                "product_desc": row.StockDescription,
                "qty_in_whse": row.PurchaseQtyOnHand,
                "purchasing_unit_id": row.PurchaseUnitId,
                "purchasing_unit_code": row.PurchaseUnitCode,
                "stocking_unit_id": row.iUOMStockingUnitID,
                "stocking_unit_code": row.StockingUnitCode,
                "conversion_factor": row.ConversionFactor
            }
            for row in rows
        ]
        return jsonify({"success": True, "products": products_list})
    except Exception as e:
        print("Error fetching products in both warehouses:", str(e))
        return jsonify({"success": False, "message": str(e)}), 500

IBT_STATUSES = {"REQUESTED", "APPROVED", "ISSUED", "RECEIVED", "REJECTED", "CANCELLING", "CANCELLED"}


def _has_permission(permission):
    return permission in (current_user.permissions or [])


def _require_permission(permission):
    if not _has_permission(permission):
        abort(403)


def _require_ibt_visibility():
    if not any(_has_permission(permission) for permission in ('IBT_VIEW', 'IBT_REQUEST', 'IBT_APPROVE', 'IBT_REJECT', 'IBT_ISSUE', 'IBT_RECEIVE')):
        abort(403)


def _require_requisition_access():
    if not any(_has_permission(permission) for permission in ('IBT_REQUEST', 'IBT_APPROVE', 'IBT_ISSUE')):
        abort(403)


def _user_warehouse_ids():
    return [warehouse_id for warehouse_id in (current_user.warehouses or []) if warehouse_id is not None]


def _require_user_warehouse(warehouse_id):
    if str(warehouse_id) not in {str(value) for value in _user_warehouse_ids()}:
        abort(403)


def _user_has_warehouse(warehouse_id):
    return str(warehouse_id) in {str(value) for value in _user_warehouse_ids()}


def _get_ibt_route(cursor, ibt_no):
    cursor.execute("""
        SELECT TOP 1 FromWhseLink, ToWhseLink
        FROM stk._uvIBTSummary
        WHERE cIBTNumber = ?
    """, (ibt_no,))
    return cursor.fetchone()


def _ensure_local_ibt(cursor, ibt_no):
    cursor.execute("SELECT IdIBT FROM stk.IBT WHERE IBTNo = ?", (ibt_no,))
    existing = cursor.fetchone()
    evolution_status = {0: 'REQUESTED', 1: 'ISSUED',2: 'RECEIVED'}
    if existing:
        return existing.IdIBT
    cursor.execute("SELECT TOP 1 StatusID FROM stk._uvIBTSummary WHERE cIBTNumber = ?", (ibt_no,))
    evolution_row = cursor.fetchone()
    status = evolution_status.get(int(evolution_row.StatusID or 0))
    cursor.execute("""
        INSERT INTO stk.IBT (IBTNo, IBTWorkflowStatus)
        OUTPUT INSERTED.IdIBT
        VALUES (?, ?)
    """, (ibt_no, status))
    print(ibt_no, status)
    return cursor.fetchone()[0]


def _receive_all_ibt_lines(ibt_no):
    ibt = Evo.WarehouseIBT(str(ibt_no))
    ibt.ReceivedDate = DateTime.Now
    for line in ibt.Detail:
        line.QuantityReceived = line.QuantityIssued
        line.QuantityVariance = 0
    ibt.ReceiveStock()


def _create_balancing_ibt(ibt_no, from_warehouse_id, to_warehouse_id, lines):
    balancing_ibt = Evo.WarehouseIBT()
    balancing_ibt.WarehouseFrom = Evo.Warehouse(int(to_warehouse_id))
    balancing_ibt.WarehouseTo = Evo.Warehouse(int(from_warehouse_id))
    balancing_ibt.Description = f"Cancellation reversal of {ibt_no}"
    balancing_ibt.Project = Evo.Project(DEFAULT_TRANSFER_PROJECT_ID)

    for item in lines:
        line = Evo.WarehouseIBTLine()
        line.InventoryItem = Evo.InventoryItem(item["product_id"])
        line.QuantityIssued = item["quantity"]
        line.Description = f"Cancellation of {ibt_no}"
        line.Reference = str(ibt_no)
        balancing_ibt.Detail.Add(line)

    balancing_ibt.Save()
    balancing_number = str(balancing_ibt.Number)
    return balancing_number, balancing_ibt


@inventory_bp.route('/SDK/IBT', methods=['GET'])
@login_required
def ibt_summary():
    _require_ibt_visibility()
    return render_template('EvolutionSDK/IBT_summary.html', permissions=current_user.permissions)


@inventory_bp.route('/SDK/IBT_detail', methods=['GET'])
@login_required
def ibt_detail_page():
    _require_ibt_visibility()
    return render_template('EvolutionSDK/IBT_detail.html', permissions=current_user.permissions)

@inventory_bp.route('/ibt/list', methods=['GET'])
@login_required
def list_ibts():
    _require_ibt_visibility()
    warehouses = _user_warehouse_ids()
    if not warehouses:
        return jsonify({"success": True, "ibts": []})
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        conn.commit()
        placeholders = ','.join(['?'] * len(warehouses))
        cursor.execute(f"""
            SELECT H.IdIBT, S.cIBTNumber IBTNo,
                   COALESCE(H.IBTWorkflowStatus,
                       CASE WHEN MAX(S.StatusID) = 1 THEN 'ISSUED' ELSE 'APPROVED' END) IBTWorkflowStatus,
                     MIN(S.FromWhseName) FromWhseName,
                     MIN(S.ToWhseName) ToWhseName,
                     MIN(S.FromWhseLink) FromWhseLink,
                     MIN(S.ToWhseLink) ToWhseLink,
                     COUNT(DISTINCT S.IDWhseIBTLines) LineCount,
                     H.IBTRequestTimeStamp,
                     H.IBTApprovalTimeStamp
              FROM stk._uvIBTSummary S
                  LEFT JOIN stk.IBT H on H.IBTNo = S.cIBTNumber
                  Where S.FromWhseLink in ({placeholders}) or S.ToWhseLink in ({placeholders})
              GROUP BY H.IdIBT, S.cIBTNumber, H.IBTWorkflowStatus,
                       H.IBTRequestTimeStamp, H.IBTApprovalTimeStamp
            ORDER BY H.IBTRequestTimeStamp DESC, S.cIBTNumber DESC
        """, warehouses + warehouses)
        rows = [{"id": row.IdIBT, "number": row.IBTNo, "status": row.IBTWorkflowStatus,
            "warehouse_from": row.FromWhseName, "warehouse_to": row.ToWhseName,
            "warehouse_from_id": row.FromWhseLink, "warehouse_to_id": row.ToWhseLink,
                "line_count": row.LineCount,
                "request_timestamp": row.IBTRequestTimeStamp,
                "approval_timestamp": row.IBTApprovalTimeStamp}
                for row in cursor.fetchall()]
        for row in rows:
            row["id"] = _ensure_local_ibt(cursor, row["number"])
        conn.commit()
        return jsonify({"success": True, "ibts": rows})
    finally:
        close_db_connection(conn, cursor)


@inventory_bp.route('/ibt/detail/<path:ibt_no>', methods=['GET'])
@login_required
def get_ibt_detail(ibt_no):
    _require_ibt_visibility()
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        route = _get_ibt_route(cursor, ibt_no)
        if not route or not (_user_has_warehouse(route.FromWhseLink) or _user_has_warehouse(route.ToWhseLink)):
            return jsonify({"success": False, "message": "IBT not found."}), 404
        cursor.execute("""
            SELECT H.IdIBT, S.cIBTNumber IBTNo,
                COALESCE(H.IBTWorkflowStatus,
                    CASE WHEN S.StatusID = 1 THEN 'ISSUED' ELSE 'APPROVED' END) IBTWorkflowStatus,
                FromWhseLink, FromWhseName,ToWhseLink, ToWhseName,
                H.IBTRequestTimeStamp, H.IBTRequestUserId, RequestUser.username IBTRequestUser,
                H.IBTApprovalTimeStamp, H.IBTApprovalUserId, ApprovalUser.username IBTApprovalUser,
                H.IBTDispatchTimeStamp, H.IBTDispatchUserId, DispatchUser.username IBTDispatchUser,
                H.IBTRejectionTimeStamp, H.IBTRejectionUserId, RejectionUser.username IBTRejectionUser,
                H.IBTRejectionReason, H.IBTReceiveTimeStamp, H.IBTReceiveUserId,
                ReceiveUser.username IBTReceiveUser,
                H.IBTCancellationUserId, CancellationUser.username IBTCancellationUser,
                H.IBTCancellationStartedAt, H.IBTCancellationCompletedAt,
                H.IBTReversalIBTNo, H.IBTCancellationError,
                S.StockLink, StockDesc,
                fQtyIssued, fQtyReceived, fQtyVariance,
                CONV.iUOMStockingUnitID, CONV.StockingUnitCode,
                CONV.PurchasingUnitCode, CONV.ConversionFactor
            FROM stk.IBT H
            LEFT JOIN stk._uvIBTSummary S on S.cIBTNumber = H.IBTNo
            JOIN [cmn].[_uvStockUnitConversion] CONV on CONV.StockLink = S.StockLink
            LEFT JOIN users.Users RequestUser on RequestUser.id = H.IBTRequestUserId
            LEFT JOIN users.Users ApprovalUser on ApprovalUser.id = H.IBTApprovalUserId
            LEFT JOIN users.Users DispatchUser on DispatchUser.id = H.IBTDispatchUserId
            LEFT JOIN users.Users RejectionUser on RejectionUser.id = H.IBTRejectionUserId
            LEFT JOIN users.Users ReceiveUser on ReceiveUser.id = H.IBTReceiveUserId
            LEFT JOIN users.Users CancellationUser on CancellationUser.id = H.IBTCancellationUserId
            Where H.IBTNo = ?
            """, ibt_no)
        rows = cursor.fetchall()
        if not rows:
            return jsonify({"success": False, "message": "IBT not found."}), 404
        ibt = {
            "id": rows[0].IdIBT,
            "number": rows[0].IBTNo,
            "status": rows[0].IBTWorkflowStatus,
            "warehouse_from": {"id": rows[0].FromWhseLink, "name": rows[0].FromWhseName},
            "warehouse_to": {"id": rows[0].ToWhseLink, "name": rows[0].ToWhseName},
            "request_timestamp": rows[0].IBTRequestTimeStamp,
            "request_user": rows[0].IBTRequestUser,
            "approval_timestamp": rows[0].IBTApprovalTimeStamp,
            "approval_user": rows[0].IBTApprovalUser,
            "dispatch_timestamp": rows[0].IBTDispatchTimeStamp,
            "dispatch_user": rows[0].IBTDispatchUser,
            "rejection_timestamp": rows[0].IBTRejectionTimeStamp,
            "rejection_user": rows[0].IBTRejectionUser,
            "rejection_reason": rows[0].IBTRejectionReason,
            "receive_timestamp": rows[0].IBTReceiveTimeStamp,
            "receive_user": rows[0].IBTReceiveUser,
            "cancellation_user": rows[0].IBTCancellationUser,
            "cancellation_started_at": rows[0].IBTCancellationStartedAt,
            "cancellation_completed_at": rows[0].IBTCancellationCompletedAt,
            "reversal_ibt_number": rows[0].IBTReversalIBTNo,
            "cancellation_error": rows[0].IBTCancellationError
        }
        local_id = _ensure_local_ibt(cursor, rows[0].IBTNo)
        conn.commit()
        ibt["id"] = local_id
        lines = [{
            "product_id": row.StockLink,
            "product_desc": row.StockDesc,
            "qty": row.fQtyIssued,
            "qty_received": row.fQtyReceived,
            "qty_variance": row.fQtyVariance,
            "stocking_unit_id": row.iUOMStockingUnitID,
            "stocking_unit_code": row.StockingUnitCode,
            "purchasing_unit_code": row.PurchasingUnitCode,
            "conversion_factor": row.ConversionFactor
        } for row in rows]
        return jsonify({"success": True, "ibt": ibt,
                        "lines": lines})
    finally:
        close_db_connection(conn, cursor)


@inventory_bp.route('/ibt/approved', methods=['GET'])
@login_required
def approved_ibts():
    _require_permission('IBT_ISSUE')
    warehouses = _user_warehouse_ids()
    if not warehouses:
        return jsonify({"success": True, "ibts": []})
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        placeholders = ','.join(['?'] * len(warehouses))
        cursor.execute(f"""
            SELECT H.IdIBT, H.IBTNo, H.IBTWorkflowStatus,
                   H.IBTRequestUserId, H.IBTRequestTimeStamp,
                   H.IBTApprovalUserId, H.IBTApprovalTimeStamp,
                   H.IBTRejectionUserId, H.IBTRejectionTimeStamp,
                   H.IBTRejectionReason, H.IBTDispatchUserId,
                   H.IBTDispatchTimeStamp, H.IBTReceiveUserId,
                   H.IBTReceiveTimeStamp,
                     MIN(S.FromWhseName) FromWhseName,
                     MIN(S.ToWhseName) ToWhseName,
                     COUNT(DISTINCT S.IDWhseIBTLines) + COUNT(DISTINCT S.IDWhseIBTLines) LineCount
                     ,MIN(S.FromWhseLink) FromWhseLink
                     ,MIN(S.ToWhseLink) ToWhseLink
            FROM stk.IBT H
                 LEFT JOIN stk._uvIBTSummary S on S.cIBTNumber = H.IBTNo
              WHERE S.FromWhseLink IN ({placeholders})
            GROUP BY H.IdIBT, H.IBTNo, H.IBTWorkflowStatus,
                     H.IBTRequestUserId, H.IBTRequestTimeStamp,
                     H.IBTApprovalUserId, H.IBTApprovalTimeStamp,
                     H.IBTRejectionUserId, H.IBTRejectionTimeStamp,
                     H.IBTRejectionReason, H.IBTDispatchUserId,
                     H.IBTDispatchTimeStamp, H.IBTReceiveUserId,
                     H.IBTReceiveTimeStamp
            ORDER BY H.IBTRequestTimeStamp DESC
        """, warehouses)
        return jsonify({"success": True, "ibts": [
            {"id": row.IdIBT, "number": row.IBTNo, "warehouse_from": row.FromWhseName,
             "warehouse_to": row.ToWhseName, "warehouse_from_id": row.FromWhseLink,
             "warehouse_to_id": row.ToWhseLink, "line_count": row.LineCount}
            for row in cursor.fetchall()
        ]})
    finally:
        close_db_connection(conn, cursor)


@inventory_bp.route('/ibt/create', methods=['POST'])
@login_required
def create_ibt_request():
    payload = request.get_json() or {}
    action = payload.get('action', 'request')
    required_permissions = {
        'request': ('IBT_REQUEST',),
        'approve': ('IBT_APPROVE',),
        'approve_issue': ('IBT_APPROVE', 'IBT_ISSUE')
    }
    if action not in required_permissions:
        return jsonify({"success": False, "message": "Unsupported IBT creation action."}), 400
    for permission in required_permissions[action]:
        _require_permission(permission)

    from_id = payload.get('from_warehouse_id')
    to_id = payload.get('to_warehouse_id')
    lines = payload.get('lines', [])
    if not from_id or not to_id:
        return jsonify({"success": False, "message": "Both source and destination warehouses must be specified."}), 400
    if not lines:
        return jsonify({"success": False, "message": "At least one product line must be specified."}), 400
    _require_user_warehouse(from_id)
    try:
        print(from_id, to_id, lines)
        with EvolutionConnection():
            ibt = Evo.WarehouseIBT()
            # ibt.Date = DateTime.Now
            ibt.WarehouseFrom = Evo.Warehouse(int(from_id))
            ibt.WarehouseTo = Evo.Warehouse(int(to_id))
            ibt.Description = current_user.username + " IBT request"
            ibt.Project = Evo.Project(DEFAULT_TRANSFER_PROJECT_ID)
            for item in lines:
                line = Evo.WarehouseIBTLine()
                line.InventoryItem = Evo.InventoryItem(int(item["product_id"]))
                line.QuantityIssued = item.get("qty", item.get("qty_stocking"))
                line.Description = "IBT request"
                line.Reference = current_user.username
                ibt.Detail.Add(line)
            ibt.Save()
            if action == 'approve_issue':
                ibt.IssueStock()

        conn = create_db_connection()
        cursor = conn.cursor()

        status = {'request': 'REQUESTED', 'approve': 'APPROVED', 'approve_issue': 'ISSUED'}[action]
        columns = ['IBTNo', 'IBTWorkflowStatus', 'IBTRequestUserId', 'IBTRequestTimeStamp']
        values = [ibt.Number, status, current_user.id, 'GETDATE()']
        if action in ('approve', 'approve_issue'):
            columns.extend(['IBTApprovalUserId', 'IBTApprovalTimeStamp'])
            values.extend([current_user.id, 'GETDATE()'])
        if action == 'approve_issue':
            columns.extend(['IBTDispatchUserId', 'IBTDispatchTimeStamp'])
            values.extend([current_user.id, 'GETDATE()'])
        value_sql = ', '.join('?' if value != 'GETDATE()' else 'GETDATE()' for value in values)
        parameters = [value for value in values if value != 'GETDATE()']
        cursor.execute(f"""
            INSERT INTO stk.IBT ({', '.join(columns)})
            OUTPUT INSERTED.IdIBT
            VALUES ({value_sql})
        """, parameters)
        ibt_id = cursor.fetchone()[0]
        conn.commit()
        close_db_connection(conn, cursor)
        return jsonify({"success": True, "ibt_id": ibt_id, "ibt_number": ibt.Number, "status": status})
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    except Exception as error:
        return jsonify({"success": False, "message": str(error)}), 400


@inventory_bp.route('/ibt/<path:ibt_no>/update', methods=['POST'])
@login_required
def update_ibt_request(ibt_no):
    payload = request.get_json() or {}
    from_id = payload.get('from_warehouse_id')
    to_id = payload.get('to_warehouse_id')
    lines = payload.get('lines', [])
    if not from_id or not to_id:
        return jsonify({"success": False, "message": "Both source and destination warehouses are required."}), 400
    if str(from_id) == str(to_id):
        return jsonify({"success": False, "message": "Source and destination warehouses must be different."}), 400
    _require_user_warehouse(from_id)
    try:
        conn = create_db_connection()
        cursor = conn.cursor()
        print(ibt_no)
        cursor.execute("Select IBTNo, IBTWorkflowStatus from stk.IBT where IBTNo=?", (ibt_no,))
        row = cursor.fetchone()
        if not row:
            cursor.execute("SELECT TOP 1 StatusID FROM stk._uvIBTSummary WHERE cIBTNumber = ?", (ibt_no,))
            evolution_row = cursor.fetchone()
            if not evolution_row:
                return jsonify({"success": False, "message": "IBT not found."}), 404
            _ensure_local_ibt(cursor, ibt_no)
            cursor.execute("Select IBTNo, IBTWorkflowStatus from stk.IBT where IBTNo=?", (ibt_no,))
            row = cursor.fetchone()
        if row.IBTWorkflowStatus in ("REQUESTED", "REJECTED"):
            _require_permission('IBT_REQUEST')
            next_status = 'REQUESTED'
            cursor.execute("UPDATE [stk].[IBT] SET IBTWorkflowStatus=?, IBTRejectionReason=NULL, IBTRequestUserId=?, IBTRequestTimeStamp=GETDATE() WHERE IBTNo=?", (next_status, current_user.id, ibt_no))
        elif row.IBTWorkflowStatus == "APPROVED":
            _require_permission('IBT_APPROVE')
            next_status = 'APPROVED'
        else:
            return jsonify({"success": False, "message": "Only requested, rejected, or approved IBTs can be edited."}), 409
        if any(item.get("qty") is None and item.get("qty_stocking") is None for item in lines):
            return jsonify({"success": False, "message": "Each IBT line must include a quantity."}), 400
        print(from_id, to_id, lines)
        with EvolutionConnection():
            ibt = Evo.WarehouseIBT(ibt_no)
            ibt.WarehouseFrom = Evo.Warehouse(int(from_id))
            ibt.WarehouseTo = Evo.Warehouse(int(to_id))
            ibt.Description = current_user.username + " IBT request"
            ibt.Project = Evo.Project(DEFAULT_TRANSFER_PROJECT_ID)
            for existing_line in list(ibt.Detail):
                ibt.Detail.Remove(existing_line)
            for item in lines:
                print(item)
                line = Evo.WarehouseIBTLine()
                line.InventoryItem = Evo.InventoryItem(int(item["product_id"]))
                line.QuantityIssued = item.get("qty", item.get("qty_stocking"))
                line.Description = "IBT request"
                line.Reference = current_user.username
                ibt.Detail.Add(line)
            ibt.Save()
            conn.commit()
        return jsonify({"success": True, "ibt_number": ibt.Number, "status": next_status})
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    finally:
        if 'conn' in locals():
            close_db_connection(conn, cursor)


@inventory_bp.route('/ibt/<path:ibt_no>/<action>', methods=['POST'])
@login_required
def transition_ibt(ibt_no, action):
    permission_by_action = {"approve": "IBT_APPROVE", "reject": "IBT_REJECT", "issue": "IBT_ISSUE", "receive": "IBT_RECEIVE"}
    if action not in permission_by_action:
        return jsonify({"success": False, "message": "Unsupported IBT action."}), 404
    _require_permission(permission_by_action[action])
    conn = create_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT IBTNo, IBTWorkflowStatus FROM [stk].[IBT] WHERE IBTNo=?", (ibt_no,))
        row = cursor.fetchone()
        if not row:
            cursor.execute("SELECT TOP 1 StatusID FROM stk._uvIBTSummary WHERE cIBTNumber = ?", (ibt_no,))
            evolution_row = cursor.fetchone()
            if not evolution_row:
                return jsonify({"success": False, "message": "IBT not found."}), 404
            _ensure_local_ibt(cursor, ibt_no)
            cursor.execute("SELECT IBTNo, IBTWorkflowStatus FROM [stk].[IBT] WHERE IBTNo=?", (ibt_no,))
            row = cursor.fetchone()
        route = _get_ibt_route(cursor, ibt_no)
        if not route:
            return jsonify({"success": False, "message": "IBT not found."}), 404
        required_warehouse = route.FromWhseLink if action == "issue" else route.ToWhseLink if action == "receive" else None
        if required_warehouse is not None and not _user_has_warehouse(required_warehouse):
            return jsonify({"success": False, "message": "You are not authorized for this IBT warehouse."}), 403
        expected = {"approve": "REQUESTED", "reject": "REQUESTED", "issue": "APPROVED", "receive": "ISSUED"}[action]
        target = {"approve": "APPROVED", "reject": "REJECTED", "issue": "ISSUED", "receive": "RECEIVED"}[action]
        if row.IBTWorkflowStatus != expected:
            return jsonify({"success": False, "message": f"IBT is {row.IBTWorkflowStatus}; expected {expected}."}), 409
        if action == "approve":
            cursor.execute("UPDATE [stk].[IBT] SET IBTWorkflowStatus=?, IBTApprovalUserId=?, IBTApprovalTimeStamp=GETDATE() WHERE IBTNo=?", (target, current_user.id, ibt_no))
        elif action == "reject":
            reason = (request.get_json() or {}).get("reason", "")
            cursor.execute("UPDATE [stk].[IBT] SET IBTWorkflowStatus=?, IBTRejectionUserId=?, IBTRejectionTimeStamp=GETDATE(), IBTRejectionReason=? WHERE IBTNo=?", (target, current_user.id, reason, ibt_no))
        elif action == "issue":
            with EvolutionConnection():
                ibt = Evo.WarehouseIBT(ibt_no)
                ibt.IssueStock()
            cursor.execute("UPDATE [stk].[IBT] SET IBTWorkflowStatus=?, IBTDispatchTimeStamp=GETDATE(), IBTDispatchUserId=? WHERE IBTNo=?", (target, current_user.id, ibt_no))
        else:
            with EvolutionConnection():
                ibt = Evo.WarehouseIBT(ibt_no)
                ibt.ReceiveStock()
            cursor.execute("UPDATE [stk].[IBT] SET IBTWorkflowStatus=?, IBTReceiveUserId=?, IBTReceiveTimeStamp=GETDATE() WHERE IBTNo=?", (target, current_user.id, ibt_no))
        conn.commit()
        return jsonify({"success": True, "status": target})
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    except Exception as error:
        conn.rollback()
        return jsonify({"success": False, "message": str(error)}), 400
    finally:
        close_db_connection(conn, cursor)


@inventory_bp.route('/ibt/<path:ibt_no>/cancel', methods=['POST'])
@login_required
def cancel_ibt(ibt_no):
    _require_permission('IBT_APPROVE')
    conn = cursor = None
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        route = _get_ibt_route(cursor, ibt_no)
        if not route or not (
            _user_has_warehouse(route.FromWhseLink)
            or _user_has_warehouse(route.ToWhseLink)
        ):
            return jsonify({"success": False, "message": "IBT not found."}), 404

        cursor.execute("""
            SELECT IBTWorkflowStatus, IBTReversalIBTNo
            FROM stk.IBT WITH (UPDLOCK, HOLDLOCK)
            WHERE IBTNo = ?
        """, (ibt_no,))
        ibt_row = cursor.fetchone()
        if not ibt_row:
            return jsonify({"success": False, "message": "IBT workflow record not found."}), 404
        status = str(ibt_row.IBTWorkflowStatus or "").upper()
        if status == "CANCELLED":
            return jsonify({
                "success": False,
                "message": f"IBT was already cancelled by balancing IBT {ibt_row.IBTReversalIBTNo or 'unknown'}.",
            }), 409
        if status == "CANCELLING":
            return jsonify({
                "success": False,
                "message": "IBT cancellation is already in progress or requires review. Contact support before retrying.",
            }), 409
        if status not in {"APPROVED", "ISSUED", "RECEIVED"}:
            return jsonify({
                "success": False,
                "message": f"Only APPROVED, ISSUED, or RECEIVED IBTs can be cancelled; this IBT is {status or 'unknown'}.",
            }), 409
        if ibt_row.IBTReversalIBTNo:
            return jsonify({
                "success": False,
                "message": "A balancing IBT is already recorded. Contact support before retrying.",
            }), 409

        cursor.execute("""
            SELECT DISTINCT IDWhseIBTLines, StockLink, fQtyIssued
            FROM stk._uvIBTSummary
            WHERE cIBTNumber = ?
            ORDER BY IDWhseIBTLines
        """, (ibt_no,))
        lines = []
        for row in cursor.fetchall():
            try:
                quantity = float(row.fQtyIssued)
                product_id = int(row.StockLink)
            except (TypeError, ValueError, OverflowError):
                return jsonify({"success": False, "message": "The IBT contains an invalid product or quantity."}), 409
            if not math.isfinite(quantity) or quantity <= 0:
                return jsonify({"success": False, "message": "The IBT contains a non-positive or invalid quantity."}), 409
            lines.append({"product_id": product_id, "quantity": quantity})
        if not lines:
            return jsonify({"success": False, "message": "The IBT has no lines to balance."}), 409

        cursor.execute("""
            UPDATE stk.IBT
            SET IBTWorkflowStatus = 'CANCELLING',
                IBTCancellationUserId = ?,
                IBTCancellationStartedAt = COALESCE(IBTCancellationStartedAt, GETDATE()),
                IBTCancellationError = NULL
            WHERE IBTNo = ? AND IBTWorkflowStatus = ?
        """, (current_user.id, ibt_no, status))
        if cursor.rowcount != 1:
            conn.rollback()
            return jsonify({"success": False, "message": "IBT status changed; reload and try again."}), 409
        conn.commit()

        with EvolutionConnection():
            if status == "APPROVED":
                Evo.WarehouseIBT(str(ibt_no)).IssueStock()
                _receive_all_ibt_lines(ibt_no)
            elif status == "ISSUED":
                _receive_all_ibt_lines(ibt_no)

            balancing_number, balancing_ibt = _create_balancing_ibt(
                ibt_no,
                route.FromWhseLink,
                route.ToWhseLink,
                lines,
            )
            cursor.execute("""
                UPDATE stk.IBT
                SET IBTReversalIBTNo = ?
                WHERE IBTNo = ? AND IBTWorkflowStatus = 'CANCELLING'
            """, (balancing_number, ibt_no))
            if cursor.rowcount != 1:
                raise RuntimeError("The balancing IBT was created but could not be linked to the original IBT.")
            conn.commit()
            balancing_ibt.IssueStock()
            _receive_all_ibt_lines(balancing_number)

        cursor.execute("SELECT IdIBT FROM stk.IBT WHERE IBTNo = ?", (balancing_number,))
        if cursor.fetchone():
            cursor.execute("""
                UPDATE stk.IBT
                SET IBTWorkflowStatus = 'RECEIVED',
                    IBTRequestUserId = ?, IBTRequestTimeStamp = GETDATE(),
                    IBTApprovalUserId = ?, IBTApprovalTimeStamp = GETDATE(),
                    IBTDispatchUserId = ?, IBTDispatchTimeStamp = GETDATE(),
                    IBTReceiveUserId = ?, IBTReceiveTimeStamp = GETDATE()
                WHERE IBTNo = ?
            """, (
                current_user.id, current_user.id, current_user.id,
                current_user.id, balancing_number,
            ))
        else:
            cursor.execute("""
                INSERT INTO stk.IBT (
                    IBTNo, IBTWorkflowStatus,
                    IBTRequestUserId, IBTRequestTimeStamp,
                    IBTApprovalUserId, IBTApprovalTimeStamp,
                    IBTDispatchUserId, IBTDispatchTimeStamp,
                    IBTReceiveUserId, IBTReceiveTimeStamp
                )
                VALUES (?, 'RECEIVED', ?, GETDATE(), ?, GETDATE(), ?, GETDATE(), ?, GETDATE())
            """, (
                balancing_number, current_user.id, current_user.id,
                current_user.id, current_user.id,
            ))

        cursor.execute("""
            UPDATE stk.IBT
            SET IBTWorkflowStatus = 'CANCELLED',
                IBTCancellationCompletedAt = GETDATE(),
                IBTReversalIBTNo = ?,
                IBTDispatchUserId = CASE WHEN ? = 'APPROVED' THEN COALESCE(IBTDispatchUserId, ?) ELSE IBTDispatchUserId END,
                IBTDispatchTimeStamp = CASE WHEN ? = 'APPROVED' THEN COALESCE(IBTDispatchTimeStamp, GETDATE()) ELSE IBTDispatchTimeStamp END,
                IBTReceiveUserId = CASE WHEN ? IN ('APPROVED', 'ISSUED') THEN COALESCE(IBTReceiveUserId, ?) ELSE IBTReceiveUserId END,
                IBTReceiveTimeStamp = CASE WHEN ? IN ('APPROVED', 'ISSUED') THEN COALESCE(IBTReceiveTimeStamp, GETDATE()) ELSE IBTReceiveTimeStamp END,
                IBTCancellationError = NULL
            WHERE IBTNo = ? AND IBTWorkflowStatus = 'CANCELLING'
        """, (
            balancing_number,
            status, current_user.id, status,
            status, current_user.id, status,
            ibt_no,
        ))
        if cursor.rowcount != 1:
            raise RuntimeError("The balancing IBT completed, but the original IBT could not be marked cancelled.")
        conn.commit()
        return jsonify({
            "success": True,
            "status": "CANCELLED",
            "balancing_ibt_number": balancing_number,
            "message": f"IBT cancelled. Balancing IBT {balancing_number} was issued and received.",
        })
    except Exception as error:
        if conn:
            conn.rollback()
            if cursor:
                try:
                    cursor.execute("""
                        UPDATE stk.IBT
                        SET IBTCancellationError = ?
                        WHERE IBTNo = ? AND IBTWorkflowStatus = 'CANCELLING'
                    """, (str(error)[:1000], ibt_no))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    current_app.logger.exception("Unable to record IBT cancellation error for %s", ibt_no)
        current_app.logger.exception("Unable to cancel IBT %s", ibt_no)
        return jsonify({
            "success": False,
            "message": "Cancellation did not complete. The IBT is marked CANCELLING and requires review before retrying.",
        }), 500
    finally:
        if conn is not None or cursor is not None:
            close_db_connection(conn, cursor)


@inventory_bp.route("/submit_ibt", methods=["POST"])
@login_required
def submit_ibt():
    _require_permission('IBT_REQUEST')
    return create_ibt_request()


# -------------------------
# IBT ISSUE END
# -------------------------

# IBT RECEIVE START
@inventory_bp.route("/SDK/IBT_receive", methods=["GET"])
def IBT_receive():
    _require_permission('IBT_RECEIVE')
    return render_template('EvolutionSDK/IBT_receive.html')

@inventory_bp.route("/fetch_issued_ibts", methods=["GET"])
def fetch_issued_ibts():
    _require_permission('IBT_RECEIVE')
    try:
        conn = create_db_connection()
        cursor = conn.cursor()

        warehouses = current_user.warehouses
        if len(warehouses) == 0:
            return jsonify({"ibts": []})
        placeholders = ",".join(["?"] * len(warehouses))
        cursor.execute(f"""
        Select Distinct IDWhseIBT, cIBTNumber, cIBTDescription, FromWhseName, ToWhseName
        from [stk].[_uvIBTSummary]
        Where StatusID = 1 AND ToWhseLink IN ({placeholders})
        """, warehouses)
        ibts = [
            {
                "ibt_number": row.cIBTNumber,
                "description": row.cIBTDescription,
                "warehouse_from": row.FromWhseName,
                "warehouse_to": row.ToWhseName
            }
            for row in cursor.fetchall()
        ]

        conn.close()

        return jsonify({"success": True, "ibts": ibts})
    except Exception as e:
        print("Error fetching issued IBTs:", str(e))
        return jsonify({"success": False, "message": str(e)}), 500

@inventory_bp.route("/display_ibt", methods=["GET"])
def display_ibt():
    _require_permission('IBT_RECEIVE')
    ibt_no = request.args.get("ibt_no") or request.args.get("ibt_id")
    try:

        conn = create_db_connection()
        cursor = conn.cursor()
        route = _get_ibt_route(cursor, ibt_no)
        if not route:
            return jsonify({"success": False, "message": "IBT not found."}), 404
        if not _user_has_warehouse(route.ToWhseLink):
            return jsonify({"success": False, "message": "You are not authorized to receive this IBT."}), 403

        cursor.execute("""
        Select 
        IDWhseIBT, cIBTNumber, cIBTDescription, FromWhseName, ToWhseName
        ,IDWhseIBTLines
        ,s.StockLink, StockDesc ,cDescription, cReference, fQtyIssued,
        CONV.StockingUnitCode, CONV.PurchasingUnitCode, CONV.ConversionFactor
        from [stk].[_uvIBTSummary] S
        JOIN [cmn].[_uvStockUnitConversion] CONV on CONV.StockLink = s.StockLink
        Where StatusID = 1 and S.cIBTNumber = ?
        """, (ibt_no,))

        rows = cursor.fetchall()
        conn.close()

        ibt_details = [
            {
                "ibt_number": row.cIBTNumber,
                "description": row.cIBTDescription,
                "warehouse_from": row.FromWhseName,
                "warehouse_to": row.ToWhseName,
                "ibt_line_id": row.IDWhseIBTLines,
                "product_id": row.StockLink,
                "product_desc": row.StockDesc,
                "line_description": row.cDescription,
                "line_reference": row.cReference,
                "qty_issued": row.fQtyIssued,
                "stocking_unit_code": row.StockingUnitCode,
                "purchasing_unit_code": row.PurchasingUnitCode,
                "conversion_factor": row.ConversionFactor
            }
            for row in rows
        ]
        return jsonify({"success": True, "ibt_details": ibt_details})
    except Exception as e:
        print("Error displaying IBT:", str(e))
        return jsonify({"success": False, "message": str(e)}), 500

@inventory_bp.route("/submit_ibt_receive", methods=["POST"])
def submit_ibt_receive():
    _require_permission('IBT_RECEIVE')
    try:
        data = request.get_json()
        ibt_no = data.get("ibt_no") or data.get("ibt_number") or data.get("ibt_id")
        conn = create_db_connection()
        cursor = conn.cursor()
        route = _get_ibt_route(cursor, ibt_no)
        close_db_connection(conn, cursor)
        if not route or not _user_has_warehouse(route.ToWhseLink):
            return jsonify({"success": False, "message": "You are not authorized to receive this IBT."}), 403

        with EvolutionConnection():
            ibt = Evo.WarehouseIBT(str(ibt_no))
            ibt.ReceivedDate = DateTime.Now

            for line_data in data.get("lines", []):
                matched = False
                line_id = line_data.get("ibt_line_id")
                for ibt_line in ibt.Detail:
                    if ibt_line.ID == int(line_id):
                        print(line_data.get("QuantityReceived"), line_data.get("QuantityVariance"))
                        ibt_line.QuantityReceived = line_data.get("QuantityReceived")
                        ibt_line.QuantityVariance = line_data.get("QuantityVariance")
                        ibt_line.Description = line_data.get("Description", "")
                        ibt_line.Reference = line_data.get("Reference", "")
                        matched = True
                        break
                print(f"Evolution line IDs: {[(ibt_line.ID) for ibt_line in ibt.Detail]}")
                if not matched:
                    missing_id = line_id if line_id is not None else line_data.get("InventoryItemID")
                    return jsonify({"success": False, "message": f"IBT line not found for line id {missing_id}"}), 400

            ibt.ReceiveStock()
        conn = create_db_connection()
        cursor = conn.cursor()
        _ensure_local_ibt(cursor, ibt_no)
        cursor.execute("""
            UPDATE [stk].[IBT]
            SET IBTWorkflowStatus = 'RECEIVED',
                IBTReceiveUserId = ?,
                IBTReceiveTimeStamp = GETDATE()
            WHERE IBTNo = ?
        """, (current_user.id, ibt_no))
        conn.commit()
        conn.close()

        return jsonify({
            "success": True,
            "message": "IBT successfully received",
            "ibtNumber": ibt.Number
        })

    except Exception as e:
        print("Error submitting IBT receive:", str(e))
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 500
