"""app.py - MedEm user interface (Streamlit).  Run with:  streamlit run app.py"""
import pandas as pd
import streamlit as st

from generate_ambulances import create_ambulance_file
from utils import (AMBULANCE_FILE, AVERAGE_SPEED_KMPH, MAX_AMBULANCE_KM, SORT_OPTIONS, current_time,
                   directions_link, distance_bands, district_centre, hospitals_within, inside_india,
                   is_valid_phone, load_ambulances, load_hospitals, load_requests, map_points,
                   mark_ambulance_busy, markdown_safe, nearest_ambulance, new_request_id,
                   read_browser_location, save_request, search_hospitals, session_requests,
                   sort_hospitals, top_counts)

# Custom Components v2 let a few lines of JavaScript talk to Python ("📍 Use my location").
# Older Streamlit versions don't have them; then the button is simply not shown.
try:
    from streamlit.components.v2 import component as make_component
except ImportError:
    make_component = None

st.set_page_config(page_title="MedEm", page_icon="🚑")

PAGES = ["Home", "Find Hospitals", "Request Ambulance", "Stats"]
CARDS_PER_PAGE = 10                 # hospital cards shown at first, and added by "Show more"
STATS_RADIUS_KM = 50                # the Stats page looks at hospitals within this distance

# General first-aid tips (no medicines or doses), shown on Home and in the sidebar
FIRST_AID_TIPS = [
    "**Stay calm** and check that the place is safe for you and the person.",
    "**Check breathing.** If the person is not breathing normally, tell the 112/108 call-taker: they can guide you.",
    "**Bleeding:** press firmly on the wound with a clean cloth and keep pressing.",
    "**Don't move** someone who may have a head, neck or back (spine) injury, unless they are in danger.",
    "**Keep the person warm** and comfortable, loosen tight clothing and stay with them.",
]
AMBULANCE_TYPES = ["Basic", "Advanced", "Patient Transport"]
EMERGENCY_TYPES = ["Accident / Injury", "Heart problem / Chest pain", "Breathing difficulty",
                   "Pregnancy / Delivery", "Stroke", "Burns", "Poisoning", "Other"]
DEMO_WARNING = "Demo only. No ambulance is dispatched. In a real emergency call 112 or 108."
DEMO_NOTE = ("Demo only — no ambulance is dispatched. In an emergency call 112 or 108. "
             "Requests are kept only until the page is reloaded.")

# Nicer column names for tables on screen
SHOW_NAMES = {"name": "Hospital", "distance_km": "Distance (km)", "address": "Address",
              "district": "District", "state": "State", "pincode": "Pincode",
              "category": "Category", "care_type": "Care type", "telephone": "Telephone"}
REQUEST_NAMES = {"request_id": "Request", "time": "Time", "emergency_type": "Emergency",
                 "ambulance_type": "Ambulance type", "ambulance_id": "Ambulance",
                 "distance_km": "Distance (km)", "estimated_minutes": "Minutes"}

# Load the hospital data (cached) and make sure sample ambulances exist
hospitals, report = load_hospitals()
if not AMBULANCE_FILE.exists():     # e.g. a fresh server: build the sample ambulances
    create_ambulance_file()


# ---------- Small helpers used by several pages ----------
def go_to(page_name):
    """Button callback: change the page by changing the value stored for the sidebar radio."""
    st.session_state["page"] = page_name


def pick_state_district(prefix):
    """Two linked dropdowns side by side: the district list depends on the chosen state."""
    states = sorted(hospitals["state"].unique())
    start = states.index("Maharashtra") if "Maharashtra" in states else 0
    col1, col2 = st.columns(2)
    state = col1.selectbox("State", states, index=start, key=prefix + "_state")
    districts = sorted(hospitals.loc[hospitals["state"] == state, "district"].unique())
    district = col2.selectbox("District", districts, key=prefix + "_district_" + state)
    return state, district


