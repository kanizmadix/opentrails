import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

from scripts.outlook import CITIES, END, HIGH, LOW, RAIN, START, refresh


class OutlookTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.page = Path(directory.name) / "index.html"
        self.original = f"before{START}last good forecast{END}after"
        self.page.write_text(self.original)
        self.now = datetime(2026, 12, 21, 19, tzinfo=UTC)
        self.payload = [
            {
                "latitude": lat,
                "longitude": lon,
                "daily_units": {LOW: "°C", HIGH: "°C", RAIN: "%"},
                "daily": {
                    "time": [f"2026-12-{start+i}" for i in range(3)],
                    LOW: [-0.2, 2, 3], HIGH: [10, 11, 12], RAIN: [20, 30, 40],
                },
            }
            for (_, lat, lon, _), start in zip(CITIES, [21, 22, 21], strict=True)
        ]

    def test_local_dates_and_same_day_retry(self):
        provider = Mock(return_value=self.payload)
        refresh(self.page, self.now, provider)
        html = self.page.read_text()
        self.assertEqual(html.count("<time "), 9)
        self.assertIn("24 Dec", html)
        self.assertNotIn("-0°", html)
        self.assertTrue(html.startswith("before") and html.endswith("after"))
        refresh(self.page, self.now, provider)
        self.assertEqual(html, self.page.read_text())
        provider.assert_called_once()

    def test_next_morning_rolls_the_forecast_forward(self):
        provider = Mock(return_value=self.payload)
        refresh(self.page, self.now, provider)
        for city in self.payload:
            city["daily"]["time"] = ["2026-12-22", "2026-12-23", "2026-12-24"]
        refresh(self.page, self.now.replace(day=22, hour=1), provider)
        html = self.page.read_text()
        self.assertNotIn("21 Dec", html)
        self.assertEqual(html.count("24 Dec"), 3)
        self.assertEqual(provider.call_count, 2)

    def test_bad_forecasts_preserve_previous_page(self):
        for field, value in [(RAIN, None), (RAIN, 101), (LOW, 20), ("time", "2020-01-01")]:
            with self.subTest(field=field, value=value):
                series = self.payload[-1]["daily"][field]
                original = series[0]
                series[0] = value
                with self.assertRaises(ValueError):
                    refresh(self.page, self.now, Mock(return_value=self.payload))
                self.assertEqual(self.page.read_text(), self.original)
                series[0] = original

    def test_partial_response_or_outage_preserves_previous_page(self):
        for provider in [Mock(return_value=self.payload[:2]), Mock(side_effect=TimeoutError)]:
            with self.assertRaises((ValueError, TimeoutError)):
                refresh(self.page, self.now, provider)
            self.assertEqual(self.page.read_text(), self.original)
