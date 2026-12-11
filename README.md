# MedEm - Find Hospitals and Request an Ambulance (India)

- **Live demo (GitHub Pages, Python runs in your browser):** <https://hsaka25.github.io/MedEm-Python-Project/>

A small Streamlit web app (MCA Python project).
**Demo only. No ambulance is dispatched. In a real emergency call 112 or 108.**

- **Hospital data:** National Hospital Directory from data.gov.in (`data/hospitals.csv`).
- **Ambulance data:** *Sample data* made up by `generate_ambulances.py` (no real operators, no phone numbers).
- **Storage:** CSV files only. No database, no API keys.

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
| `app.py` | The user interface (4 pages) |
| `utils.py` | Loading, cleaning, distance (haversine), checking the browser location, saving requests |
| `generate_ambulances.py` | Creates `data/ambulances.csv` (sample data, fixed seed) |
| `requirements.txt` | Python packages needed |
| `index.html` | Starts the app in the browser with stlite (GitHub Pages) |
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

Open **Terminal** and go to the project folder. Use quotes, because the folder name contains spaces:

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

The tests use only Python's built-in `unittest` and Streamlit's `AppTest`. They run the app on a temporary copy of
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
- When running locally, saved requests stay in `data/requests.csv`. To empty the Dashboard's request chart, delete that file.
- On the GitHub Pages version, requests and ambulance status reset whenever the page is reloaded.

## Things to know

- Only about **one third of the hospitals have a usable map location**, and several states have none
  (for example Uttar Pradesh, Tamil Nadu, Rajasthan). Those hospitals are still listed (name, address, pincode),
  but distance and map cannot be shown. In those districts you can use **📍 Use my location** or type your own
  latitude/longitude.
- Distances are **straight-line**, not road distance. Time estimates assume an average speed of 40 km/h.
- If `data/hospitals.csv` is missing the app stops with an error. Put the CSV from data.gov.in there.