# ---------- "📍 Use my location" ----------
# Python cannot ask the browser where it is, so a small JavaScript component does it:
#   1. The user clicks the button. The browser asks "Allow location?" (only the first time).
#   2. JavaScript calls navigator.geolocation.getCurrentPosition(...).
#   3. setTriggerValue("result", {...}) sends the answer to Python, and Streamlit reruns the script.
#   4. Python checks the answer with read_browser_location() (utils.py) and keeps a good location in
#      st.session_state["my_location"], so it stays when the user switches pages.
LOCATE_HTML = '<button type="button">📍 Use my location</button> <span class="status"></span>'

LOCATE_CSS = """
button {
    font: inherit; padding: 0.3rem 0.8rem; cursor: pointer; border-radius: 0.5rem;
    color: var(--st-text-color); background: var(--st-background-color);
    border: 1px solid var(--st-border-color, #d5dae5);
}
button:hover { border-color: var(--st-primary-color); color: var(--st-primary-color); }
button:disabled { opacity: 0.6; cursor: wait; }
.status { font-size: 0.875rem; opacity: 0.7; margin-left: 0.5rem; }
"""

LOCATE_JS = """
export default function (component) {
    const { parentElement, setTriggerValue } = component;
    const button = parentElement.querySelector("button");
    const status = parentElement.querySelector(".status");

    // Send one answer back to Python and make the button usable again
    function sendToPython(answer) {
        button.disabled = false;
        status.textContent = "";
        setTriggerValue("result", answer);
    }

    button.onclick = () => {
        if (!("geolocation" in navigator)) {            // very old browser: no location support
            sendToPython({ error: "unsupported" });
            return;
        }
        button.disabled = true;
        status.textContent = "Finding your location...";
        navigator.geolocation.getCurrentPosition(
            (position) => sendToPython({               // success
                lat: position.coords.latitude,
                lon: position.coords.longitude,
                accuracy: position.coords.accuracy,     // in metres
            }),
            (error) => sendToPython({ error: error.code }),  // 1 = blocked, 2 = unavailable, 3 = timeout
            { timeout: 10000, maximumAge: 60000 }       // wait at most 10 s; a 1-minute-old fix is fine
        );
    };
}
"""

if make_component is not None:
    locate_button = make_component("medem_locate", html=LOCATE_HTML, css=LOCATE_CSS, js=LOCATE_JS)


def forget_my_location():
    """'Change location' button: go back to the district centre or typed coordinates."""
    st.session_state.pop("my_location", None)
    st.session_state.pop("location_message", None)


def use_my_location(prefix):
    """Show '📍 Use my location'. Return (lat, lon) if the browser gave a usable location, else None."""
    if make_component is None:
        st.caption("📍 Automatic location needs a newer Streamlit version. "
                   "Choose your district, or type your latitude/longitude under 'More options'.")
        return None

    answer = locate_button(key=prefix + "_locate", on_result_change=lambda: None)
    if answer.result is not None:                       # only set in the rerun right after a click
        location, message = read_browser_location(answer.result)
        st.session_state["location_message"] = message
        if location is not None:
            st.session_state["my_location"] = location

    if st.session_state.get("location_message"):
        st.warning(st.session_state["location_message"])

    location = st.session_state.get("my_location")
    if location is None:
        return None
    lat, lon, accuracy = location
    text = "Using your location: {:.5f}, {:.5f}".format(lat, lon)
    if accuracy is not None:
        text += " (accurate to about {:,.0f} m)".format(accuracy)
    col1, col2 = st.columns([3, 1], vertical_alignment="center")
    col1.success(text, icon="📍")
    col2.button("Change location", on_click=forget_my_location, key=prefix + "_change_location")
    return lat, lon


