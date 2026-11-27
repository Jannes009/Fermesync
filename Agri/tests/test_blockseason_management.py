from types import SimpleNamespace

from Maintenance.services import block_season_service
from Core.block_season_rules import block_season_availability_sql


class FakeCursor:
    def __init__(self):
        self.statements = []
        self.pending_rows = []
        self.rowcount = 1
        self.operational_records = False

    def execute(self, statement, params=()):
        self.statements.append((statement, params))
        if "SELECT 1 FROM cmn._uvProject" in statement:
            self.pending_rows.append(SimpleNamespace(ProjectLink=123))
        elif "SELECT CASE WHEN EXISTS" in statement:
            self.pending_rows.append((int(self.operational_records),))
        elif "SELECT BS.IdBlockSeason" in statement:
            self.pending_rows.append(SimpleNamespace(IdBlockSeason=7))
        elif "SELECT BS.BSProjectId" in statement:
            self.pending_rows.append((123, 2026, 1, 6, 2, 3, 4, "A"))
        elif "SELECT IdBlockSeason FROM agr.BlockSeasons" in statement:
            self.pending_rows.append(None)
        elif "OUTPUT INSERTED.IdBlockSeason" in statement:
            self.pending_rows.append((7,))
        return self

    def fetchone(self):
        return self.pending_rows.pop(0) if self.pending_rows else None


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()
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


def test_shared_availability_update_only_changes_requested_flags(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)

    assert block_season_service.update_availability_flags(
        7, [10], {"allow_delivery_notes": False}
    )
    update_sql, params = next(
        (sql, values)
        for sql, values in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert "BSAllowDeliveryNotes = ?" in update_sql
    assert "BSAllowSprayInstructions" not in update_sql
    assert "BSIsActive" not in update_sql
    assert params == (0, 7)
    assert connection.committed
    assert connection.closed


def test_shared_active_update_changes_only_active_status(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)

    assert block_season_service.update_active_status(7, [10], False)
    update_sql, params = next(
        (sql, values)
        for sql, values in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert "SET BSIsActive = ?" in update_sql
    assert params == (0, 7)
    assert connection.committed
    assert connection.closed


def test_shared_create_includes_independent_availability_flags(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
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
        "is_active": True,
        "allow_spray_instructions": False,
        "allow_delivery_notes": True,
    }

    assert block_season_service.create_block_season([10], payload) == 7
    insert_sql, params = next(
        (sql, values)
        for sql, values in connection.fake_cursor.statements
        if "INSERT INTO agr.BlockSeasons" in sql
    )
    assert "BSIsActive" in insert_sql
    assert "BSAllowSprayInstructions" in insert_sql
    assert "BSAllowDeliveryNotes" in insert_sql
    assert params[10:12] == (0, 1)
    assert params[9] == 1
    assert connection.committed


def test_shared_update_persists_each_permission_independently(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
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
        "is_active": False,
        "allow_spray_instructions": True,
        "allow_delivery_notes": False,
    }

    assert block_season_service.update_block_season(7, [10], payload)
    update_sql, params = next(
        (sql, values)
        for sql, values in connection.fake_cursor.statements
        if "UPDATE agr.BlockSeasons" in sql
    )
    assert "BSIsActive = ?" in update_sql
    assert "BSAllowSprayInstructions = ?" in update_sql
    assert "BSAllowDeliveryNotes = ?" in update_sql
    assert params[9:12] == (0, 1, 0)
    assert connection.committed


def test_shared_update_allows_non_identification_changes_when_in_use(monkeypatch):
    connection = FakeConnection()
    connection.fake_cursor.operational_records = True
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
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
        "is_active": True,
        "allow_spray_instructions": True,
        "allow_delivery_notes": True,
    }

    assert block_season_service.update_block_season(7, [10], payload)
    assert any("UPDATE agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert connection.committed


def test_shared_update_rejects_identification_changes_when_in_use(monkeypatch):
    connection = FakeConnection()
    connection.fake_cursor.operational_records = True
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
    payload = {
        "project_id": 123,
        "season_year": 2026,
        "farm_id": 9,
        "warehouse_id": 2,
        "crop_id": 3,
        "variety_id": 4,
        "ha": 5,
        "plant_date": "2026-09-01",
        "field_id": 6,
        "block_no": "A",
        "is_active": True,
        "allow_spray_instructions": True,
        "allow_delivery_notes": True,
    }

    assert block_season_service.update_block_season(
        7, [10], payload
    ) == block_season_service.BLOCK_SEASON_IN_USE
    assert not any("UPDATE agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert not connection.committed


def test_shared_update_allows_identification_changes_when_not_in_use(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
    payload = {
        "project_id": 123,
        "season_year": 2026,
        "farm_id": 9,
        "warehouse_id": 2,
        "crop_id": 3,
        "variety_id": 4,
        "ha": 5,
        "plant_date": "2026-09-01",
        "field_id": 6,
        "block_no": "A",
        "is_active": True,
        "allow_spray_instructions": True,
        "allow_delivery_notes": True,
    }

    assert block_season_service.update_block_season(7, [10], payload)
    assert connection.committed


def test_shared_update_rejects_duplicate_season(monkeypatch):
    connection = FakeConnection()
    connection.fake_cursor.pending_rows.extend([
        (123, 2026, 1, 6, 2, 3, 4, "A"),
        (0,),
        SimpleNamespace(IdBlockSeason=8),
    ])
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)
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

    assert block_season_service.update_block_season(7, [10], payload) is False
    assert not connection.committed
    assert connection.closed


def test_shared_delete_rejects_block_seasons_with_operational_records(monkeypatch):
    connection = FakeConnection()
    connection.fake_cursor.operational_records = True
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)

    assert block_season_service.delete_block_season(
        7, [10]
    ) == block_season_service.BLOCK_SEASON_IN_USE
    assert not any("DELETE FROM agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert not connection.committed


def test_shared_delete_removes_unreferenced_block_season(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(block_season_service, "create_db_connection", lambda: connection)

    assert block_season_service.delete_block_season(7, [10])
    assert any("DELETE FROM agr.BlockSeasons" in sql for sql, _ in connection.fake_cursor.statements)
    assert connection.committed


def test_availability_rules_require_active_season_and_operation_flag():
    assert block_season_availability_sql("spray") == (
        "ISNULL(BS.BSIsActive, 0) = 1 "
        "AND ISNULL(BS.BSAllowSprayInstructions, 0) = 1"
    )
    assert block_season_availability_sql("delivery", "Season") == (
        "ISNULL(Season.BSIsActive, 0) = 1 "
        "AND ISNULL(Season.BSAllowDeliveryNotes, 0) = 1"
    )


def test_availability_rule_rejects_unknown_operation_and_unsafe_alias():
    try:
        block_season_availability_sql("harvest")
        assert False, "Unknown operation must be rejected"
    except ValueError:
        pass
    try:
        block_season_availability_sql("delivery", "BS; DROP TABLE agr.BlockSeasons")
        assert False, "Unsafe SQL aliases must be rejected"
    except ValueError:
        pass
