# MedEm - Viva Notes

## Part 1: What each function does

### utils.py

| Function | What it does |
|---|---|
| `inside_india(lat, lon)` | Returns True if the point is inside a rough latitude/longitude box around India (lat 6.5-37.5, lon 68-97.5). |
| `haversine_km(lat1, lon1, lat2, lon2)` | Straight-line distance in km between two points on the Earth. Works on single numbers and on whole pandas columns because it uses numpy functions. |
| `clean_hospitals()` | Reads `data/hospitals.csv` as text, keeps 9 columns, removes blank/duplicate rows, splits the combined "lat, lon" column, sets bad coordinates to missing, flags points more than 200 km from their district's median, replaces blank/"0" text with "Not available". Returns the table and a report of counts. |
| `load_hospitals()` | Calls `clean_hospitals()` but is decorated with `@st.cache_data`, so the 10 MB file is cleaned once and not on every click. |
| `district_centre(hospitals, state, district)` | Median latitude and longitude of the district's located hospitals, or `None` if it has none. |
| `load_ambulances()` | Reads `ambulances.csv` fresh from disk (not cached, because it changes). |
| `nearest_ambulance(ambulances, type, lat, lon)` | Keeps ambulances that are Available and of the chosen type, computes distances, returns the nearest one and its distance, or `(None, None)` if there is none within 100 km. |
| `mark_ambulance_busy(id)` | Loads the ambulance file, sets that ambulance's status to "Busy", saves it. |
| `load_requests()` | Reads `requests.csv`, or returns an empty table if it does not exist yet. |
| `save_request(request)` | Appends one request as a new row (header written only the first time). |
| `new_request_id()` | Builds `REQ-0001`, `REQ-0002`, ... from the number of saved requests. |
| `current_time()` | Current date and time as text. |
| `is_valid_phone(phone)` | True for a 10-digit number starting with 6-9 (a leading +91 is allowed). |

### generate_ambulances.py

| Function | What it does |
|---|---|
| `create_ambulance_file()` | Sets `random.seed(42)`, finds each district's centre, and creates 3-6 ambulances around it (within about 5 km) with a random type and status. Saves `data/ambulances.csv`. |

### app.py

| Function | What it does |
|---|---|
| `go_to(page_name)` | Button callback. Stores the page name in `st.session_state["page"]`, which is the value of the sidebar radio, so the page changes. |
| `pick_state_district(prefix)` | Two dropdowns side by side: the district list depends on the chosen state. |
| `choose_location(centre, district, prefix)` | Returns the point to use: the district centre, or the user's typed latitude/longitude. Returns `None` if the district has no centre and nothing valid was typed. |
| `ask_search()` / `apply_search(...)` | Show the name and pincode boxes, then filter a table with what was typed. |
| `show_table(table, file_name)` | Shows a dataframe and a CSV download button. |
| `show_hospital_card(hospital)` | One bordered box (`st.container(border=True)`) with name, distance, address and a "Get directions" link. |
| `show_home()` | Home page: 112/108 links, two big buttons, metrics, data notes, cleaning report. |
| `show_find_hospitals()` | Find Hospitals page: state and district, "More options" expander, 3 nearest cards, map, full table in an expander, list of hospitals without location. |
| `show_request()` | Request Ambulance page: short form, validation, nearest ambulance, saving, one result box. |
| `show_dashboard()` | Four charts grouped into three tabs; friendly message if there are no requests. |

The bottom of `app.py` builds the sidebar (page radio and Reset button) and calls the right `show_...` function.

---

## Part 2: Likely questions and answers

**1. Why Streamlit, and how does a Streamlit app run?**
It turns a normal Python script into a web app with no HTML, CSS or JavaScript, and widgets such as `st.selectbox` return Python values directly. Streamlit re-runs the whole script from top to bottom every time the user touches a widget. Widget values are kept between runs, and `st.button` returns True only on the run right after the click.

**2. What is `st.cache_data` and why did you not cache ambulances and requests?**
It stores a function's return value, so the next run reuses it instead of recomputing. I use it for `load_hospitals()` because the hospital file never changes while the app runs. Ambulances and requests change after every request, so a cached copy would be stale and show wrong statuses.