def choose_location(centre, district, prefix):
    """Return (lat, lon) from the typed values or the district centre. Return None if neither exists."""
    if centre is None:
        st.info("This district has no usable hospital location, so there is no default centre. "
                "Type your own latitude and longitude.")
        manual = True
    else:
        manual = st.checkbox("Type my own latitude/longitude (default: district centre)",
                             key=prefix + "_manual_" + district)
    if not manual:
        return centre

    # Pre-fill with the district centre when we have one
    start_lat = round(centre[0], 5) if centre else None
    start_lon = round(centre[1], 5) if centre else None
    col1, col2 = st.columns(2)
    lat = col1.number_input("Latitude", value=start_lat, min_value=-90.0, max_value=90.0,
                            format="%.5f", placeholder="e.g. 19.07600", key=prefix + "_lat_" + district)
    lon = col2.number_input("Longitude", value=start_lon, min_value=-180.0, max_value=180.0,
                            format="%.5f", placeholder="e.g. 72.87700", key=prefix + "_lon_" + district)
    if lat is None or lon is None:
        if centre:
            st.info("Enter both values. Using the district centre for now.")
        return centre
    if not inside_india(lat, lon):
        st.error("These coordinates are outside India. Using the district centre instead." if centre
                 else "These coordinates are outside India. Please check them.")
        return centre
    return lat, lon


def show_table(table, file_name):
    """Show a dataframe and a CSV download button."""
    table = table.rename(columns=SHOW_NAMES)
    st.dataframe(table, hide_index=True)
    download_csv(table, file_name)


def download_csv(table, file_name):
    """A button that downloads the table as a CSV file (made in the browser, nothing is uploaded)."""
    table = table.rename(columns=SHOW_NAMES)
    st.download_button("Download as CSV", table.to_csv(index=False).encode("utf-8"),
                       file_name=file_name, mime="text/csv", key="download_" + file_name)


def show_hospital_card(hospital):
    """One hospital in a bordered box: name, distance, address, type/phone when known, directions link."""
    with st.container(border=True):
        # markdown_safe() stops characters such as * or ` in hospital names from changing the formatting
        st.markdown("**🏥 {}**".format(markdown_safe(hospital["name"])))
        st.markdown("📍 **{:.1f} km** away (straight-line) · {}, {}".format(
            hospital["distance_km"], markdown_safe(hospital["address"]), markdown_safe(hospital["district"])))
        # Type and phone are shown only when the data has them (most hospitals have neither)
        details = []
        if hospital["category"] != "Not available":
            details.append("🏷️ " + markdown_safe(hospital["category"].replace("/ ", "/")))
        if hospital["telephone"] != "Not available":
            details.append("📞 " + markdown_safe(hospital["telephone"]))   # plain text, not a call link
        if details:
            st.markdown("  ·  ".join(details))
        st.markdown("[🧭 Open in Google Maps]({})".format(directions_link(hospital["latitude"], hospital["longitude"])))


def show_more_cards():
    """'Show more' button callback: show CARDS_PER_PAGE more hospital cards."""
    st.session_state["find_shown"] += CARDS_PER_PAGE


def show_cards(table, filters):
    """Show the first cards, and more each time 'Show more' is clicked."""
    # Start again at 10 cards whenever the location or a filter changes
    if st.session_state.get("find_filters") != filters:
        st.session_state["find_filters"] = filters
        st.session_state["find_shown"] = CARDS_PER_PAGE
    shown = st.session_state["find_shown"]
    for _, hospital in table.head(shown).iterrows():
        show_hospital_card(hospital)
    if len(table) > shown:
        st.button("Show more ({} of {} shown)".format(shown, len(table)), on_click=show_more_cards)


def show_call_buttons(area):
    """Two big buttons with tel: links: they start a call on a phone (on a computer they do nothing harmful)."""
    col1, col2 = area.columns(2)
    col1.link_button("📞 Call 112", "tel:112", type="primary", width="stretch")
    col2.link_button("🚑 Call 108", "tel:108", type="primary", width="stretch")


