# MedEm: A Streamlit Application to Find Nearby Hospitals and Request an Ambulance in India

**Course:** MCA - Python Programming (ESE II)
**Student:** _<your name, roll number>_
**Date:** _<date>_

---

## 1. Introduction

In an emergency, people need two things quickly: which hospitals are close, and how to get an ambulance.
India publishes a National Hospital Directory on data.gov.in, but it is a large raw CSV file
(30,273 rows, 48 columns) with many blank, "0" and wrong values. **MedEm** cleans this data with pandas
and presents it in a simple Streamlit web app where a user can search hospitals by state and district,
see the three nearest ones as cards with a directions link, view them on a map, and place a *demo* ambulance request.

MedEm is a learning project. No ambulance is dispatched, and the ambulance data is sample data generated
by a script. The app always tells the user to call **112** or **108** in a real emergency.

## 2. Objectives

1. Load and clean a real public dataset with pandas, and report what was removed and why.
2. Find hospitals near a point using the haversine (straight-line) distance formula.
3. Handle missing data honestly: show "Not available" instead of inventing values.
4. Simulate ambulance requests: validate input, pick the nearest available sample ambulance,
   estimate the time, save the request and mark the ambulance busy.
5. Show simple charts (dashboard) and build everything with plain Python, Streamlit and CSV files only.
6. Keep the interface simple: the main action on each page is visible first and optional settings are tucked away.

## 3. Design

### 3.1 Files

