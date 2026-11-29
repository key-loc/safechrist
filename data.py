from __future__ import annotations

import uuid
from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path(__file__).parent / "incidents.csv"

BASE_LAT, BASE_LON = 12.9346, 77.6063

LOCATIONS = {
    "Main Gate": (-0.0016, 0.0002),
    "Main Block": (0.0000, 0.0000),
    "Central Block": (0.0006, 0.0010),
    "Block 2": (0.0012, -0.0006),
    "Block 3": (-0.0008, 0.0014),
    "Library": (0.0005, -0.0012),
    "Food Court": (-0.0005, -0.0008),
    "Auditorium": (0.0016, 0.0006),
    "Sports Ground": (0.0020, -0.0014),
    "Hostel Road": (-0.0014, 0.0018),
    "Parking Lot": (-0.0020, -0.0010),
    "Back Gate Path": (0.0024, 0.0016),
}

CATEGORIES = {
    "Accident": "Safety",
    "Theft": "Safety",
    "Unsafe Area": "Safety",
    "Harassment": "Safety",
    "Medical Emergency": "Safety",
    "Broken Light": "Facility",
    "Water Leakage": "Facility",
    "Broken Furniture": "Facility",
    "Lift / Elevator Fault": "Facility",
}

SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
SEVERITY_SCORE = {s: i + 1 for i, s in enumerate(SEVERITY_ORDER)}
STATUS_ORDER = ["Reported", "In Progress", "Resolved"]

COLUMNS = [
    "id", "reported_at", "category", "group", "location", "lat", "lon",
    "severity", "status", "description", "resolved_at",
]


def _hour_sampler(rng: np.random.Generator, category: str) -> int:
    if category in ("Broken Light", "Unsafe Area", "Theft", "Harassment"):
        centres, probs = [19, 21, 14], [0.45, 0.35, 0.20]
    elif category == "Accident":
        centres, probs = [8, 13, 17], [0.35, 0.35, 0.30]
    else:
        centres, probs = [10, 14, 16], [0.4, 0.4, 0.2]
    c = rng.choice(centres, p=probs)
    return int(np.clip(round(rng.normal(c, 1.4)), 0, 23))


def generate_sample(n: int = 420, days: int = 60, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    now = pd.Timestamp.now().floor("min")
    cats = list(CATEGORIES)
    cat_p = np.array([0.12, 0.14, 0.14, 0.05, 0.05, 0.18, 0.12, 0.12, 0.08])
    cat_p = cat_p / cat_p.sum()
    locs = list(LOCATIONS)

    hot = {
        "Theft": {"Parking Lot": 5, "Food Court": 3, "Library": 2},
        "Unsafe Area": {"Back Gate Path": 6, "Hostel Road": 4, "Parking Lot": 3},
        "Broken Light": {"Back Gate Path": 5, "Hostel Road": 4, "Parking Lot": 3},
        "Accident": {"Main Gate": 5, "Sports Ground": 4, "Food Court": 2},
        "Harassment": {"Back Gate Path": 4, "Hostel Road": 3},
    }
    rows = []
    for _ in range(n):
        cat = rng.choice(cats, p=cat_p)
        w = np.array([1.0 + hot.get(cat, {}).get(l, 0) for l in locs])
        loc = rng.choice(locs, p=w / w.sum())
        dlat, dlon = LOCATIONS[loc]
        day = int(rng.integers(0, days))
        ts = (now - pd.Timedelta(days=day)).normalize() + pd.Timedelta(
            hours=_hour_sampler(rng, cat), minutes=int(rng.integers(0, 60))
        )
        if ts > now:
            ts -= pd.Timedelta(days=1)
        base_sev = {"Accident": [.25, .35, .25, .15], "Medical Emergency": [.1, .3, .35, .25],
                    "Theft": [.3, .4, .25, .05], "Harassment": [.1, .3, .4, .2],
                    "Unsafe Area": [.3, .4, .25, .05]}.get(cat, [.5, .35, .12, .03])
        sev = rng.choice(SEVERITY_ORDER, p=base_sev)

        age_h = (now - ts).total_seconds() / 3600
        res_h = float(rng.lognormal(mean=3.0 - 0.25 * SEVERITY_SCORE[sev], sigma=0.7))
        if cat == "Accident":
            res_h *= 4
        if age_h > res_h * 1.2 and rng.random() < 0.93:
            status, resolved_at = "Resolved", ts + pd.Timedelta(hours=res_h)
        else:
            status = rng.choice(["Reported", "In Progress"], p=[0.45, 0.55])
            resolved_at = pd.NaT
        rows.append({
            "id": uuid.uuid4().hex[:8].upper(),
            "reported_at": ts, "category": cat, "group": CATEGORIES[cat],
            "location": loc,
            "lat": BASE_LAT + dlat + rng.normal(0, 0.00018),
            "lon": BASE_LON + dlon + rng.normal(0, 0.00018),
            "severity": sev, "status": status,
            "description": f"{cat} reported near {loc}",
            "resolved_at": resolved_at,
        })
    return pd.DataFrame(rows, columns=COLUMNS).sort_values("reported_at").reset_index(drop=True)


def load_data() -> pd.DataFrame:
    if not DATA_FILE.exists():
        generate_sample().to_csv(DATA_FILE, index=False)
    df = pd.read_csv(DATA_FILE)
    if df.empty:
        generate_sample().to_csv(DATA_FILE, index=False)
        df = pd.read_csv(DATA_FILE)
    for col in ("reported_at", "resolved_at"):
        df[col] = pd.to_datetime(df[col])
    df["sev_score"] = df["severity"].map(SEVERITY_SCORE)
    df["hour"] = df["reported_at"].dt.hour
    df["weekday"] = df["reported_at"].dt.day_name()
    df["date"] = df["reported_at"].dt.normalize()
    df["resolution_hrs"] = (df["resolved_at"] - df["reported_at"]).dt.total_seconds() / 3600
    return df


def add_report(category: str, location: str, severity: str, description: str,
               status: str = "Reported") -> str:
    dlat, dlon = LOCATIONS[location]
    rng = np.random.default_rng()
    rid = uuid.uuid4().hex[:8].upper()
    row = pd.DataFrame([{
        "id": rid, "reported_at": pd.Timestamp.now().floor("min"),
        "category": category, "group": CATEGORIES[category], "location": location,
        "lat": BASE_LAT + dlat + rng.normal(0, 0.00012),
        "lon": BASE_LON + dlon + rng.normal(0, 0.00012),
        "severity": severity, "status": status,
        "description": description.strip() or f"{category} reported near {location}",
        "resolved_at": pd.NaT,
    }], columns=COLUMNS)
    row.to_csv(DATA_FILE, mode="a", header=not DATA_FILE.exists(), index=False)
    return rid


def update_status(report_id: str, new_status: str) -> None:
    df = pd.read_csv(DATA_FILE, parse_dates=["reported_at", "resolved_at"])
    m = df["id"] == report_id
    df.loc[m, "status"] = new_status
    df.loc[m, "resolved_at"] = pd.Timestamp.now().floor("min") if new_status == "Resolved" else pd.NaT
    df.to_csv(DATA_FILE, index=False)
