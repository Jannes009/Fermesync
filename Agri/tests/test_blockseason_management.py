

from types import SimpleNamespace

from flask import Flask

from Agri.routes import setup


class FakeCursor:
    def __init__(self, is_project_active=True):
        self.is_project_active = is_project_active
        self.statements = []
        self.pending_rows = []

    def execute(self, statement, params=()):
        self.statements.append((statement, params))
        if "SELECT 1 FROM cmn._uvProject" in statement:
            if self.is_project_active:
                self.pending_rows.append(SimpleNamespace(ProjectLink=123))
        elif "SELECT BSProjectId FROM agr.BlockSeasons" in statement:
            self.pending_rows.append(SimpleNamespace(BSProjectId=123))
        elif "SELECT BS.IdBlockSeason" in statement:
            self.pending_rows.append(SimpleNamespace(IdBlockSeason=7))
        elif "SELECT IdBlockSeason FROM agr.BlockSeasons WITH" in statement:
            self.pending_rows.append(None)
        elif "OUTPUT INSERTED.IdBlockSeason" in statement:
            self.pending_rows.append((7,))
        return self

    def fetchone(self):
        return self.pending_rows.pop(0) if self.pending_rows else None


class FakeConnection:
    def __init__(self, is_project_active=True):
        self.fake_cursor = FakeCursor(is_project_active)
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


def set_admin_user(monkeypatch):
    monkeypatch.setattr(
        setup,
        "current_user",
        SimpleNamespace(permissions={"AGR_MAIN"}, projects=[10]),
    )


def test_full_update_can_change_active_status(monkeypatch):
    connection = FakeConnection()
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)

    payload = {
        "id": 7,
        "season_year": 2026,
        "farm_id": 1,
        "warehouse_id": 2,
        "crop_id": 3,
        "variety_id": 4,
        "ha": 5,
        "plant_date": "2026-09-01",
        "field_id": 6,
        "block_no": "A",
        "is_active": False,
    }
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason/update", method="POST", json=payload):
        response = setup.update_block_season.__wrapped__()

    update_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.status_code == 200
    assert params[8] == 0
    assert "BSIsActive = ?" in update_sql
    assert connection.committed
    assert connection.closed


def test_create_returns_new_block_season_id_and_defaults_active(monkeypatch):
    connection = FakeConnection()
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    payload = {
        "project_id": 123,
        "season_year": 2026,
        "farm_id": 1,
        "warehouse_id": 2,
        "crop_id": 3,
        "variety_id": 4,
        "ha": 5,
        "plant_date": "2026-09-01",
        "field_id": 6,
        "block_no": "A",
    }
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason", method="POST", json=payload):
        response = setup.add_block_season.__wrapped__()

    insert_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "INSERT INTO agr.BlockSeasons" in sql
    )
    assert response.get_json() == {"success": True, "block_season_id": 7}
    assert len(params) == 20
    assert "BSIsActive" in insert_sql
    assert params[9] == 1
    assert connection.committed


def test_create_rejects_inactive_project(monkeypatch):
    connection = FakeConnection(is_project_active=False)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    payload = {
        "project_id": 123,
        "season_year": 2026,
        "farm_id": 1,
        "warehouse_id": 2,
        "crop_id": 3,
        "variety_id": 4,
        "ha": 5,
        "plant_date": "2026-09-01",
        "field_id": 6,
        "block_no": "A",
    }
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason", method="POST", json=payload):
        response, status = setup.add_block_season.__wrapped__()

    assert status == 404
    assert not any("INSERT INTO agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert any("ActiveProject = 1" in sql for sql, _ in connection.fake_cursor.statements)
    assert not connection.committed
    assert connection.closed


def test_quick_harvest_update_changes_only_harvest_status(monkeypatch):
    connection = FakeConnection()
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context(
        "/agri/setup/blockseason/7/harvest-status",
        method="POST",
        json={"is_harvest_fully_sold": True},
    ):
        response = setup.update_block_season_harvest_status.__wrapped__(7)

    update_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.status_code == 200
    assert params == (1, 7)
    assert "SET BSIsHarvestFullySold = ?, BSModifiedAt = GETDATE()" in update_sql
    assert connection.committed