| File | Role |
|---|---|
| `app.py` | User interface: sidebar navigation and four pages |
| `utils.py` | Data loading and cleaning, haversine distance, checking the browser location, nearest ambulance, saving requests |
| `generate_ambulances.py` | Creates `data/ambulances.csv` (sample data, fixed seed 42) |
| `data/hospitals.csv` | National Hospital Directory (input) |
| `data/ambulances.csv`, `data/requests.csv` | Changing data written by the app |
| `tests/` | Automatic tests (`unittest` and Streamlit's `AppTest`) |
| `index.html`, `.streamlit/config.toml` | Start the app in the browser (stlite); the red/white theme for both versions |

### 3.2 Data cleaning (`clean_hospitals`)

| Step | Rows |
|---|---|
| Rows in original file | 30,273 |
| Removed: blank hospital name or district | 1 |
| Removed: duplicate rows (same name, address, district, pincode) | 165 |
| **Hospitals kept** | **30,107** |
| Coordinates blank | 12,020 |
| Coordinates "NA" or "Error" (unreadable) | 7,251 |
| Coordinates outside India (e.g. points in the USA) | 171 |
| Coordinates inside India but over 200 km from the district's median point | 622 |
| **Hospitals with a usable location** | **10,043 (33%)** |

A hospital with a bad coordinate is **not deleted**: only its location is treated as missing, so it still
appears in the list. Blank and "0" text values (address, pincode, category, care type, telephone) become
"Not available". Category and care type are filled for only about 7% of hospitals, so they are shown in
tables but not used as filters or charts.

### 3.3 User-interface design

The interface was simplified so that a stressed user sees the important things first:

| Page | Layout |
|---|---|
| **Home** | Big **📞 Call 112** and **🚑 Call 108** buttons at the top (also in the sidebar) and a "Basic first aid while waiting" expander, then two large buttons (Find Hospital, Request Ambulance) that switch page, then the three metrics, then data-source notes. |
| **Find Hospitals** | State and district first, with a **📍 Use my location** button under them. A visible filter row: radius slider, hospital-name search and sort (distance or name). Pincode search and own latitude/longitude are inside "More options". Result: the count, a map (red hospitals, blue user), then one bordered card per hospital (10 at a time, "Show more"), then a CSV download. |
| **Request Ambulance** | State and district with **📍 Use my location**, then a short form: Name, Phone, Ambulance (radio), Emergency (selectbox), Critical case (checkbox). Landmark (optional) and own latitude/longitude are inside "More options". Problems are shown in one error box and the result in one success box. |
| **Stats** | Four tabs: Hospitals (per state and per district, top 10), Distances (hospitals in 5 km bands from the user), Ambulances (sample data by type and status), Requests (this session only). |

### 3.4 Workflow

```
 data/hospitals.csv
        |
        v
 clean_hospitals()  -- split "lat, lon", drop bad rows, remove far-off points
        |
        v
 load_hospitals()   -- cached with st.cache_data
        |
        +--------------------------+---------------------------+----------------------+
        v                          v                           v                      v
   Home page                Find Hospitals             Request Ambulance         Stats
 Call 112 / 108         state + district or 📍          state + district or 📍    4 tabs:
 first aid tips         radius, name, sort;             "More options": landmark,  Hospitals,
 [Find] [Request] ----> "More options": pincode,        own lat/lon                Distances,
   buttons switch       own lat/lon                     -> short form              Ambulances,
   the page             -> haversine distance                 |                    Requests
 metrics                -> count + map + cards           validate name / phone
                           (10, "Show more") + CSV            |
                                                              v
                                          nearest "Available" ambulance of chosen type
                                          (haversine, max 100 km)  -> distance + time (40 km/h)
                                                              |
                                          +-------------------+--------------------+
                                          v                                        v
                                data/requests.csv (append)         data/ambulances.csv (status = Busy)
                                                              |
                                                              v
                                                 one success box with the result
```

The sidebar button **Reset sample ambulances** re-runs the ambulance generator so the demo can be repeated.

### 3.5 Handling missing locations

- If the user clicks **📍 Use my location** and the browser shares a position inside India, that point is used
  (section 3.7).
- Otherwise, if a district has hospital coordinates, its default point is the **median** latitude/longitude of those
  hospitals. The user may type their own latitude/longitude instead (More options).
- If a district has no coordinates, Find Hospitals shows a plain list (name, address, pincode) with name and pincode
  search and the message *"Location not available, so distance and map can't be shown."*
  The "More options" expander opens automatically so the user can type latitude/longitude.
  Request Ambulance works only with a detected or typed location; otherwise it shows a message with 112 and 108.

### 3.6 Deployment on GitHub Pages (stlite)

GitHub Pages can host static files but cannot run a Python server. To publish MedEm there, `index.html` loads
stlite (`@stlite/browser` 1.14.0), which runs Streamlit and the same Python code in the visitor's browser through
Pyodide, a WebAssembly build of Python. The page downloads `app.py`, `utils.py`, `generate_ambulances.py` and the
two CSV files by URL into the browser's temporary file system and installs numpy and pandas through stlite's
`requirements` option. If `data/ambulances.csv` were missing, `app.py` would call `create_ambulance_file()` to
build it in the browser. The file system is intentionally temporary, so requests and changed ambulance statuses
are reset on reload; no database, API key or backend is used, and the code still runs unchanged with
`streamlit run app.py`.

### 3.7 Location detection (added later)

The **📍 Use my location** button lets the browser supply the user's position instead of the district centre.
Python cannot read the browser's location by itself, so a small Streamlit custom component
(`st.components.v2.component`) adds a button with a few lines of JavaScript. When it is clicked, the browser asks
for permission and `navigator.geolocation.getCurrentPosition` returns the latitude, longitude and accuracy (or an
error code). The JavaScript sends this answer to Python with `setTriggerValue`, which reruns the script.
`read_browser_location()` in `utils.py` then checks it: both values must be real numbers and inside India.
A good location is kept in `st.session_state`, shown rounded to 5 decimals with a **Change location** button, and
used for the haversine search on Find Hospitals and for the ambulance request. Each failure gets a friendly
message and the app falls back to the district centre or typed coordinates: permission blocked, position not
available, timeout (10 seconds), a browser without location support, and a position outside India. The location
never leaves the browser: no map service or API key is used. Older Streamlit versions without custom components
v2 (such as 1.50) simply hide the button and keep the manual input.

### 3.8 Interactive features (added later)

- **Hospital map.** `st.map` draws the filtered hospitals as red dots and the user's location as a bigger blue dot,
  using a `color` and `size` column built by `map_points()`. pydeck was not used because it is not available in
  stlite (checked in the browser), and `st.map` needs no extra package.
- **Filters and sorting.** Radius, hospital name and pincode filters and a distance/name sort are small pure
  functions in `utils.py` (`hospitals_within`, `search_hospitals`, `sort_hospitals`). One filtered table feeds the
  count, map, cards and download, so they always agree; an empty result says "No hospitals match. Try a bigger radius."
  A government/private filter was **not** added: only 8.5% of located hospitals have that value, so the type is
  shown on a card only when known.
- **Hospital cards.** Each result is a bordered card with 🏥 name, 📍 distance and address, 🏷️ type and 📞 phone when
  the data has them (phone as plain text, because many numbers are incomplete) and a 🧭 Google Maps directions link
  (no API key). Ten cards are shown at first and **Show more** adds ten; the count resets when a filter changes.
  `markdown_safe()` stops characters such as `*` or `` ` `` in names from changing the formatting.
- **Stats page** (replaces the Dashboard). `top_counts()` gives the top 10 states and districts, `distance_bands()`
  counts hospitals within 50 km in 5 km bands, and `session_requests()` shows only the requests whose IDs were
  remembered in `st.session_state` during this session, without names or phone numbers.
- **Theme.** Primary #D32F2F, white background, #FFF5F5 sidebar and #1F1F1F text, set in both
  `.streamlit/config.toml` and the `streamlitConfig` of `index.html`. Contrast: text 16.5:1, white on red 5.0:1,
  red on the sidebar 4.7:1 (WCAG AA needs 4.5:1).
- **Emergency quick actions.** `st.link_button` with `tel:112` and `tel:108` on Home and in the sidebar, and five
  general first-aid tips (no medicines) ending with "This is not medical advice. Always call 112/108 in an emergency."

## 4. Streamlit and library components used

| Component | Where it is used |
|---|---|
| `st.set_page_config`, `st.title`, `st.header`, `st.subheader`, `st.markdown`, `st.caption`, `st.text` | Page text; helplines as `tel:` links; hospital cards |
| `st.sidebar`, `st.radio` (with `key="page"`) | Page navigation |
| `st.button` (with `on_click`, `type="primary"`, `width="stretch"`) | Large Home buttons; Reset sample ambulances; Show more |
| `st.link_button` | Call 112 / Call 108 (`tel:` links) |
| `st.session_state` | Lets the Home buttons change the selected page; keeps the detected location, the number of cards shown and this session's request IDs |
| `st.components.v2.component` | "📍 Use my location" button (JavaScript Geolocation API) |
| `st.selectbox` | State, district, emergency type, sort order |
| `st.checkbox`, `st.number_input` | Critical case, own latitude/longitude |
| `st.text_input` | Name, phone, landmark, hospital-name and pincode search |
| `st.slider` | Search radius |
| `st.radio` | Ambulance type |
| `st.form`, `st.form_submit_button` | Ambulance request form |
| `st.container(border=True)` | Hospital cards |
| `st.expander` | "More options", first aid, hospitals without a location, cleaning report |
| `st.tabs` | Stats groups |
| `st.columns`, `st.divider` | Layout |
| `st.metric` | Home and Stats numbers |
| `st.map` (with `color` and `size` columns) | Hospitals (red) and the user (blue) on a map |
| `st.dataframe`, `st.table` | Result tables, cleaning report |
| `st.download_button` | Download results as CSV |
| `st.bar_chart` | Five Stats charts |
| `st.success`, `st.info`, `st.warning`, `st.error` | Result box, messages, validation |
| `st.cache_data` | Cache the cleaned hospital data (not ambulances or requests) |
| pandas, numpy | Cleaning, filtering, grouping, haversine maths |

## 5. Testing

The app was tested with Streamlit's `AppTest` tool (72 checks, all passing), run on a copy of the project so the
real data files were not touched. Cases covered: every page opens without error; Home buttons switch pages;
three hospital cards with a directions link; a state with no coordinates; name and pincode searches with no
result; manual coordinates inside a no-coordinate district; coordinates outside India; empty and invalid form
input; a valid request (saved, ambulance marked busy); a critical request; no ambulance available; the dashboard
with and without requests; the reset button restoring the original ambulance file.

The same tests were also run with the newer library versions used in the browser (Python 3.13, pandas 3.0.2,
Streamlit 1.65) and passed. The GitHub Pages version was then tested in Google Chrome from a local web server
(`python3 -m http.server 8000`): the app loads, every page works, a request is saved, the CSV download works, and
after a reload the requests are gone.

**Location detection.** Automatic tests (run all of them with `python3 -m unittest discover tests`):
`test_location.py` checks `read_browser_location()` with good values, every browser error code, missing, non-numeric,
NaN/infinite and outside-India values; `test_app.py` runs the pages with `AppTest` on a temporary copy of the
project (detected location, Change location, error message with district-centre fallback, manual coordinates, and
requests with a detected and a default location). All pass with Streamlit 1.68; with Streamlit 1.50 the four tests
that need the button are skipped and the rest pass. In Chrome (stlite, `http://localhost:8000`) the permission was
allowed, blocked, made unavailable, timed out, removed (no geolocation API) and set to a point outside India:
the detected point gave the nearest hospitals and an ambulance request; every error showed its message and the
district centre and manual input still worked; no new console errors appeared.

**Interactive features.** `tests/test_filters.py` checks the new pure functions with a small made-up table:
radius, name and pincode filters, sorting (including ties and empty tables), map points, the directions link,
Markdown escaping, top-10 counts, distance bands and this session's requests. `test_app.py` gained page tests for
the call buttons and first aid, the filters updating the count, map and cards together, the empty message, sorting,
Show more, and the Stats page with and without a request. All 60 tests pass on Streamlit 1.68; on Python 3.9 with
Streamlit 1.50, 56 pass and the 4 that need the location button are skipped. In Chrome
(`http://localhost:8000`) every page, the filters, map, cards, theme colours, `tel:` buttons, location allowed and
blocked, one ambulance request and a 390 px phone-width window were checked, with no new console errors.

## 6. Limitations

1. **Only 33% of hospitals have a usable location.** Uttar Pradesh, Tamil Nadu, Rajasthan, Punjab, Telangana,
   West Bengal, Odisha, Uttarakhand and some smaller states have none, so cards, distance and map are unavailable there.
2. Distances are **straight-line**. Real road distance and travel time are longer. The "Open in Google Maps" link opens
   Google Maps in the browser, which calculates the real route itself; MedEm does not call any Google service.
3. The time estimate uses one **assumed speed (40 km/h)**; there is no traffic or route information.
4. **Ambulances are sample data.** Nothing is dispatched and no real operator is contacted. Sample ambulances exist
   only around districts that have located hospitals, so in some places few or no ambulances of a given type are
   within the 100 km search limit.
5. The "India" check is a **rough rectangle**, so a point in a neighbouring country near the border could pass it.
6. The 200 km rule assumes the district median is correct. In districts with very few located hospitals it can
   remove good points (six small districts have more than half of their points flagged).
7. Category, care type, phone numbers, beds and emergency-service columns are mostly empty in the source data
   (type 8.5%, phone 6.2% of located hospitals), so the app cannot filter on them or claim a hospital has an
   emergency unit. Phone numbers are often incomplete, so they are shown as plain text, not call buttons.
8. The source has a few naming errors (for example one row has a district name in the State column) which were left unchanged.
9. CSV files are not safe for many users at once. Phone numbers in `requests.csv` are stored as plain text.
10. The cleaned data is cached; if `hospitals.csv` is replaced, the server must be restarted.
11. The app needs Streamlit 1.50 or newer (for `width="stretch"` buttons and bordered containers). The
    location button needs a newer Streamlit with custom components v2; stlite on GitHub Pages has it.
12. On GitHub Pages, requests and ambulance statuses are kept only until the page is reloaded, the first visit
    needs an internet connection and some time to download Python, and the browser console shows one harmless
    message from stlite when the CSV download button is drawn (the download itself works).
13. **Detected location** depends on the device: a phone with GPS is usually accurate to a few metres, but a
    desktop may only know its position from Wi-Fi or the internet connection and can be off by several kilometres.
    The browser only offers location on secure pages (HTTPS or localhost). The detected point does not change the
    State/District dropdowns, so a request saves the chosen district together with the detected coordinates.
14. The map shows dots without hover labels (pydeck, which would add them, is not available in stlite). Many
    hospitals share their city's centre point in the data, so several cards can show "0.0 km away".

## 7. Future scope

A real ambulance/booking API, road-distance routing, a database instead of CSV,
and geocoding of addresses/pincodes to recover the missing hospital locations.

## 8. Screenshots

_Insert screenshots here (run the app, then take one image per page)._

| Page | Screenshot |
|---|---|
| Home (call buttons, first aid, two buttons, metrics) | _[screenshot placeholder]_ |
| Find Hospitals (filters, map and cards) | _[screenshot placeholder]_ |
| Find Hospitals ("More options" open) | _[screenshot placeholder]_ |
| Find Hospitals (state without coordinates) | _[screenshot placeholder]_ |
| Request Ambulance (form and validation error) | _[screenshot placeholder]_ |
| Request Ambulance (result box) | _[screenshot placeholder]_ |
| Stats (tabs) | _[screenshot placeholder]_ |

## 9. References

- National Hospital Directory, data.gov.in (Open Government Data Platform India).
- Streamlit documentation: <https://docs.streamlit.io>
- pandas documentation: <https://pandas.pydata.org/docs>