**3. What is the haversine formula and why not Pythagoras?**
The Earth is a sphere, so latitude/longitude degrees are not flat x/y values. Haversine gives the great-circle (shortest path over the surface) distance using the Earth's radius, 6371 km. It is a straight-line distance, not a road distance.

**4. The coordinates were in one column. How did you split them?**
`df["coordinates"].str.split(",", expand=True)` makes two columns of text. `pd.to_numeric(..., errors="coerce")` turns them into numbers and turns anything unreadable ("NA", "Error", blank) into NaN (missing).

**5. How much data was usable and what did you do about the rest?**
Of 30,273 rows, 30,107 remain after removing one blank and 165 duplicate rows. Only 10,043 have a usable location: 12,020 had blank coordinates, 7,251 had "NA"/"Error", 171 were outside India and 622 were more than 200 km from their district's median point. I did not delete those hospitals. They stay in the list, but distance, cards, map and radius are only used for hospitals with coordinates.

**6. What is the 200 km rule?**
A point can be inside India but wrong, for example a hospital in a Kerala district whose coordinates are in Maharashtra. For each (state, district) I compute the median point, and any hospital more than 200 km from it gets its coordinates set to missing. I use the median because a few wrong points do not move it, unlike the mean.

**7. Why did you read the CSV with `dtype=str`?**
So pandas does not guess types. Pincodes and phone numbers must stay as text (leading zeros, spaces, "0" placeholders). I convert only the coordinates to numbers myself.

**8. How is the nearest ambulance chosen and how is the time estimated?**
Filter to ambulances with status "Available" and the chosen type, compute the haversine distance from the pickup point to each, sort by distance and take the first. If the best one is more than 100 km away, or none is available, the app says no ambulance is available. Time: `minutes = distance_km / 40 * 60`, rounded, minimum 1. 40 km/h is an assumption stated on the page; it ignores traffic and roads.

**9. How is a request saved and the ambulance marked busy?**
`save_request` first makes sure the `data/` folder exists (`mkdir(parents=True, exist_ok=True)`), then appends one row to `data/requests.csv` with `to_csv(mode="a")`, writing the header only if the file is new. `mark_ambulance_busy` loads `ambulances.csv`, changes that row's status to "Busy" and writes the file back.

**10. How does validation work?**
Name needs at least 2 characters and the phone must be 10 digits starting with 6-9 (optionally with +91). The landmark is optional and saved as "Not given" if empty. All problems are collected in a list and shown together in one `st.error` box; nothing is saved until the list is empty. Typed latitude/longitude must lie inside India's bounding box.

**11. How was the ambulance data produced, and what does the seed do?**
`generate_ambulances.py` makes 3-6 ambulances per district with hospital coordinates, within about 5 km of the district's median point, with random type and status. `random.seed(42)` makes the random numbers repeat, so every run produces the identical file, and the Reset button always restores the same starting state. It is sample data and is labelled so in the app.

