

from types import SimpleNamespace

from flask import Flask

from Agri.routes import setup


class FakeCursor:
    def __init__(self, is_closed=False):
        self.is_closed = is_closed
        self.statements = []
        self.pending_rows = []

    def execute(self, statement, params=()):
        self.statements.append((statement, params))
        if "SELECT 1 FROM cmn._uvProject" in statement:
            self.pending_rows.append(SimpleNamespace(ProjectLink=123))
        elif "SELECT BSProjectId, BSIsClosed" in statement:
            self.pending_rows.append(SimpleNamespace(BSProjectId=123, BSIsClosed=self.is_closed))
        elif "SELECT BS.BSIsClosed" in statement:
            self.pending_rows.append(SimpleNamespace(BSIsClosed=self.is_closed))
        elif "SELECT IdBlockSeason FROM agr.BlockSeasons WITH" in statement:
            self.pending_rows.append(None)
        elif "OUTPUT INSERTED.IdBlockSeason" in statement:
            self.pending_rows.append((7,))
        return self

    def fetchone(self):
        return self.pending_rows.pop(0) if self.pending_rows else None


class FakeConnection:
    def __init__(self, is_closed=False):
        self.fake_cursor = FakeCursor(is_closed)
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


def test_full_update_rejects_closed_block_season(monkeypatch):
    connection = FakeConnection(is_closed=True)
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
    }
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason/update", method="POST", json=payload):
        response, status = setup.update_block_season.__wrapped__()

    assert status == 409
    assert not any("UPDATE agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert connection.closed


def test_create_starts_open_and_returns_the_new_block_season_id(monkeypatch):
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
    assert "BSIsClosed" in insert_sql and "0, GETDATE(), GETDATE()" in insert_sql
    assert connection.committed


def test_quick_harvest_update_changes_only_harvest_status(monkeypatch):
    connection = FakeConnection(is_closed=False)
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
    assert "ISNULL(BSIsClosed, 0) = 0" in update_sql
    assert connection.committed


def test_quick_harvest_update_treats_null_closed_flag_as_open(monkeypatch):
    connection = FakeConnection(is_closed=None)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context(
        "/agri/setup/blockseason/7/harvest-status",
        method="POST",
        json={"is_harvest_fully_sold": True},
    ):
        response = setup.update_block_season_harvest_status.__wrapped__(7)

    update_sql, _ = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.status_code == 200
    assert "ISNULL(BSIsClosed, 0) = 0" in update_sql
    assert connection.committed


def test_quick_harvest_update_rejects_closed_block_season(monkeypatch):
    connection = FakeConnection(is_closed=True)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context(
        "/agri/setup/blockseason/7/harvest-status",
        method="POST",
        json={"is_harvest_fully_sold": False},
    ):
        response, status = setup.update_block_season_harvest_status.__wrapped__(7)

    assert status == 409
    assert not any("UPDATE agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)


def test_close_only_changes_closed_flag(monkeypatch):
    connection = FakeConnection(is_closed=False)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason/7/close", method="POST"):
        response = setup.close_block_season.__wrapped__(7)

    update_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.get_json() == {"success": True, "is_closed": True}
    assert params == (1, 7, 0)
    assert "SET BSIsClosed = ?, BSModifiedAt = GETDATE()" in update_sql
    assert "BSIsHarvestFullySold" not in update_sql
    assert connection.committed


def test_close_treats_null_closed_flag_as_open(monkeypatch):
    connection = FakeConnection(is_closed=None)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason/7/close", method="POST"):
        response = setup.close_block_season.__wrapped__(7)

    update_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.get_json() == {"success": True, "is_closed": True}
    assert params == (1, 7, 0)
    assert "ISNULL(BSIsClosed, 0) = ?" in update_sql
    assert connection.committed


def test_reopening_only_changes_closed_flag(monkeypatch):
    connection = FakeConnection(is_closed=True)
    set_admin_user(monkeypatch)
    monkeypatch.setattr(setup, "create_db_connection", lambda: connection)
    app = Flask(__name__)
    with app.test_request_context("/agri/setup/blockseason/7/reopen", method="POST"):
        response = setup.reopen_block_season.__wrapped__(7)

    update_sql, params = next(
        (sql, params)
        for sql, params in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert response.get_json() == {"success": True, "is_closed": False}
    assert params == (0, 7, 1)
    assert "SET BSIsClosed = ?, BSModifiedAt = GETDATE()" in update_sql
    assert "BSIsHarvestFullySold" not in update_sql
    assert connection.committed