def show_first_aid():
    """General first-aid tips (no medicines), always ending with the reminder to call for help."""
    with st.expander("🩹 Basic first aid while waiting"):
        st.markdown("\n".join("- " + tip for tip in FIRST_AID_TIPS))
        st.markdown("**This is not medical advice. Always call 112/108 in an emergency.**")


# ---------- Page 1: Home ----------
def show_home():
    st.title("🚑 MedEm")
    st.header("Emergency? Call now")
    show_call_buttons(st)
    st.caption("102 (mothers and children): [Call 102](tel:102). "
               "MedEm is a student project and does not replace the official emergency services.")
    show_first_aid()

    st.subheader("What do you need?")
    col1, col2 = st.columns(2)
    col1.button("🏥 Find Hospital", on_click=go_to, args=("Find Hospitals",), type="primary", width="stretch")
    col2.button("🚑 Request Ambulance", on_click=go_to, args=("Request Ambulance",), type="primary", width="stretch")

    col1, col2, col3 = st.columns(3)
    col1.metric("Hospitals", "{:,}".format(len(hospitals)))
    col2.metric("Districts", hospitals.groupby(["state", "district"]).ngroups)
    ambulances = load_ambulances()
    col3.metric("Sample ambulances free", int((ambulances["status"] == "Available").sum()))

    st.text("Hospital data: National Hospital Directory (data.gov.in).\n"
            "Ambulance data: Sample data made up for this demo.")
    with st.expander("How was the hospital data cleaned?"):
        steps = pd.DataFrame({"Step": list(report.keys()), "Rows": list(report.values())})
        st.table(steps)
        st.caption("A hospital with a bad coordinate is not deleted. Only its location is treated as missing.")


# ---------- Page 2: Find Hospitals ----------
def show_find_hospitals():
    st.header("Find Hospitals")
    state, district = pick_state_district("find")
    my_location = use_my_location("find")
    in_district = hospitals[(hospitals["state"] == state) & (hospitals["district"] == district)]
    centre = district_centre(hospitals, state, district)
    st.caption("{} hospitals listed in {} ({} with a usable location). "
               "Distances are straight-line, not road distances.".format(
                   len(in_district), district, int(in_district["latitude"].notna().sum())))

    # Filters people change often are always visible
    col1, col2, col3 = st.columns(3)
    radius = col1.slider("Radius (km)", min_value=5, max_value=100, value=20, step=5, key="find_radius")
    name_text = col2.text_input("Hospital name contains", key="find_name")
    sort_by = col3.selectbox("Sort by", SORT_OPTIONS, key="find_sort")

    # Less common options (open by default only if we have no location at all)
    with st.expander("More options", expanded=(centre is None and my_location is None)):
        pin_text = st.text_input("Pincode contains", key="find_pin")
        if my_location is None:
            location = choose_location(centre, district, "find")
        else:
            location = my_location          # the detected location wins over the district centre

    columns = ["name", "address", "district", "state", "pincode", "category", "care_type", "telephone"]

    if location is None:
        # No coordinates anywhere in this district: show a simple list
        st.warning("Location not available, so distance and map can't be shown. "
                   "Click '📍 Use my location', or open 'More options' to type your latitude and longitude.")
        found = search_hospitals(in_district, name_text, pin_text).sort_values("name", kind="stable")
        if found.empty:
            st.info("No hospitals match your search.")
        else:
            st.write("{} hospitals found".format(len(found)))
            show_table(found[columns], "hospitals_list.csv")
        return

    # One filtered table feeds the count, the map, the cards and the download, so they always agree
    nearby = hospitals_within(hospitals, location[0], location[1], radius)
    nearby = sort_hospitals(search_hospitals(nearby, name_text, pin_text), sort_by)

    st.subheader("Nearest hospitals")
    if nearby.empty:
        st.info("No hospitals match. Try a bigger radius.")
    else:
        st.caption("{} hospitals within {} km of {:.4f}, {:.4f}".format(
            len(nearby), radius, location[0], location[1]))
        st.map(map_points(nearby, location[0], location[1]), color="color", size="size")
        st.caption("🔴 Hospitals  ·  🔵 Your location")
        show_cards(nearby, filters=(location, radius, name_text, pin_text, sort_by))
        download_csv(nearby[["name", "distance_km"] + columns[1:]], "nearby_hospitals.csv")

    # Hospitals of this district that have no usable coordinates are still listed
    no_location = search_hospitals(in_district[in_district["latitude"].isna()], name_text, pin_text)
    if len(no_location) > 0:
        with st.expander("{} hospitals in {} without a map location".format(len(no_location), district)):
            st.caption("Location not available, so distance and map can't be shown.")
            st.dataframe(no_location[columns].rename(columns=SHOW_NAMES), hide_index=True)


