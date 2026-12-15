"""Exercise page navigation and the itinerary API's save/reopen contract."""

from datetime import date

import pytest

from app.exceptions import UpstreamAPIError
from app.models.common import GeoPoint, Place

PARAMS = {
    "destination": "Paris",
    "start_date": "2027-01-04",
    "end_date": "2027-01-04",
    "travelers": 2,
    "budget_usd": 240,
    "interests": ["food"],
}


@pytest.mark.parametrize("page", [
    "about", "attractions", "destination", "flights", "hotels",
    "itinerary", "search", "trip", "wishlist",
])
def test_navigation_serves_existing_templates(app_client, page):
    response = app_client.get(f"/{page}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_reversed_dates_are_rejected_before_provider_calls(app_client):
    response = app_client.post("/api/itinerary/generate", json={**PARAMS, "end_date": "2027-01-03"})
    assert response.status_code == 422


def test_itinerary_can_be_saved_and_reopened_during_optional_provider_outage(
    app_client, disable_rate_limit, mock_claude, monkeypatch,
):
    async def geocode(_query):
        return Place(name="Paris", geo=GeoPoint(lat=48.86, lon=2.35))

    async def unavailable(*args, **kwargs):
        raise UpstreamAPIError("Optional provider is unavailable")

    monkeypatch.setattr("app.services.nominatim.geocode_one", geocode)
    monkeypatch.setattr("app.services.open_meteo.forecast", unavailable)
    monkeypatch.setattr("app.services.providers.search_attractions", unavailable)
    mock_claude.set_response('{"title":"Paris on foot","days":[{"title":"River walk","activities":[]}]}')

    response = app_client.post("/api/itinerary/generate", json=PARAMS)
    assert response.status_code == 200, response.text
    itinerary = response.json()
    assert itinerary["days"][0]["date"] == date(2027, 1, 4).isoformat()
    assert itinerary["request"]["budget_usd"] == 240

    trip = app_client.post("/api/trips", json={**PARAMS, "name": itinerary["title"]})
    assert trip.status_code == 201
    trip_id = trip.json()["id"]
    saved = app_client.post("/api/itinerary/save", params={"trip_id": trip_id}, json=itinerary)
    assert saved.status_code == 200
    assert saved.json()["count"] == 1
    reopened = app_client.get(f"/api/itinerary/trip/{trip_id}")
    assert reopened.json() == itinerary["days"]