**12. How do the two big buttons on Home change the page?**
The sidebar radio is created with `key="page"`, so its value lives in `st.session_state["page"]`. Each button has `on_click=go_to` with the page name; the callback writes that name into `st.session_state["page"]`. Callbacks run before the script re-runs, so the radio then shows the new page. (Setting a widget's value after it has been drawn in the same run is not allowed, which is why a callback is used.)

**13. How does the "Get directions" link work? Do you use the Google Maps API?**
No API and no key. It is only a normal web link, `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lon>`, built from the hospital's coordinates. When the user clicks it, the browser opens Google Maps, which finds the route from the user's own location. My app never contacts Google.

**14. Why do you build file paths with `Path(__file__)`?**
`Path(__file__).resolve().parent` is the folder that contains `utils.py`, and `BASE_FOLDER / "data" / "hospitals.csv"` joins the parts. So `data/` is always found no matter which folder the app was started from or which computer (or server) runs it. There are no hard-coded `C:\` or `/Users/...` paths.

**15. What are the limitations and how would you improve the project?**
Only about a third of hospitals have a usable location; distances are straight-line; time uses a fixed speed; ambulances are sample data; CSV storage is not suitable for many users. Improvements: geocode pincodes/addresses to recover missing locations, use a routing API for road distance, use browser GPS, store data in a database, and connect to a real ambulance service.

**16. How can this Streamlit project run on GitHub Pages when Pages cannot run Python?**
`index.html` loads stlite, which brings a WebAssembly version of Python called Pyodide into the browser. Stlite then runs the same `app.py` as a Streamlit app entirely on the visitor's device. GitHub Pages only has to serve the HTML, Python files, and CSV files.

**17. Why do requests disappear after reloading the GitHub Pages version?**
Stlite puts the files in Pyodide's temporary in-memory filesystem. `save_request()` can still write a CSV during one browser session, but the filesystem is recreated when the page reloads. This is deliberate for a safe demo: there is no backend, database, or persistent personal data.

**18. Why are `numpy` and `pandas` listed in `index.html` as well as `requirements.txt`?**
`requirements.txt` is for the normal local `streamlit run app.py` workflow. A browser cannot use the Mac Python environment, so stlite's `requirements` option separately loads the packages supported by Pyodide. Streamlit itself is already bundled by stlite. The browser versions are newer (Python 3.14, pandas 3.0.2, Streamlit 1.65) than on my Mac (Python 3.9, pandas 2.3, Streamlit 1.50), so I tested the code with both.

**19. What is the difference between the Streamlit Cloud and the GitHub Pages versions?**
On Streamlit Cloud, `app.py` runs as normal **server-side Python**: a server installs `requirements.txt`, runs the code and sends the page to the browser, and its files reset when the app restarts.
On GitHub Pages, **Python runs in the visitor's browser** (stlite/Pyodide): the server only hands out files, every visitor gets their own copy of the app, and its files reset when the page is reloaded.

---

## Part 3: Where each required Streamlit element appears

| Element | Where |
|---|---|
| `st.title` | Home: "MedEm" |
| `st.header` | Home "Emergency? Call now"; one header on every other page |
| `st.subheader` | Home "What do you need?"; Find "Nearest hospitals"; Dashboard chart titles |
| `st.markdown` | Helplines (`tel:` links), hospital cards, directions link |
| `st.caption` | Home note, Find Hospitals notes, Dashboard notes |
| `st.text` | Home: data-source note |
| `st.button` | Home "Find Hospital" and "Request Ambulance"; sidebar "Reset sample ambulances" |
| `st.text_input` | Name, Phone, Landmark; Hospital name / Pincode search |
| `st.selectbox` | State, District, Emergency |
| `st.radio` | Ambulance type; sidebar page menu |
| `st.slider` | Search radius (inside "More options") |
| `st.checkbox` | Critical case; "Type my own latitude/longitude" |
| `st.metric` | Home: hospitals, districts, free sample ambulances |
| `st.dataframe` | Find Hospitals: full table (and the list for districts without location) |
| Charts (`st.bar_chart`) | Dashboard: hospitals per district, hospitals per state, ambulances by type and status, requests by emergency type |

## Part 4: Small facts to remember

- 30,273 rows in, 30,107 hospitals kept, 10,043 with a usable location, 584 districts, 1,356 sample ambulances (statuses Available/Busy).
- Helplines: **112** national emergency, **108** ambulance, **102** mothers and children.
- `st.form` groups the request fields so the app only re-runs when "Request ambulance" is pressed.
- `st.expander("More options")` hides optional inputs; widgets inside an expander still work and still return their values.
- Maximum ambulance search distance: 100 km. Assumed speed: 40 km/h.
- Needs Streamlit 1.50 or newer.
- GitHub Pages: `index.html` + stlite 1.14.0 (Pyodide). Files are mounted by URL; `.nojekyll` stops Jekyll; requests reset on reload.
- Streamlit Cloud: server runs `app.py` on Python 3.11 with `requirements.txt`; requests reset when the app restarts or sleeps.
