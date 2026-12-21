from decimal import Decimal
from pathlib import Path

import pytest
from jinja2 import Environment

from Inventory.routes import GRV, module_settings, purchase_order


class FakeCursor:
    def __init__(self, costs, conversion_factor):
        self.costs = costs
        self.conversion_factor = conversion_factor
        self.result = []

    def execute(self, statement, params=()):
        if "FROM cmn._uvStockCosts" in statement:
            self.result = self.costs
        elif "EXEC cmn.GetUnitConversion" in statement:
            self.result = [(params[0], params[1], self.conversion_factor)]
        return self

    def fetchall(self):
        return self.result

    def fetchone(self):
        return self.result[0] if self.result else None


class FakeConnection:
    def __init__(self, costs, conversion_factor):
        self.fake_cursor = FakeCursor(costs, conversion_factor)
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def close(self):
        self.closed = True


def _settings(above="10", below="25"):
    return {
        module_settings.SETTING_KEYS["purchase_order"]["above"]: Decimal(above),
        module_settings.SETTING_KEYS["purchase_order"]["below"]: Decimal(below),
    }


@pytest.mark.parametrize(
    ("unit_price", "expected_violations"),
    [
        ("11", 0),
        ("11.02", 1),
        ("7.5", 0),
        ("7.4", 1),
    ],
)
def test_price_variance_checks_both_limits_in_stocking_units(
    monkeypatch, unit_price, expected_violations
):
    connection = FakeConnection(
        costs=[(101, Decimal("5"), 14)],
        conversion_factor=Decimal("2"),
    )
    monkeypatch.setattr(module_settings, "create_db_connection", lambda: connection)
    monkeypatch.setattr(
        module_settings, "get_inventory_price_settings", lambda: _settings()
    )

    violations = module_settings.check_price_variance(
        "purchase_order",
        [{
            "stock_id": 101,
            "unit_id": 7,
            "unit_price": unit_price,
            "description": "Item A",
        }],
    )

    assert len(violations) == expected_violations
    assert connection.closed


def test_price_variance_skips_missing_or_zero_average_cost(monkeypatch):
    connection = FakeConnection(
        costs=[(101, Decimal("0"), 14)],
        conversion_factor=None,
    )
    monkeypatch.setattr(module_settings, "create_db_connection", lambda: connection)
    monkeypatch.setattr(
        module_settings, "get_inventory_price_settings", lambda: _settings()
    )

    violations = module_settings.check_price_variance(
        "purchase_order",
        [{
            "stock_id": 101,
            "unit_id": 7,
            "unit_price": "100",
            "description": "Item A",
        }],
    )

    assert violations == []


def test_settings_reader_maps_existing_min_above_key_to_max_below():
    class SettingsCursor:
        def execute(self, statement, params):
            return self

        def fetchall(self):
            return [
                ("purchase_order.max_variance_above_pct", "100"),
                ("purchase_order.min_variance_above_pct", "50"),
                ("grv.max_variance_above_pct", "100"),
                ("grv.min_variance_above_pct", "50"),
            ]

    values = module_settings._read_inventory_price_settings(SettingsCursor())

    assert values["purchase_order.max_variance_below_pct"] == Decimal("50")
    assert values["grv.max_variance_below_pct"] == Decimal("50")


def test_purchase_order_endpoint_returns_price_variance_error_before_sdk(monkeypatch):
    user = type("User", (), {"permissions": ["PO_CREATE"]})()
    monkeypatch.setattr(purchase_order, "current_user", user)
    monkeypatch.setattr(
        purchase_order, "check_price_variance", lambda document, lines: ["Item A is too expensive."]
    )

    from flask import Flask

    app = Flask(__name__)
    payload = {
        "supplier_id": 1,
        "warehouse_id": 1,
        "description": "Variance test",
        "lines": [{
            "item_id": 101,
            "unit_id": 7,
            "qty": 1,
            "unit_price": 12,
        }],
    }
    with app.test_request_context(
        "/inventory/purchase_order/create-order",
        method="POST",
        json=payload,
    ):
        response, status = purchase_order.create_purchase_order.__wrapped__()

    assert status == 400
    assert "Item A is too expensive." in response.get_json()["message"]


def test_grv_endpoint_returns_price_variance_error_before_sdk(monkeypatch):
    class GRVCursor:
        def execute(self, statement, params=()):
            return self

        def fetchall(self):
            return [(123, 101, "Item A", 12, "Each", 7)]

    class GRVConnection:
        def cursor(self):
            return GRVCursor()

        def close(self):
            pass

    user = type(
        "User",
        (),
        {"permissions": ["GRV_CREATE"], "warehouses": [1]},
    )()
    monkeypatch.setattr(GRV, "current_user", user)
    monkeypatch.setattr(GRV, "create_db_connection", GRVConnection)
    monkeypatch.setattr(
        GRV, "check_price_variance", lambda document, lines: ["Item A is too expensive."]
    )

    from flask import Flask

    app = Flask(__name__)
    with app.test_request_context(
        "/inventory/submit_grv",
        method="POST",
        json={
            "poNumber": "PO-123",
            "supplierRef": "INV-123",
            "lines": [{"lineId": 123, "qty": 1}],
        },
    ):
        response, status = GRV.submit_grv()

    assert status == 400
    assert "Item A is too expensive." in response.get_json()["error"]


def test_settings_and_sidebar_templates_parse():
    root = Path(__file__).parents[1]
    templates = [
        root / "Inventory" / "templates" / "inventory_settings.html",
        root / "main_templates" / "inventory-taskbar.html",
        root / "main_templates" / "market_taskbar.html",
    ]

    for template in templates:
        Environment().parse(template.read_text(encoding="utf-8"))

    inventory_taskbar = (root / "main_templates" / "inventory-taskbar.html").read_text(
        encoding="utf-8"
    )
    market_taskbar = (root / "main_templates" / "market_taskbar.html").read_text(
        encoding="utf-8"
    )
    desktop_nav = inventory_taskbar.split('<nav class="desktop-nav"', 1)[1].split(
        "</nav>", 1
    )[0]
    account_menu = inventory_taskbar.split(
        '<div class="dropdown" role="menu" aria-label="Account menu">', 1
    )[1].split("</div>", 1)[0]
    mobile_nav = inventory_taskbar.split(
        '<ul class="mobile-nav-list">', 1
    )[1].split("</ul>", 1)[0]
    mobile_account = inventory_taskbar.split(
        '<div class="mobile-nav-footer">', 1
    )[1].split("</div>", 1)[0]
    assert "url_for('inventory.settings')" not in desktop_nav
    assert "url_for('inventory.settings')" in account_menu
    assert "url_for('inventory.settings')" not in mobile_nav
    assert "url_for('inventory.settings')" in mobile_account
    assert "url_for('inventory.settings')" not in market_taskbar
