"""Tests for the pages of app.py, using Streamlit's built-in AppTest (no browser needed).

The app runs on a temporary COPY of the project, so the real data/ folder is never changed
and no files are left behind.   Run all tests with:   python3 -m unittest discover tests

The browser's location cannot be clicked in AppTest, so these tests put a detected location
straight into st.session_state["my_location"], which is where app.py keeps it after the click.
"""
import os
import shutil
import sys
import tempfile
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES_TO_COPY = ["app.py", "utils.py", "generate_ambulances.py",
                 os.path.join("data", "hospitals.csv"), os.path.join("data", "ambulances.csv")]
PUNE = (18.5204, 73.8567, 25.0)   # a "detected" location: latitude, longitude, accuracy in metres
CARDS = 10                        # hospital cards shown before "Show more"

try:
    import streamlit.components.v2  # noqa: F401
    HAS_LOCATION_BUTTON = True
except ImportError:                  # older Streamlit: app.py hides '📍 Use my location'
    HAS_LOCATION_BUTTON = False
NEEDS_BUTTON = unittest.skipUnless(HAS_LOCATION_BUTTON, "this Streamlit version has no Custom Components v2")


class AppPagesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = cls.temp.name
        for name in FILES_TO_COPY:
            target = os.path.join(cls.folder, name)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy(os.path.join(PROJECT_FOLDER, name), target)
        cls.request_file = os.path.join(cls.folder, "data", "requests.csv")
        # The app must import utils.py from the copy, not from the real project folder
        cls.forget_project_modules()
        sys.path.insert(0, cls.folder)

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(cls.folder)
        cls.forget_project_modules()
        cls.temp.cleanup()

    @staticmethod
    def forget_project_modules():
        for module in ["utils", "generate_ambulances"]:
            sys.modules.pop(module, None)

    def setUp(self):
        if os.path.exists(self.request_file):     # every test starts without saved requests
            os.remove(self.request_file)

    # ---------- small helpers ----------
    def open_page(self, page, my_location=None, message=None):
        at = AppTest.from_file(os.path.join(self.folder, "app.py"), default_timeout=120)
        if my_location is not None:
            at.session_state["my_location"] = my_location
        if message is not None:
            at.session_state["location_message"] = message
        at.run()
        if page != "Home":
            at.sidebar.radio[0].set_value(page).run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        return at

    def card_count(self, at):
        return len([m for m in at.markdown if "Open in Google Maps" in m.value])

    def card_names(self, at):
        return [m.value for m in at.markdown if m.value.startswith("**🏥 ")]

    def nearest_count(self, at):
        """The number at the start of the caption "N hospitals within R km of ..." """
        return int(self.nearest_caption(at).split()[0])

    def map_count(self, at):
        return len(at.get("deck_gl_json_chart"))

    def chart_count(self, at):
        return len(at.get("arrow_vega_lite_chart")) + len(at.get("vega_lite_chart"))

    def link_buttons(self, at):
        return [(b.proto.label, b.proto.url) for b in at.get("link_button")]

    def nearest_caption(self, at):
        return " ".join(c.value for c in at.caption if "hospitals within" in c.value)

    def default_district(self, at, prefix):
        return at.selectbox(key=prefix + "_district_Maharashtra").value

    def fill_request_form(self, at):
        [name] = [t for t in at.text_input if t.label == "Name"]
        [phone] = [t for t in at.text_input if t.label == "Phone (10 digits)"]
        name.set_value("Test User")
        phone.set_value("9876543210")
        [submit] = [b for b in at.button if b.label == "Request ambulance"]
        submit.click().run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])

    # ---------- tests ----------
    def test_home_page_and_sidebar_note(self):
        at = self.open_page("Home")
        self.assertIn("🚑 MedEm", [t.value for t in at.title])
        self.assertTrue(any(c.value.endswith("Requests are kept only until the page is reloaded.")
                            for c in at.sidebar.caption))

    def test_find_uses_district_centre_without_detection(self):
        at = self.open_page("Find Hospitals")
        self.assertEqual(self.card_count(at), CARDS)
        self.assertNotIn("Using your location", " ".join(s.value for s in at.success))

    @NEEDS_BUTTON
    def test_find_uses_detected_location(self):
        at = self.open_page("Find Hospitals", my_location=PUNE)
        self.assertIn("Using your location: 18.52040, 73.85670 (accurate to about 25 m)",
                      [s.value for s in at.success])
        self.assertIn("of 18.5204, 73.8567", self.nearest_caption(at))
        self.assertEqual(self.card_count(at), CARDS)
        # The manual latitude/longitude checkbox is not needed while a detected location is used
        self.assertEqual(len(at.checkbox), 0)

    @NEEDS_BUTTON
    def test_change_location_goes_back_to_district_centre(self):
        at = self.open_page("Find Hospitals", my_location=PUNE)
        [change] = [b for b in at.button if b.label == "Change location"]
        change.click().run()
        self.assertNotIn("my_location", at.session_state)
        self.assertNotIn("of 18.5204, 73.8567", self.nearest_caption(at))
        self.assertEqual(self.card_count(at), CARDS)
        self.assertEqual(len(at.checkbox), 1)      # manual input is offered again

    @NEEDS_BUTTON
    def test_error_message_is_shown_and_fallback_still_works(self):
        at = self.open_page("Find Hospitals", message="You blocked location access. Test.")
        self.assertIn("You blocked location access. Test.", [w.value for w in at.warning])
        self.assertEqual(self.card_count(at), CARDS)   # district centre is used instead

    def test_manual_coordinates_fallback(self):
        at = self.open_page("Find Hospitals")
        district = self.default_district(at, "find")
        at.checkbox(key="find_manual_" + district).check().run()
        at.number_input(key="find_lat_" + district).set_value(18.5204).run()
        at.number_input(key="find_lon_" + district).set_value(73.8567).run()
        self.assertIn("of 18.5204, 73.8567", self.nearest_caption(at))

    def test_manual_coordinates_outside_india_are_refused(self):
        at = self.open_page("Find Hospitals")
        district = self.default_district(at, "find")
        at.checkbox(key="find_manual_" + district).check().run()
        at.number_input(key="find_lat_" + district).set_value(51.5).run()
        at.number_input(key="find_lon_" + district).set_value(-0.12).run()
        self.assertTrue(any("outside India" in e.value for e in at.error))
        self.assertEqual(self.card_count(at), CARDS)   # district centre is used instead

    def test_district_without_any_location(self):
        at = self.open_page("Find Hospitals")
        at.selectbox(key="find_state").set_value("Uttar Pradesh").run()
        self.assertTrue(any("Location not available" in w.value for w in at.warning))
        self.assertEqual(self.card_count(at), 0)

    @NEEDS_BUTTON
    def test_request_with_detected_location(self):
        at = self.open_page("Request Ambulance", my_location=PUNE)
        self.fill_request_form(at)
        self.assertTrue(any("assigned" in s.value for s in at.success))
        saved = pd.read_csv(self.request_file)
        self.assertEqual(len(saved), 1)
        self.assertAlmostEqual(saved.loc[0, "latitude"], 18.5204)
        self.assertAlmostEqual(saved.loc[0, "longitude"], 73.8567)

    def test_request_with_district_centre(self):
        at = self.open_page("Request Ambulance")
        self.fill_request_form(at)
        self.assertTrue(any("assigned" in s.value for s in at.success))
        saved = pd.read_csv(self.request_file)
        self.assertEqual(len(saved), 1)
        self.assertNotAlmostEqual(saved.loc[0, "latitude"], 18.5204)

    def test_request_form_checks_name_and_phone(self):
        at = self.open_page("Request Ambulance")
        [submit] = [b for b in at.button if b.label == "Request ambulance"]
        submit.click().run()
        self.assertTrue(any("Please fix this" in e.value for e in at.error))
        self.assertFalse(os.path.exists(self.request_file))

    # ---------- new features: quick actions, filters, cards, map, Stats ----------
    def test_call_buttons_and_first_aid_on_home_and_sidebar(self):
        at = self.open_page("Home")
        calls = [("📞 Call 112", "tel:112"), ("🚑 Call 108", "tel:108")]
        self.assertEqual(self.link_buttons(at), calls * 2)          # once in the sidebar, once on Home
        first_aid = [e for e in at.expander if e.label == "🩹 Basic first aid while waiting"]
        self.assertEqual(len(first_aid), 2)
        text = " ".join(m.value for m in first_aid[0].markdown)
        self.assertIn("This is not medical advice. Always call 112/108 in an emergency.", text)

    def test_filters_update_count_map_and_cards_together(self):
        at = self.open_page("Find Hospitals")         # district centre: works without the location button
        at.slider(key="find_radius").set_value(100).run()
        wide = self.nearest_count(at)
        self.assertEqual(self.map_count(at), 1)
        at.slider(key="find_radius").set_value(10).run()
        narrow = self.nearest_count(at)
        self.assertLess(narrow, wide)
        self.assertEqual(self.card_count(at), min(CARDS, narrow))
        self.assertTrue(all(float(c.split("**")[1].split()[0]) <= 10 for c in
                            [m.value for m in at.markdown if m.value.startswith("📍 **")]))

    def test_no_match_message(self):
        at = self.open_page("Find Hospitals")         # district centre: works without the location button
        at.slider(key="find_radius").set_value(100).run()
        at.text_input(key="find_name").set_value("no hospital has this name").run()
        self.assertIn("No hospitals match. Try a bigger radius.", [i.value for i in at.info])
        self.assertEqual(self.card_count(at), 0)
        self.assertEqual(self.map_count(at), 0)

    def test_sort_by_name(self):
        at = self.open_page("Find Hospitals")         # district centre: works without the location button
        at.slider(key="find_radius").set_value(100).run()
        at.selectbox(key="find_sort").set_value("Name (A-Z)").run()
        names = [n.lower() for n in self.card_names(at)]
        self.assertEqual(len(names), CARDS)
        self.assertEqual(names, sorted(names))

    def test_show_more_and_reset_when_filters_change(self):
        at = self.open_page("Find Hospitals")         # district centre: works without the location button
        at.slider(key="find_radius").set_value(100).run()
        [more] = [b for b in at.button if b.label.startswith("Show more")]
        more.click().run()
        self.assertEqual(self.card_count(at), 2 * CARDS)
        at.slider(key="find_radius").set_value(95).run()
        self.assertEqual(self.card_count(at), CARDS)

    def test_stats_page(self):
        at = self.open_page("Stats")
        self.assertEqual(at.header[0].value, "Stats")
        self.assertEqual([t.label for t in at.tabs], ["Hospitals", "Distances", "Ambulances", "Requests"])
        self.assertEqual(self.chart_count(at), 4)   # state, district, distances, ambulances (no requests yet)
        labels = [m.label for m in at.metric]
        self.assertIn("Hospitals within 50 km", labels)
        self.assertIn("Requests this session", labels)
        self.assertTrue(any("No requests yet" in i.value for i in at.info))

    def test_request_appears_in_stats_for_this_session(self):
        at = self.open_page("Request Ambulance")
        self.fill_request_form(at)
        at.sidebar.radio[0].set_value("Stats").run()
        [count] = [m for m in at.metric if m.label == "Requests this session"]
        self.assertEqual(count.value, "1")
        [table] = at.dataframe
        self.assertNotIn("Phone", list(table.value.columns))
        self.assertEqual(self.chart_count(at), 5)   # 4 charts + the requests-by-emergency chart



if __name__ == "__main__":
    unittest.main()
