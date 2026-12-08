# MedEm - Find Hospitals and Request an Ambulance (India)

A small Streamlit web app (MCA Python project).
**Demo only. No ambulance is dispatched. In a real emergency call 112 or 108.**

- **Hospital data:** National Hospital Directory from data.gov.in (`data/hospitals.csv`).
- **Ambulance data:** *Sample data* made up by `generate_ambulances.py` (no real operators, no phone numbers).
- **Storage:** CSV files only. No database, no API keys.

## Files

| File | Purpose |
|---|---|
| `app.py` | The user interface (4 pages) |
| `utils.py` | Loading, cleaning, distance (haversine), saving requests |
| `generate_ambulances.py` | Creates `data/ambulances.csv` (sample data, fixed seed) |
| `requirements.txt` | Python packages needed |
| `data/hospitals.csv` | Hospital directory (input) |
| `data/ambulances.csv` | Sample ambulances (created automatically if missing) |
| `data/requests.csv` | Saved ambulance requests (created on the first request) |
| `REPORT.md`, `VIVA.md` | Project report and viva notes |

## Requirements

Python 3.9 or newer. Check with `python3 --version` (Mac) or `py --version` (Windows).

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
- Saved requests stay in `data/requests.csv`. To empty the Dashboard's request chart, delete that file.

## Things to know

- Only about **one third of the hospitals have a usable map location**, and several states have none
  (for example Uttar Pradesh, Tamil Nadu, Rajasthan). Those hospitals are still listed (name, address, pincode),
  but distance and map cannot be shown. In those districts you can type your own latitude/longitude.
- Distances are **straight-line**, not road distance. Time estimates assume an average speed of 40 km/h.
- If `data/hospitals.csv` is missing the app stops with an error. Put the CSV from data.gov.in there.
