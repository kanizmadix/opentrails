"""Tests for Open-Meteo weather service."""
from __future__ import annotations

import pytest
import respx
from httpx import Response

from app.config import settings
from app.services import open_meteo


@pytest.mark.asyncio
@respx.mock
async def test_forecast_summarizes_daily():
    respx.get(f"{settings.OPEN_METEO_BASE}/forecast").mock(
        return_value=Response(200, json={
            "daily": {
                "time": ["2026-05-01", "2026-05-02", "2026-05-03"],
                "temperature_2m_max": [20.0, 22.0, 24.0],
                "temperature_2m_min": [10.0, 12.0, 14.0],
                "precipitation_sum": [0.0, 5.0, 0.5],
            }
        })
    )
    summary = await open_meteo.forecast(48.85, 2.35, days=3)
    assert summary.avg_high_c == pytest.approx(22.0)
    assert summary.avg_low_c == pytest.approx(12.0)
    assert summary.rainy_days == 1
    assert summary.summary
    assert len(summary.daily_high_c) == 3


@pytest.mark.asyncio
@respx.mock
async def test_historical_climate_returns_summary():
    respx.get("https://archive-api.open-meteo.com/v1/archive").mock(
        return_value=Response(200, json={
            "daily": {
                "time": ["2023-01-01"],
                "temperature_2m_max": [5.0],
                "temperature_2m_min": [-2.0],
                "precipitation_sum": [3.0],
            }
        })
    )
    summary = await open_meteo.historical_climate(48.85, 2.35)
    assert summary.avg_high_c == 5.0


def test_itinerary_and_packing_keep_forecast_dates_and_missing_values():
    from app.ai import itinerary_builder, packing_list
    from app.models.destinations import CountryProfile
    from app.models.itinerary import ItineraryRequest
    from app.models.packing import PackingRequest

    trip = dict(destination="Tokyo", start_date="2026-12-23", end_date="2026-12-25")
    weather = open_meteo._summarize({"daily": {
        "time": ["2026-12-22", "2026-12-23", "2026-12-24"],
        "temperature_2m_max": [10, 12, 14],
        "temperature_2m_min": [0, 2, 6],
        "precipitation_sum": [0, None, 12],
    }})
    assert weather.daily_precip_mm == [0, None, 12]
    assert weather.avg_high_c == 12
    for prompt in (
        itinerary_builder._build_user_prompt(ItineraryRequest(**trip), [], weather),
        packing_list._build_user_prompt(PackingRequest(**trip), weather, CountryProfile(name="Japan")),
    ):
        assert "2026-12-22" not in prompt
        assert "2026-12-23: low 2 °C, high 12 °C, precipitation unknown" in prompt
        assert "2026-12-24: low 6 °C, high 14 °C, precipitation 12 mm" in prompt
        assert "Unlisted dates have no forecast" in prompt


def test_outside_window_and_ambiguous_readings_are_not_guessed():
    from datetime import date

    day = date(2027, 1, 1)
    weather = open_meteo._summarize({"daily": {
        "time": ["2026-12-31", "2027-01-01"],
        "precipitation_sum": [5],
    }})
    assert "precipitation unknown" in weather.for_trip(day, day)
    assert "unavailable" in weather.for_trip(date(2027, 2, 1), date(2027, 2, 3))
    weather.dates = [day.isoformat(), day.isoformat()]
    assert "unavailable" in weather.for_trip(day, day)
