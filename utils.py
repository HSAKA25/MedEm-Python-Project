"""utils.py - helper functions for MedEm: loading, cleaning, distance, location, saving."""
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# ---------- File paths ----------
# Built from the folder that contains this file (not the folder the app was started from),
# so data/ is always found: on my computer and in the browser (stlite on GitHub Pages).
BASE_FOLDER = Path(__file__).resolve().parent
DATA_FOLDER = BASE_FOLDER / "data"
HOSPITAL_FILE = DATA_FOLDER / "hospitals.csv"
AMBULANCE_FILE = DATA_FOLDER / "ambulances.csv"
REQUEST_FILE = DATA_FOLDER / "requests.csv"

# ---------- Settings ----------
INDIA_LAT = (6.5, 37.5)               # rough latitude range of India
INDIA_LON = (68.0, 97.5)              # rough longitude range of India
MAX_FROM_DISTRICT_KM = 200            # a hospital further than this from its district's median point is "wrong"
AVERAGE_SPEED_KMPH = 40               # assumed ambulance speed used for the time estimate
MAX_AMBULANCE_KM = 100                # we do not assign an ambulance further away than this

# Columns we use from the big CSV (original name -> simple name)
COLUMNS = {
    "Hospital_Name": "name",
    "Address_Original_First_Line": "address",
    "State": "state",
    "District": "district",
    "Pincode": "pincode",
    "Hospital_Category": "category",
    "Hospital_Care_Type": "care_type",
    "Telephone": "telephone",
    "Location_Coordinates": "coordinates",   # one text column like "19.07, 72.87"
}


def inside_india(lat, lon):
    """True if the point lies inside India's rough bounding box."""
    return INDIA_LAT[0] <= lat <= INDIA_LAT[1] and INDIA_LON[0] <= lon <= INDIA_LON[1]


# ---------- Location sent by the browser ("📍 Use my location") ----------
FALLBACK_HINT = "Use the district centre, or type your latitude/longitude under 'More options'."

# Error codes of the browser's Geolocation API, turned into friendly messages
LOCATION_ERRORS = {
    1: "You blocked location access. To use it, allow location for this site in your browser settings. ",
    2: "Your position could not be found right now. ",
    3: "Finding your location took too long. You can try again. ",
    "unsupported": "This browser cannot share its location. ",
}


def read_browser_location(value):
    """Check what the browser sent back.

    The JavaScript sends either {"lat": ..., "lon": ..., "accuracy": ...} or {"error": code}.
    Returns (location, message): location is (lat, lon, accuracy_in_metres) or None,
    and message is a friendly text to show, or None when there is nothing to say.
    """
    if not isinstance(value, dict):              # the button has not been clicked yet
        return None, None

    if "error" in value:                         # permission denied, timeout, ...
        reason = LOCATION_ERRORS.get(value["error"], "Your location could not be read. ")
        return None, reason + FALLBACK_HINT

    try:
        lat = float(value["lat"])
        lon = float(value["lon"])
    except (KeyError, TypeError, ValueError):    # missing or not a number
        return None, "Your location could not be read. " + FALLBACK_HINT
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None, "Your location could not be read. " + FALLBACK_HINT
    if not inside_india(lat, lon):
        return None, ("Your location ({:.4f}, {:.4f}) is outside India, so MedEm can't use it. "
                      .format(lat, lon) + FALLBACK_HINT)

    try:
        accuracy = float(value.get("accuracy"))  # how sure the browser is, in metres (optional)
    except (TypeError, ValueError):
        accuracy = None
    if accuracy is not None and not math.isfinite(accuracy):
        accuracy = None
    return (lat, lon, accuracy), None


def haversine_km(lat1, lon1, lat2, lon2):
    """Straight-line (great-circle) distance in km. Works for single numbers and for pandas columns."""
    lat1, lon1, lat2, lon2 = np.radians(lat1), np.radians(lon1), np.radians(lat2), np.radians(lon2)
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))     # 6371 km = radius of the Earth