# ---------- Page 3: Request Ambulance ----------
def show_request():
    st.header("Request Ambulance")
    st.warning(DEMO_WARNING)
    st.caption("Ambulances are Sample data. Distance is straight-line; "
               "the time assumes {} km/h.".format(AVERAGE_SPEED_KMPH))

    state, district = pick_state_district("req")
    my_location = use_my_location("req")
    centre = district_centre(hospitals, state, district)
    with st.expander("More options", expanded=(centre is None and my_location is None)):
        if my_location is None:
            location = choose_location(centre, district, "req")
        else:
            location = my_location          # the detected location wins over the district centre
        place = st.text_input("Landmark (optional)", key="req_place")

    if location is None:
        st.error("No map location for {}. Click '📍 Use my location', or open 'More options' and type "
                 "your latitude and longitude. In an emergency call 112 or 108 now.".format(district))
        return
    lat, lon = location

    with st.form("request_form"):
        col1, col2 = st.columns(2)
        name = col1.text_input("Name")
        phone = col2.text_input("Phone (10 digits)")
        amb_type = st.radio("Ambulance", AMBULANCE_TYPES, horizontal=True)
        col3, col4 = st.columns(2)
        emergency = col3.selectbox("Emergency", EMERGENCY_TYPES)
        critical = col4.checkbox("Critical case")
        submitted = st.form_submit_button("Request ambulance", type="primary")

    if not submitted:
        return

    # Validate the input (all problems are shown together in one box)
    errors = []
    if len(name.strip()) < 2:
        errors.append("Enter your name.")
    if not is_valid_phone(phone):
        errors.append("Enter a valid 10-digit Indian mobile number (starts with 6, 7, 8 or 9).")
    if errors:
        st.error("Please fix this:\n\n" + "\n".join("- " + message for message in errors))
        return

    # Find the nearest available ambulance of the chosen type
    ambulance, distance = nearest_ambulance(load_ambulances(), amb_type, lat, lon)
    if ambulance is None:
        st.error("No {} sample ambulance is available within {} km. "
                 "In a real emergency call 112 or 108.".format(amb_type, MAX_AMBULANCE_KM))
        return

    minutes = max(1, round(distance / AVERAGE_SPEED_KMPH * 60))
    request_id = new_request_id()
    save_request({
        "request_id": request_id, "time": current_time(), "name": name.strip(),
        "phone": phone.strip(), "state": state, "district": district,
        "location": place.strip() if place.strip() else "Not given",
        "latitude": round(lat, 5), "longitude": round(lon, 5), "ambulance_type": amb_type,
        "emergency_type": emergency, "critical": critical, "ambulance_id": ambulance["id"],
        "distance_km": round(distance, 1), "estimated_minutes": minutes,
    })
    mark_ambulance_busy(ambulance["id"])
    # Remember the requests made in this browser session; the Stats page shows only these
    st.session_state.setdefault("my_requests", []).append(request_id)

    # One clear result box
    result = ("**Ambulance {} assigned** ({})\n\n"
              "Distance: {:.1f} km (straight-line) | Estimated time: {} min | Request saved\n\n"
              "Demo only: no ambulance is dispatched.").format(ambulance["id"], amb_type, distance, minutes)
    if critical:
        result += "\n\n**CRITICAL CASE: do not wait. Call 112 or 108 now.**"
    st.success(result)


