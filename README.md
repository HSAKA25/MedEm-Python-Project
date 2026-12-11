# MedEm - Find Hospitals and Request an Ambulance (India)

- **Live demo (GitHub Pages, Python runs in your browser):** <https://hsaka25.github.io/MedEm-Python-Project/>
- **Live demo (Streamlit Cloud):** _add the link here after deploying, e.g. https://medem.streamlit.app_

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

## Deploy on Streamlit Community Cloud

On Streamlit Community Cloud, `app.py` runs on a real Python server (no HTML needed). Cloud installs the packages
in `requirements.txt` and ignores `index.html` and `.nojekyll`.

1. Go to <https://share.streamlit.io> and sign in with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository `HSAKA25/MedEm-Python-Project`, branch `main`, main file path `app.py`.
4. Pick a custom subdomain (for example `medem`).
5. Open **Advanced settings** and choose **Python 3.11**.
6. Click **Deploy**. The first start takes a few minutes while the packages are installed.

Files written by the app (`data/requests.csv`, ambulance statuses) are reset whenever the app restarts or goes to
sleep after a period without visitors. That is fine for this demo, and the app says so in the sidebar.

## Files

| File | Purpose |
|---|---|
| `app.py` | The user interface (4 pages) |
| `utils.py` | Loading, cleaning, distance (haversine), saving requests |
| `generate_ambulances.py` | Creates `data/ambulances.csv` (sample data, fixed seed) |
| `requirements.txt` | Python packages needed |
| `index.html` | Starts the app in the browser with stlite (GitHub Pages) |
| `.nojekyll` | Empty file: tells GitHub Pages not to process the files with Jekyll |
| `data/hospitals.csv` | Hospital directory (input) |
| `data/ambulances.csv` | Sample ambulances (created automatically if missing) |
| `data/requests.csv` | Saved ambulance requests (created on the first request) |
| `REPORT.md`, `VIVA.md` | Project report and viva notes |

## Requirements

Python 3.9 or newer on your own computer (choose Python 3.11 on Streamlit Cloud).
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
- On Streamlit Cloud, they reset whenever the app restarts or goes to sleep.

## Things to know

- Only about **one third of the hospitals have a usable map location**, and several states have none
  (for example Uttar Pradesh, Tamil Nadu, Rajasthan). Those hospitals are still listed (name, address, pincode),
  but distance and map cannot be shown. In those districts you can type your own latitude/longitude.
- Distances are **straight-line**, not road distance. Time estimates assume an average speed of 40 km/h.
- If `data/hospitals.csv` is missing the app stops with an error. Put the CSV from data.gov.in there.
