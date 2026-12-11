# MedEm - Find Hospitals and Request an Ambulance (India)

- **Live demo (GitHub Pages, Python runs in your browser):** <https://hsaka25.github.io/MedEm-Python-Project/>

A small Streamlit web app (MCA Python project).
**Demo only. No ambulance is dispatched. In a real emergency call 112 or 108.**

- **Hospital data:** National Hospital Directory from data.gov.in (`data/hospitals.csv`).
- **Ambulance data:** *Sample data* made up by `generate_ambulances.py` (no real operators, no phone numbers).
- **Storage:** CSV files only. No database, no API keys.

## Features

- **Emergency quick actions:** big **📞 Call 112** and **🚑 Call 108** buttons on Home and in the sidebar
  (they start a call on a phone), and a short **Basic first aid while waiting** list. This is not medical advice.
- **📍 Use my location:** the browser can share your position (see "Location detection" below).
- **Find Hospitals:** a map with the hospitals as red dots and you as a blue dot; filters for radius, hospital
  name and pincode; sorting by distance or name; one card per hospital (🏥 name, 📍 distance and address,
  🏷️ type and 📞 phone when the data has them, 🧭 Google Maps directions), 10 at a time with **Show more**;
  CSV download.
- **Request Ambulance:** a short form that assigns the nearest available *sample* ambulance (demo only).
- **Stats:** hospitals per state and district, how far the hospitals are from your location, the sample
  ambulances, and the requests made in this session.