# ---------- Page 4: Stats ----------
def show_stats():
    st.header("Stats")
    tab1, tab2, tab3, tab4 = st.tabs(["Hospitals", "Distances", "Ambulances", "Requests"])

    with tab1:
        st.subheader("Hospitals per state (top 10)")
        st.bar_chart(top_counts(hospitals, "state"), horizontal=True, sort=False)   # sort=False: largest on top
        states = sorted(hospitals["state"].unique())
        state = st.selectbox("State", states, key="stats_chart_state",
                             index=states.index("Maharashtra") if "Maharashtra" in states else 0)
        st.subheader("Hospitals per district in {} (top 10)".format(state))
        st.bar_chart(top_counts(hospitals[hospitals["state"] == state], "district"), horizontal=True, sort=False)
        st.caption("Counts include hospitals without a map location.")

    with tab2:
        st.subheader("How far away are the hospitals?")
        st.caption("From your detected location, or else from the centre of the district you choose.")
        state, district = pick_state_district("stats")
        my_location = use_my_location("stats")
        location = my_location if my_location is not None else district_centre(hospitals, state, district)
        if location is None:
            st.info("This district has no hospital with a map location. "
                    "Click '📍 Use my location' or choose another district.")
        else:
            near = hospitals_within(hospitals, location[0], location[1], STATS_RADIUS_KM)
            col1, col2, col3 = st.columns(3)
            col1.metric("Hospitals within {} km".format(STATS_RADIUS_KM), "{:,}".format(len(near)))
            col2.metric("Within 5 km", "{:,}".format(int((near["distance_km"] <= 5).sum())))
            col3.metric("Nearest", "{:.1f} km".format(near["distance_km"].min()) if len(near) else "None")
            st.bar_chart(distance_bands(near["distance_km"], step_km=5, max_km=STATS_RADIUS_KM), sort=False)
            st.caption("Hospitals with a known location, counted in 5 km bands of straight-line distance "
                       "from {:.4f}, {:.4f}.".format(location[0], location[1]))

    with tab3:
        st.subheader("Sample ambulances by type and status")
        ambulances = load_ambulances()
        st.bar_chart(pd.crosstab(ambulances["type"], ambulances["status"]))
        st.caption("Sample data.")

    with tab4:
        st.subheader("Ambulance requests made this session")
        mine = session_requests(load_requests(), st.session_state.get("my_requests", []))
        st.metric("Requests this session", len(mine))
        if mine.empty:
            st.info("No requests yet. Make one on the Request Ambulance page and it will appear here.")
        else:
            st.dataframe(mine.rename(columns=REQUEST_NAMES), hide_index=True)
            st.bar_chart(mine["emergency_type"].value_counts().rename_axis("Emergency").rename("Requests"))


# ---------- Sidebar: emergency buttons and navigation ----------
st.sidebar.title("MedEm")
show_call_buttons(st.sidebar)
st.sidebar.caption(DEMO_NOTE)
page = st.sidebar.radio("Go to", PAGES, key="page")      # the key lets the Home buttons change the page

# Reset button: rebuilds the sample ambulances (same seed, so everything is Available/Busy as at the start)
if st.sidebar.button("Reset sample ambulances"):
    create_ambulance_file()
    st.sidebar.success("Sample ambulances were reset.")
with st.sidebar:
    show_first_aid()

if page == "Home":
    show_home()
elif page == "Find Hospitals":
    show_find_hospitals()
elif page == "Request Ambulance":
    show_request()
else:
    show_stats()
