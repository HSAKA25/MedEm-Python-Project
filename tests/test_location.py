"""Tests for the location helpers in utils.py (no browser needed).

Run all tests from the project folder with:   python3 -m unittest discover tests
"""
import os
import sys
import unittest

# Make "import utils" work when the tests are started from the project folder
PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_FOLDER)

from utils import FALLBACK_HINT, haversine_km, inside_india, read_browser_location  # noqa: E402


class ReadBrowserLocationTest(unittest.TestCase):
    """read_browser_location() checks the answer the JavaScript sends after '📍 Use my location'."""

    def test_nothing_sent_yet(self):
        # Before the button is clicked there is no answer: no location and no message
        for value in [None, "", [], 42]:
            self.assertEqual(read_browser_location(value), (None, None))

    def test_good_location(self):
        location, message = read_browser_location({"lat": 19.076, "lon": 72.8777, "accuracy": 35.5})
        self.assertEqual(location, (19.076, 72.8777, 35.5))
        self.assertIsNone(message)

    def test_numbers_sent_as_text_are_accepted(self):
        location, message = read_browser_location({"lat": "18.5204", "lon": "73.8567", "accuracy": "20"})
        self.assertEqual(location, (18.5204, 73.8567, 20.0))
        self.assertIsNone(message)

    def test_accuracy_is_optional(self):
        for value in [{"lat": 28.61, "lon": 77.21}, {"lat": 28.61, "lon": 77.21, "accuracy": None},
                      {"lat": 28.61, "lon": 77.21, "accuracy": "unknown"},
                      {"lat": 28.61, "lon": 77.21, "accuracy": float("nan")}]:
            location, message = read_browser_location(value)
            self.assertEqual(location, (28.61, 77.21, None))
            self.assertIsNone(message)

    def test_permission_denied(self):
        location, message = read_browser_location({"error": 1})
        self.assertIsNone(location)
        self.assertIn("blocked location access", message)
        self.assertIn(FALLBACK_HINT, message)

    def test_position_unavailable(self):
        location, message = read_browser_location({"error": 2})
        self.assertIsNone(location)
        self.assertIn("could not be found", message)
        self.assertIn(FALLBACK_HINT, message)

    def test_timeout(self):
        location, message = read_browser_location({"error": 3})
        self.assertIsNone(location)
        self.assertIn("took too long", message)
        self.assertIn(FALLBACK_HINT, message)

    def test_browser_without_geolocation(self):
        location, message = read_browser_location({"error": "unsupported"})
        self.assertIsNone(location)
        self.assertIn("cannot share its location", message)
        self.assertIn(FALLBACK_HINT, message)

    def test_unknown_error_code(self):
        location, message = read_browser_location({"error": 99})
        self.assertIsNone(location)
        self.assertIn("could not be read", message)

    def test_missing_or_invalid_numbers(self):
        bad_values = [{}, {"lat": 19.0}, {"lon": 72.8}, {"lat": None, "lon": 72.8},
                      {"lat": "abc", "lon": 72.8}, {"lat": [19], "lon": 72.8},
                      {"lat": float("nan"), "lon": 72.8}, {"lat": 19.0, "lon": float("inf")}]
        for value in bad_values:
            location, message = read_browser_location(value)
            self.assertIsNone(location, value)
            self.assertIn("could not be read", message)
            self.assertIn(FALLBACK_HINT, message)

    def test_outside_india(self):
        location, message = read_browser_location({"lat": 51.5072, "lon": -0.1276, "accuracy": 10})  # London
        self.assertIsNone(location)
        self.assertIn("outside India", message)
        self.assertIn("51.5072, -0.1276", message)


class DistanceTest(unittest.TestCase):
    """The detected point is used with the same India check and haversine distance as before."""

    def test_inside_india(self):
        self.assertTrue(inside_india(19.076, 72.8777))     # Mumbai
        self.assertFalse(inside_india(51.5072, -0.1276))   # London
        self.assertFalse(inside_india(0.0, 0.0))

    def test_haversine_mumbai_to_pune(self):
        # Straight-line distance Mumbai -> Pune is about 120 km
        distance = haversine_km(19.076, 72.8777, 18.5204, 73.8567)
        self.assertAlmostEqual(distance, 120, delta=3)

    def test_haversine_same_point_is_zero(self):
        self.assertAlmostEqual(haversine_km(18.5, 73.8, 18.5, 73.8), 0.0)


if __name__ == "__main__":
    unittest.main()
