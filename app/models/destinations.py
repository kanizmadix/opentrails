"""Destination intelligence and country profile models."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class VisaInfo(BaseModel):
    requirement: str = Field(..., description="visa-free / visa-on-arrival / e-visa / required / unknown")
    max_stay_days: int | None = None
    notes: str | None = None
    source: str | None = None


class WeatherSummary(BaseModel):
    daily_high_c: list[float | None] = Field(default_factory=list)
    daily_low_c: list[float | None] = Field(default_factory=list)
    daily_precip_mm: list[float | None] = Field(default_factory=list)
    dates: list[str] = Field(default_factory=list)
    summary: str | None = None
    avg_high_c: float | None = None
    avg_low_c: float | None = None
    rainy_days: int | None = None

    def for_trip(self, start: date, end: date) -> str:
        """Only describe local dates covered by both the forecast and the trip."""
        unknown = "Weather unavailable for these dates. Do not assume a forecast."
        if len(set(self.dates)) != len(self.dates):
            return unknown

        def value(series: list[float | None], index: int, unit: str) -> str:
            if len(series) != len(self.dates) or series[index] is None:
                return "unknown"
            return f"{series[index]:g} {unit}"

        rows = []
        for i, day in enumerate(self.dates):
            try:
                local_date = date.fromisoformat(day)
            except ValueError:
                continue
            if start <= local_date <= end:
                rows.append(
                    f"{local_date}: low {value(self.daily_low_c, i, '°C')}, "
                    f"high {value(self.daily_high_c, i, '°C')}, "
                    f"precipitation {value(self.daily_precip_mm, i, 'mm')}"
                )
        if not rows:
            return unknown
        return "Unlisted dates have no forecast.\n" + "\n".join(rows)


class BestSeasonInfo(BaseModel):
    best_months: list[str] = Field(default_factory=list)
    avoid_months: list[str] = Field(default_factory=list)
    reason: str | None = None


class CountryProfile(BaseModel):
    name: str
    official_name: str | None = None
    code_alpha2: str | None = None
    code_alpha3: str | None = None
    capital: str | None = None
    region: str | None = None
    subregion: str | None = None
    population: int | None = None
    area_km2: float | None = None
    languages: dict[str, str] = Field(default_factory=dict)
    currencies: dict[str, dict[str, str]] = Field(default_factory=dict)
    timezones: list[str] = Field(default_factory=list)
    flag_emoji: str | None = None
    flag_svg: str | None = None
    calling_code: str | None = None
    drives_on: str | None = None
    plug_types: list[str] = Field(default_factory=list)


class DestinationIntel(BaseModel):
    country: CountryProfile
    visa: VisaInfo | None = None
    weather: WeatherSummary | None = None
    best_season: BestSeasonInfo | None = None
    safety_tips: list[str] = Field(default_factory=list)
    cultural_etiquette: list[str] = Field(default_factory=list)
    common_scams: list[str] = Field(default_factory=list)
    tipping_norms: str | None = None
    emergency_numbers: dict[str, str] = Field(default_factory=dict)
    summary: str | None = None
    wikivoyage_url: str | None = None
