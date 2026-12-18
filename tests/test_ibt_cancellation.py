from types import SimpleNamespace

from flask import Flask

from Inventory.routes import IBT


def test_cancellation_rejects_an_ibt_that_is_already_cancelled(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.result = None

        def execute(self, statement, params=()):
            if 'FROM stk._uvIBTSummary' in statement:
                self.result = SimpleNamespace(FromWhseLink=1, ToWhseLink=2)
            elif 'FROM stk.IBT WITH (UPDLOCK, HOLDLOCK)' in statement:
                self.result = SimpleNamespace(
                    IBTWorkflowStatus='CANCELLED',
                    IBTReversalIBTNo='IBT-REV-1',
                )

        def fetchone(self):
            return self.result

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.fake_cursor = FakeCursor()

        def cursor(self):
            return self.fake_cursor

        def close(self):
            pass

    monkeypatch.setattr(IBT, 'current_user', SimpleNamespace(
        id=7,
        permissions=['IBT_APPROVE'],
        warehouses=[1],
    ))
    monkeypatch.setattr(IBT, 'create_db_connection', FakeConnection)
    app = Flask(__name__)

    with app.test_request_context('/ibt/IBT-1/cancel', method='POST'):
        response, status = IBT.cancel_ibt.__wrapped__('IBT-1')

    assert status == 409
    assert response.get_json()['message'] == 'IBT was already cancelled by balancing IBT IBT-REV-1.'


def test_balancing_ibt_reverses_route_and_copies_each_quantity(monkeypatch):
    class DetailCollection(list):
        def Add(self, line):
            self.append(line)

    class FakeLine:
        pass

    class FakeBalancingIBT:
        def __init__(self):
            self.Detail = DetailCollection()
            self.Number = None

        def Save(self):
            self.Number = 'IBT-REV-1'

        def IssueStock(self):
            self.issued = True

    class FakeEvolution:
        WarehouseIBT = FakeBalancingIBT
        WarehouseIBTLine = FakeLine
        Warehouse = staticmethod(lambda warehouse_id: ('warehouse', warehouse_id))
        Project = staticmethod(lambda project_id: ('project', project_id))
        InventoryItem = staticmethod(lambda product_id: ('product', product_id))

    monkeypatch.setattr(IBT, 'Evo', FakeEvolution)

    number, balancing_ibt = IBT._create_balancing_ibt(
        'IBT-ORIGINAL',
        10,
        20,
        [
            {'product_id': 101, 'quantity': 4.5},
            {'product_id': 202, 'quantity': 2.0},
        ],
    )

    assert number == 'IBT-REV-1'
    assert balancing_ibt.WarehouseFrom == ('warehouse', 20)
    assert balancing_ibt.WarehouseTo == ('warehouse', 10)
    assert [line.InventoryItem for line in balancing_ibt.Detail] == [
        ('product', 101),
        ('product', 202),
    ]
    assert [line.QuantityIssued for line in balancing_ibt.Detail] == [4.5, 2.0]
    assert not hasattr(balancing_ibt, 'issued')


def test_approved_ibt_is_completed_and_reversed(monkeypatch):
    class DetailCollection(list):
        def Add(self, line):
            self.append(line)

    class FakeLine:
        pass

    transfers = {}

    class FakeTransfer:
        def __init__(self, number=None):
            self.Number = number
            self.Detail = DetailCollection()
            self.actions = []
            if number:
                transfers[number] = self

        def Save(self):
            self.Number = 'IBT-REV-1'
            transfers[self.Number] = self

        def IssueStock(self):
            self.actions.append('issue')

        def ReceiveStock(self):
            self.actions.append('receive')

    original = FakeTransfer('IBT-ORIGINAL')
    original_line = FakeLine()
    original_line.QuantityIssued = 4
    original.Detail.Add(original_line)

    class FakeEvolution:
        @staticmethod
        def WarehouseIBT(number=None):
            if number:
                return transfers[number]
            return FakeTransfer()

        WarehouseIBTLine = FakeLine
        Warehouse = staticmethod(lambda warehouse_id: warehouse_id)
        Project = staticmethod(lambda project_id: project_id)
        InventoryItem = staticmethod(lambda product_id: product_id)

    class FakeCursor:
        def __init__(self):
            self.result = None
            self.rows = []
            self.rowcount = 1
            self.executed = []

        def execute(self, statement, params=()):
            self.executed.append((statement, params))
            if 'SELECT TOP 1 FromWhseLink' in statement:
                self.result = SimpleNamespace(FromWhseLink=1, ToWhseLink=2)
            elif 'SELECT IBTWorkflowStatus, IBTReversalIBTNo' in statement:
                self.result = SimpleNamespace(
                    IBTWorkflowStatus='APPROVED',
                    IBTReversalIBTNo=None,
                )
            elif 'SELECT DISTINCT IDWhseIBTLines' in statement:
                self.rows = [
                    SimpleNamespace(IDWhseIBTLines=1, StockLink=101, fQtyIssued=4),
                ]
            elif 'SELECT IdIBT FROM stk.IBT' in statement:
                self.result = None
            else:
                self.result = None
                self.rowcount = 1

        def fetchone(self):
            return self.result

        def fetchall(self):
            return self.rows

        def close(self):
            pass

    class FakeConnection:
        def __init__(self):
            self.fake_cursor = FakeCursor()
            self.commits = 0

        def cursor(self):
            return self.fake_cursor

        def commit(self):
            self.commits += 1

        def rollback(self):
            pass

        def close(self):
            pass

    class FakeEvolutionConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    connection = FakeConnection()
    monkeypatch.setattr(IBT, 'current_user', SimpleNamespace(
        id=7,
        permissions=['IBT_APPROVE'],
        warehouses=[1],
    ))
    monkeypatch.setattr(IBT, 'create_db_connection', lambda: connection)
    monkeypatch.setattr(IBT, 'close_db_connection', lambda conn, cursor: None)
    monkeypatch.setattr(IBT, 'EvolutionConnection', FakeEvolutionConnection)
    monkeypatch.setattr(IBT, 'Evo', FakeEvolution)
    app = Flask(__name__)

    with app.test_request_context('/ibt/IBT-ORIGINAL/cancel', method='POST'):
        result = IBT.cancel_ibt.__wrapped__('IBT-ORIGINAL')
    response, status = result if isinstance(result, tuple) else (result, 200)

    assert status == 200
    assert response.get_json()['balancing_ibt_number'] == 'IBT-REV-1'
    assert original.actions == ['issue', 'receive']
    reverse = transfers['IBT-REV-1']
    assert reverse.WarehouseFrom == 2
    assert reverse.WarehouseTo == 1
    assert reverse.actions == ['issue', 'receive']
    assert reverse.Detail[0].QuantityIssued == 4.0
    assert any(
        "IBTWorkflowStatus = 'CANCELLED'" in statement
        for statement, _ in connection.fake_cursor.executed
    )
