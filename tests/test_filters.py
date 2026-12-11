"""Tests for the filter, sort, map and stats helpers in utils.py (small made-up tables, no browser).

Run all tests from the project folder with:   python3 -m unittest discover tests
"""
import os
import sys
import unittest

import pandas as pd

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_FOLDER)

from utils import (HOSPITAL_COLOUR, SORT_OPTIONS, YOU_COLOUR, directions_link, distance_bands,  # noqa: E402
                   hospitals_within, map_points, markdown_safe, search_hospitals, session_requests,
                   sort_hospitals, top_counts)

PUNE = (18.5204, 73.8567)


def sample_hospitals():
    """Five made-up hospitals: three in Pune at different distances, one far away, one without a location."""
    return pd.DataFrame({
        "name": ["City Hospital", "apollo clinic", "Sahyadri Hospital", "Far Away Hospital", "No Map Hospital"],
        "state": ["Maharashtra", "Maharashtra", "Maharashtra", "Maharashtra", "Kerala"],
        "district": ["Pune", "Pune", "Pune", "Nagpur", "Ernakulam"],
        "pincode": ["411001", "411004", "411038", "440001", "682001"],
        "latitude": [18.5204, 18.5300, 18.5800, 21.1458, float("nan")],
        "longitude": [73.8567, 73.8567, 73.8567, 79.0882, float("nan")],
    })


class HospitalsWithinTest(unittest.TestCase):

    def test_keeps_only_hospitals_inside_the_radius(self):
        near = hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=5)
        self.assertEqual(sorted(near["name"]), ["City Hospital", "apollo clinic"])

    def test_bigger_radius_finds_more(self):
        near = hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=10)
        self.assertEqual(len(near), 3)

    def test_distance_column_is_added_and_rounded(self):
        near = hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=10)
        distances = dict(zip(near["name"], near["distance_km"]))
        self.assertEqual(distances["City Hospital"], 0.0)
        self.assertAlmostEqual(distances["apollo clinic"], 1.1, places=1)   # 0.0096 degrees north = about 1.1 km
        self.assertAlmostEqual(distances["Sahyadri Hospital"], 6.6, places=1)

    def test_hospitals_without_location_are_never_included(self):
        near = hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=5000)
        self.assertNotIn("No Map Hospital", list(near["name"]))
        self.assertEqual(len(near), 4)

    def test_nothing_nearby_gives_an_empty_table(self):
        near = hospitals_within(sample_hospitals(), 8.5, 77.0, radius_km=5)   # southern Kerala
        self.assertTrue(near.empty)
        self.assertIn("distance_km", near.columns)

    def test_original_table_is_not_changed(self):
        table = sample_hospitals()
        hospitals_within(table, PUNE[0], PUNE[1], radius_km=5)
        self.assertNotIn("distance_km", table.columns)


class SearchTest(unittest.TestCase):

    def test_name_search_ignores_upper_and_lower_case(self):
        found = search_hospitals(sample_hospitals(), name_text="APOLLO")
        self.assertEqual(list(found["name"]), ["apollo clinic"])

    def test_name_search_matches_part_of_the_name(self):
        found = search_hospitals(sample_hospitals(), name_text="hospital")
        self.assertEqual(len(found), 4)

    def test_pincode_search(self):
        found = search_hospitals(sample_hospitals(), pin_text="4110")
        self.assertEqual(len(found), 3)

    def test_name_and_pincode_together(self):
        found = search_hospitals(sample_hospitals(), name_text="city", pin_text="411001")
        self.assertEqual(list(found["name"]), ["City Hospital"])

    def test_empty_or_blank_search_keeps_everything(self):
        self.assertEqual(len(search_hospitals(sample_hospitals())), 5)
        self.assertEqual(len(search_hospitals(sample_hospitals(), "   ", "  ")), 5)

    def test_special_characters_are_plain_text_not_patterns(self):
        # "(" would break a regular expression; it must simply find nothing
        self.assertTrue(search_hospitals(sample_hospitals(), name_text="(").empty)

    def test_no_match_gives_an_empty_table(self):
        self.assertTrue(search_hospitals(sample_hospitals(), name_text="does not exist").empty)


class SortTest(unittest.TestCase):

    def nearby(self):
        return hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=10)

    def test_sort_by_distance(self):
        names = list(sort_hospitals(self.nearby(), SORT_OPTIONS[0])["name"])
        self.assertEqual(names, ["City Hospital", "apollo clinic", "Sahyadri Hospital"])

    def test_sort_by_name_ignores_case(self):
        names = list(sort_hospitals(self.nearby(), SORT_OPTIONS[1])["name"])
        self.assertEqual(names, ["apollo clinic", "City Hospital", "Sahyadri Hospital"])

    def test_equal_distances_are_ordered_by_name(self):
        table = pd.DataFrame({"name": ["B", "A", "C"], "distance_km": [1.0, 1.0, 0.5]})
        self.assertEqual(list(sort_hospitals(table)["name"]), ["C", "A", "B"])

    def test_sorting_an_empty_table(self):
        empty = self.nearby().iloc[0:0]
        self.assertTrue(sort_hospitals(empty, SORT_OPTIONS[0]).empty)
        self.assertTrue(sort_hospitals(empty, SORT_OPTIONS[1]).empty)


