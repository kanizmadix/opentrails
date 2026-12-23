from datetime import date
from unittest.mock import AsyncMock

from app.services import kiwi


async def test_missing_segment_times_do_not_turn_into_current_time(monkeypatch):
    segment = {"local_departure": "2026-05-10T08:00:00Z", "local_arrival": "2026-05-10T10:00:00Z"}
    data = [{"route": [{**segment, "local_arrival": None}]}, {"id": "valid", "route": [segment]}]
    monkeypatch.setattr(kiwi, "_ensure_key", lambda: None)
    monkeypatch.setattr(kiwi, "get_json", AsyncMock(return_value={"data": data}))
    offers = await kiwi.flight_search(origin="LHR", destination="CDG", date_from=date(2026, 5, 10))
    assert [offer.id for offer in offers] == ["valid"]
    assert offers[0].segments[0].departure_at.hour == 8
