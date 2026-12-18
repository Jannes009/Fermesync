from datetime import datetime

from Agri.routes.suggested_ibt import _iso_week_key


def test_iso_week_key_handles_week_53_at_year_end():
    assert _iso_week_key(datetime(2026, 12, 31)) == "2026-53"


def test_iso_week_key_uses_iso_year_for_january_dates():
    assert _iso_week_key(datetime(2027, 1, 1)) == "2026-53"
    assert _iso_week_key(datetime(2027, 1, 4)) == "2027-01"