class MapAndLinkTest(unittest.TestCase):

    def test_map_points_add_the_user_last_in_blue(self):
        nearby = hospitals_within(sample_hospitals(), PUNE[0], PUNE[1], radius_km=10)
        points = map_points(nearby, 18.6, 73.9)
        self.assertEqual(len(points), 4)
        self.assertEqual(list(points["color"]), [HOSPITAL_COLOUR] * 3 + [YOU_COLOUR])
        self.assertEqual((points.iloc[-1]["latitude"], points.iloc[-1]["longitude"]), (18.6, 73.9))
        self.assertGreater(points.iloc[-1]["size"], points.iloc[0]["size"])   # "you" is the biggest dot

    def test_map_points_with_no_hospitals_still_show_the_user(self):
        points = map_points(sample_hospitals().iloc[0:0], 18.6, 73.9)
        self.assertEqual(list(points["color"]), [YOU_COLOUR])

    def test_directions_link(self):
        self.assertEqual(directions_link(18.5204, 73.8567),
                         "https://www.google.com/maps/dir/?api=1&destination=18.5204,73.8567")

    def test_markdown_safe(self):
        self.assertEqual(markdown_safe("Dr. `Rao` *Care* $5"), "Dr\\. \\`Rao\\` \\*Care\\* \\$5")
        self.assertEqual(markdown_safe("Plain Name"), "Plain Name")


class StatsTest(unittest.TestCase):

    def test_top_counts_per_state(self):
        counts = top_counts(sample_hospitals(), "state")
        self.assertEqual(counts.to_dict(), {"Maharashtra": 4, "Kerala": 1})
        self.assertEqual(counts.index[0], "Maharashtra")       # largest first
        self.assertEqual(counts.name, "Hospitals")

    def test_top_counts_limits_the_number_of_rows(self):
        counts = top_counts(sample_hospitals(), "district", top=2)
        self.assertEqual(len(counts), 2)
        self.assertEqual(counts["Pune"], 3)

    def test_top_counts_of_an_empty_table(self):
        self.assertEqual(len(top_counts(sample_hospitals().iloc[0:0], "state")), 0)

    def test_distance_bands(self):
        bands = distance_bands([0.0, 1.2, 5.0, 5.1, 12.0, 49.9], step_km=5, max_km=50)
        self.assertEqual(len(bands), 10)                       # 0-5, 5-10, ..., 45-50: all listed
        self.assertEqual(bands.index[0], "0-5 km")
        self.assertEqual(bands["0-5 km"], 3)                   # 0.0 and 5.0 are included in the first band
        self.assertEqual(bands["5-10 km"], 1)
        self.assertEqual(bands["10-15 km"], 1)
        self.assertEqual(bands["45-50 km"], 1)
        self.assertEqual(bands["20-25 km"], 0)                 # empty bands show 0
        self.assertEqual(bands.sum(), 6)

    def test_distance_bands_with_no_distances(self):
        bands = distance_bands([], step_km=5, max_km=20)
        self.assertEqual(list(bands.index), ["0-5 km", "5-10 km", "10-15 km", "15-20 km"])
        self.assertEqual(bands.sum(), 0)

    def test_session_requests_only_this_session(self):
        requests = pd.DataFrame({
            "request_id": ["REQ-0001", "REQ-0002", "REQ-0003"], "time": ["t1", "t2", "t3"],
            "name": ["A", "B", "C"], "phone": ["9000000001", "9000000002", "9000000003"],
            "emergency_type": ["Burns", "Stroke", "Other"], "ambulance_type": ["Basic"] * 3,
            "ambulance_id": ["AMB-1", "AMB-2", "AMB-3"], "distance_km": [1.0, 2.0, 3.0],
            "estimated_minutes": [2, 3, 5],
        })
        mine = session_requests(requests, ["REQ-0002", "REQ-0003"])
        self.assertEqual(list(mine["request_id"]), ["REQ-0002", "REQ-0003"])
        self.assertNotIn("name", mine.columns)                 # personal details are not shown
        self.assertNotIn("phone", mine.columns)

    def test_session_requests_when_there_are_none(self):
        self.assertTrue(session_requests(pd.DataFrame(), ["REQ-0001"]).empty)
        self.assertTrue(session_requests(pd.DataFrame({"request_id": ["REQ-0001"]}), []).empty)


if __name__ == "__main__":
    unittest.main()
