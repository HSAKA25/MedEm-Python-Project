"""generate_ambulances.py - creates SAMPLE ambulance data in data/ambulances.csv.

Run:  python generate_ambulances.py
The data is made up (no real operators, no phone numbers). The fixed seed means
every run gives exactly the same file.
"""
import random

import pandas as pd

from utils import AMBULANCE_FILE, clean_hospitals

TYPES = ["Basic", "Advanced", "Patient Transport"]


def create_ambulance_file():
    """Create 3-6 sample ambulances around every district that has hospital coordinates."""
    random.seed(42)                                     # fixed seed = same result every time

    hospitals, report = clean_hospitals()
    hospitals = hospitals.dropna(subset=["latitude", "longitude"])

    # Centre of each district = median latitude/longitude of its hospitals
    centres = hospitals.groupby(["state", "district"])[["latitude", "longitude"]].median().reset_index()

    rows = []
    for _, centre in centres.iterrows():
        for _ in range(random.randint(3, 6)):
            rows.append({
                "id": "AMB-{:04d}".format(len(rows) + 1),
                "type": random.choices(TYPES, weights=[50, 30, 20])[0],
                "district": centre["district"],
                "state": centre["state"],
                # 0.05 degree is roughly 5 km, so ambulances are spread around the centre
                "latitude": round(centre["latitude"] + random.uniform(-0.05, 0.05), 5),
                "longitude": round(centre["longitude"] + random.uniform(-0.05, 0.05), 5),
                "status": random.choices(["Available", "Busy"], weights=[75, 25])[0],
            })

    table = pd.DataFrame(rows)
    AMBULANCE_FILE.parent.mkdir(parents=True, exist_ok=True)   # create data/ if it is missing
    table.to_csv(AMBULANCE_FILE, index=False)
    return table


if __name__ == "__main__":
    result = create_ambulance_file()
    print("Saved", len(result), "sample ambulances to", AMBULANCE_FILE)
    print(result["status"].value_counts().to_string())