- **Red/white theme** (primary colour #D32F2F) in `.streamlit/config.toml` and `index.html`.

## How to use

1. **Home:** in an emergency use **Call 112** / **Call 108**. Otherwise choose *Find Hospital* or *Request Ambulance*.
2. **Find Hospitals:** pick your state and district, or click **📍 Use my location**. Change the radius, type part of a
   hospital name, or sort by name; the count, map and cards update together. "More options" has the pincode search
   and lets you type a latitude/longitude. If nothing matches you see *"No hospitals match. Try a bigger radius."*
3. **Request Ambulance:** check the location, fill in name, phone and emergency type, and press **Request ambulance**.
4. **Stats:** four tabs: *Hospitals*, *Distances* (uses your detected location or a district centre),
   *Ambulances* and *Requests* (only the requests from this browser session; names and phone numbers are not shown).

## How it runs on GitHub Pages (stlite)

GitHub Pages serves this repository as a static website; it cannot run a Python server.
`index.html` starts [stlite](https://stlite.net/) (`@stlite/browser` 1.14.0, pinned), which runs Streamlit and
Python in the visitor's browser with Pyodide (WebAssembly Python).

- `index.html` mounts `app.py`, `utils.py`, `generate_ambulances.py`, `data/hospitals.csv` and
  `data/ambulances.csv` **by URL** from this repository, and installs `numpy` and `pandas` through stlite's
  `requirements` option. Streamlit itself comes with stlite (it bundles Streamlit 1.65 on Python 3.14).
- The first visit downloads Python and the packages, so it takes a little while; a yellow "Loading MedEm..." bar
  is shown until the app is ready. Later visits are faster because the browser caches the files.
- The empty `.nojekyll` file tells GitHub Pages to serve the files as they are (no Jekyll processing).
- **Requests reset on reload.** The browser's file system is temporary, so saved requests and changed ambulance
  statuses are lost when the page is reloaded. This is intentional for this demo; nothing is sent to a server.

To try the browser version on your own computer, run `python3 -m http.server 8000` in this folder and open
<http://localhost:8000>.

## Location detection ("📍 Use my location")

On **Find Hospitals** and **Request Ambulance** there is a **📍 Use my location** button under State/District.

1. Click it. The browser asks whether MedEm may see your location (only the first time). Click **Allow**.
2. A few lines of JavaScript (a Streamlit custom component in `app.py`) call the browser's Geolocation API and
   send the latitude, longitude and accuracy back to Python.
3. `read_browser_location()` in `utils.py` checks the values (real numbers, inside India).
4. The app shows *"Using your location: 18.52040, 73.85670 (accurate to about 30 m)"* and uses that point for the
   nearest hospitals and for the ambulance request. **Change location** goes back to the district centre or the
   latitude/longitude you type under "More options".

If location is blocked, not available, takes longer than 10 seconds, the browser has no location support, or the
position is outside India, the app shows a short message and you can still use the district centre or type your
coordinates. Your location stays in your browser: it is not sent to any server or map service.

The browser only offers location on secure pages: GitHub Pages (HTTPS) and `http://localhost` both work.
On a laptop the position may come from Wi-Fi and be less exact than on a phone. With older Streamlit versions
(for example 1.50) the button is hidden and the manual input still works.

## Files

| File | Purpose |
|---|---|
| `app.py` | The user interface (4 pages: Home, Find Hospitals, Request Ambulance, Stats) |
| `utils.py` | Loading, cleaning, distance (haversine), checking the browser location, filtering, sorting, stats, saving requests |
| `generate_ambulances.py` | Creates `data/ambulances.csv` (sample data, fixed seed) |
| `requirements.txt` | Python packages needed |
| `index.html` | Starts the app in the browser with stlite (GitHub Pages); also holds the theme |
| `.streamlit/config.toml` | Theme (colours) for `streamlit run app.py` |
| `.nojekyll` | Empty file: tells GitHub Pages not to process the files with Jekyll |
| `data/hospitals.csv` | Hospital directory (input) |
| `data/ambulances.csv` | Sample ambulances (created automatically if missing) |
| `data/requests.csv` | Saved ambulance requests (created on the first request) |
| `tests/` | Automatic tests (see "Run the tests" below) |
| `REPORT.md` | Project report |

## Requirements

Python 3.9 or newer.
Check with `python3 --version` (Mac) or `py --version` (Windows).

## Run on Mac

Open **Terminal** and go to the project folder. Use quotes, because the folder name contains spaces.
Start the app from this folder, so Streamlit also finds the colours in `.streamlit/config.toml`:

```bash
cd "/path/to/the/MedEm folder"
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Run on Windows

Open **Command Prompt** or **PowerShell** and go to the project folder (quotes are needed for names with spaces):

```bat
cd "C:\path\to\the\MedEm folder"
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks `activate`, run `Set-ExecutionPolicy -Scope Process Bypass` once and try again,
or use Command Prompt instead.

The app opens at <http://localhost:8501>. Stop it with `Ctrl + C` in the terminal.
Next time you only need to activate the environment and run `streamlit run app.py`.

## Run the tests

With the environment activated, in the project folder:

```bash
python3 -m unittest discover tests      # Windows: py -m unittest discover tests
```

There are three test files: `test_location.py` (browser location), `test_filters.py` (filtering, sorting, map
points and stats) and `test_app.py` (the pages). The tests use only Python's built-in `unittest` and Streamlit's `AppTest`. They run the app on a temporary copy of
the project, so your `data/` files are not changed and no files are left behind.

## Useful commands

```bash
python generate_ambulances.py   # (re)create the sample ambulances (the app also does this if the file is missing)
python utils.py                 # print the data-cleaning report in the terminal
```

(On Windows use `py` instead of `python` if `python` is not found.)

## Repeating the demo

- Click **Reset sample ambulances** in the sidebar. Every ambulance returns to its starting status
  (the file is rebuilt with the same fixed seed).
- When running locally, saved requests stay in `data/requests.csv` (the Stats page shows only the requests from
  your current browser session). Delete that file to start again with no saved requests.
- On the GitHub Pages version, requests and ambulance status reset whenever the page is reloaded.

## Things to know

- Only about **one third of the hospitals have a usable map location**, and several states have none
  (for example Uttar Pradesh, Tamil Nadu, Rajasthan). Those hospitals are still listed (name, address, pincode),
  but distance and map cannot be shown. In those districts you can use **📍 Use my location** or type your own
  latitude/longitude.
- Distances are **straight-line**, not road distance. Time estimates assume an average speed of 40 km/h.
- Only about **8%** of hospitals say whether they are private or public/government, and about **6%** have a phone
  number (often incomplete). So there is no type filter; the type and phone are shown on a card only when known.
  Phone numbers from the data are plain text, not call buttons, because many are incomplete.
- The map shows dots (no hover labels); the cards below it have the details. Many hospitals in the data share their
  city's centre point, so several can show "0.0 km away".
- If `data/hospitals.csv` is missing the app stops with an error. Put the CSV from data.gov.in there.