def clean_hospitals():
    """Read data/hospitals.csv and clean it. Returns (clean table, report of what was removed/fixed)."""
    if not HOSPITAL_FILE.exists():
        raise FileNotFoundError("data/hospitals.csv is missing. Put the National Hospital Directory CSV there.")

    # Read everything as text first, so nothing is changed by accident
    raw = pd.read_csv(HOSPITAL_FILE, dtype=str, keep_default_na=False)
    report = {"Rows in original file": len(raw)}

    # Keep only the columns we need and give them simple names
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)
    for col in df.columns:
        df[col] = df[col].str.strip()           # remove extra spaces

    # Step 1: remove rows with no hospital name or no district (we cannot use them)
    missing = df["name"].isin(["", "0"]) | df["district"].isin(["", "0"])
    report["Removed: blank hospital name or district"] = int(missing.sum())
    df = df[~missing]

    # Step 2: remove exact duplicates
    before = len(df)
    df = df.drop_duplicates(subset=["name", "address", "district", "pincode"])
    report["Removed: duplicate rows"] = before - len(df)
    df = df.reset_index(drop=True)

    # Step 3: split the combined "lat, lon" text into two number columns
    parts = df["coordinates"].str.split(",", expand=True)
    lat = pd.to_numeric(parts[0], errors="coerce")      # "NA" or "Error" becomes NaN (missing)
    lon = pd.to_numeric(parts[1], errors="coerce")

    blank = df["coordinates"] == ""
    unreadable = ~blank & (lat.isna() | lon.isna())      # e.g. "NA", "Error"
    in_india = lat.between(*INDIA_LAT) & lon.between(*INDIA_LON)
    outside = lat.notna() & lon.notna() & ~in_india      # e.g. points in the USA, or 0,0
    bad = blank | unreadable | outside
    df["latitude"] = lat.where(~bad)                     # bad coordinates become missing (NaN)
    df["longitude"] = lon.where(~bad)

    # Step 4: a point inside India can still be in the wrong place.
    # Compare each hospital with the median point of its own district.
    median_lat = df.groupby(["state", "district"])["latitude"].transform("median")
    median_lon = df.groupby(["state", "district"])["longitude"].transform("median")
    far = haversine_km(df["latitude"], df["longitude"], median_lat, median_lon) > MAX_FROM_DISTRICT_KM
    df.loc[far, ["latitude", "longitude"]] = np.nan      # treat as missing, but keep the hospital

    # Step 5: blank or "0" text means the value is unknown
    for col in ["address", "pincode", "category", "care_type", "telephone"]:
        df[col] = df[col].replace({"": "Not available", "0": "Not available", "NA": "Not available"})

    df = df.drop(columns="coordinates")

    report["Hospitals kept"] = len(df)
    report["Coordinates blank"] = int(blank.sum())
    report["Coordinates 'NA'/'Error' (unreadable)"] = int(unreadable.sum())
    report["Coordinates outside India"] = int(outside.sum())
    report["Coordinates over 200 km from district median"] = int(far.sum())
    report["Hospitals with a usable location"] = int(df["latitude"].notna().sum())
    return df, report


@st.cache_data
def load_hospitals():
    """Cached version of clean_hospitals(): the big CSV is cleaned only once, not on every click."""
    return clean_hospitals()


def district_centre(hospitals, state, district):
    """Median latitude/longitude of a district's hospitals, or None if no hospital has coordinates."""
    rows = hospitals[(hospitals["state"] == state) & (hospitals["district"] == district)]
    rows = rows.dropna(subset=["latitude", "longitude"])
    if rows.empty:
        return None
    return rows["latitude"].median(), rows["longitude"].median()


# ---------- Ambulances and requests (NOT cached, because they change while the app runs) ----------
def load_ambulances():
    """Read data/ambulances.csv fresh from disk."""
    return pd.read_csv(AMBULANCE_FILE)


def nearest_ambulance(ambulances, amb_type, lat, lon):
    """Find the nearest Available ambulance of the given type. Returns (row, distance_km) or (None, None)."""
    free = ambulances[(ambulances["status"] == "Available") & (ambulances["type"] == amb_type)].copy()
    if free.empty:
        return None, None
    free["distance_km"] = haversine_km(lat, lon, free["latitude"], free["longitude"])
    best = free.sort_values("distance_km").iloc[0]
    if best["distance_km"] > MAX_AMBULANCE_KM:
        return None, None
    return best, best["distance_km"]


def mark_ambulance_busy(ambulance_id):
    """Change one ambulance's status to Busy and save the file."""
    ambulances = load_ambulances()
    ambulances.loc[ambulances["id"] == ambulance_id, "status"] = "Busy"
    ambulances.to_csv(AMBULANCE_FILE, index=False)


def load_requests():
    """Read saved requests. Returns an empty table if nothing has been saved yet."""
    if not REQUEST_FILE.exists():
        return pd.DataFrame()
    return pd.read_csv(REQUEST_FILE)


def save_request(request):
    """Append one request (a dictionary) as a new row in data/requests.csv."""
    row = pd.DataFrame([request])
    REQUEST_FILE.parent.mkdir(parents=True, exist_ok=True)   # create data/ if it is missing
    first_time = not REQUEST_FILE.exists()                   # write the header only for a new file
    row.to_csv(REQUEST_FILE, mode="a", header=first_time, index=False)


def new_request_id():
    """Request number: REQ-0001, REQ-0002, ..."""
    return "REQ-{:04d}".format(len(load_requests()) + 1)


def current_time():
    """Current date and time as text."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def is_valid_phone(phone):
    """Indian mobile number: 10 digits starting with 6-9 (a leading +91 is allowed)."""
    digits = phone.replace(" ", "").replace("-", "")
    if digits.startswith("+91"):
        digits = digits[3:]
    return len(digits) == 10 and digits.isdigit() and digits[0] in "6789"


if __name__ == "__main__":
    # Run "python utils.py" to print the cleaning report in the terminal
    table, info = clean_hospitals()
    for step, count in info.items():
        print("{:50} {}".format(step, count))
