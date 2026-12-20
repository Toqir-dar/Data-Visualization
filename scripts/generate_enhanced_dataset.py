"""
Generate a redesigned trip-level dataset with locations and renter IDs.

IMPORTANT
- data/raw/ is never modified.
- Trips are SYNTHETIC, derived from hour.csv demand patterns for analytics redesign
  (supervisor feedback: add ride/location/renter identifiers).
- Not official Capital Bikeshare trip history.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "enhanced"
RNG = np.random.default_rng(42)

# Representative D.C. Capital Bikeshare-style stations (lat/lng approx.)
STATIONS = [
    ("ST001", "Massachusetts Ave & Dupont Circle", 38.9097, -77.0434, 35, "Northwest"),
    ("ST002", "15th & P St NW", 38.9097, -77.0346, 23, "Northwest"),
    ("ST003", "14th & V St NW", 38.9178, -77.0321, 19, "Northwest"),
    ("ST004", "Columbia Rd & Belmont St NW", 38.9207, -77.0436, 15, "Northwest"),
    ("ST005", "Adams Mill & Columbia Rd NW", 38.9229, -77.0424, 17, "Northwest"),
    ("ST006", "Calvert St & Woodley Pl NW", 38.9236, -77.0509, 19, "Northwest"),
    ("ST007", "Connecticut Ave & R St NW", 38.9127, -77.0457, 23, "Northwest"),
    ("ST008", "17th & K St NW", 38.9028, -77.0391, 31, "Downtown"),
    ("ST009", "18th & M St NW", 38.9054, -77.0419, 27, "Downtown"),
    ("ST010", "15th & Constitution Ave NW", 38.8923, -77.0335, 23, "Downtown"),
    ("ST011", "Jefferson Memorial", 38.8814, -77.0365, 35, "National Mall"),
    ("ST012", "Lincoln Memorial", 38.8893, -77.0502, 27, "National Mall"),
    ("ST013", "Smithsonian / Independence Ave", 38.8882, -77.0281, 31, "National Mall"),
    ("ST014", "Union Station / Columbus Circle", 38.8970, -77.0063, 43, "Northeast"),
    ("ST015", "1st & M St NE", 38.9057, -77.0056, 19, "Northeast"),
    ("ST016", "Eastern Market / 7th & C St SE", 38.8860, -76.9960, 23, "Southeast"),
    ("ST017", "8th & D St SE", 38.8850, -76.9949, 15, "Southeast"),
    ("ST018", "Potomac Ave & 8th St SE", 38.8767, -76.9944, 15, "Southeast"),
    ("ST019", "Waterfront / Maine Ave SW", 38.8820, -77.0245, 23, "Southwest"),
    ("ST020", "L'Enfant Plaza / 7th & D St SW", 38.8847, -77.0230, 27, "Southwest"),
    ("ST021", "Georgetown / Wisconsin & M St", 38.9051, -77.0629, 23, "Georgetown"),
    ("ST022", "34th & M St NW", 38.9052, -77.0677, 15, "Georgetown"),
    ("ST023", "Foggy Bottom / 23rd & I St NW", 38.9008, -77.0503, 19, "West End"),
    ("ST024", "GWU / 21st & I St NW", 38.9008, -77.0468, 23, "West End"),
    ("ST025", "Thomas Circle / 14th & M St NW", 38.9057, -77.0319, 27, "Downtown"),
    ("ST026", "Metro Center / 12th & G St NW", 38.8983, -77.0278, 31, "Downtown"),
    ("ST027", "Gallery Place / 7th & F St NW", 38.8974, -77.0223, 27, "Downtown"),
    ("ST028", "Navy Yard / 1st & N St SE", 38.8748, -77.0059, 23, "Southeast"),
    ("ST029", "Capitol South / 1st & C St SE", 38.8854, -77.0059, 19, "Capitol Hill"),
    ("ST030", "Supreme Court / 1st & E St NE", 38.8900, -77.0047, 15, "Capitol Hill"),
    ("ST031", "Convention Center / 7th & K St NW", 38.9023, -77.0220, 23, "Downtown"),
    ("ST032", "U St / 13th & U St NW", 38.9169, -77.0298, 19, "Northwest"),
    ("ST033", "Shaw / 7th & T St NW", 38.9156, -77.0220, 15, "Northwest"),
    ("ST034", "NoMa / 1st & N St NE", 38.9072, -77.0057, 19, "Northeast"),
    ("ST035", "Brookland / Michigan Ave NE", 38.9335, -76.9980, 15, "Northeast"),
    ("ST036", "Van Ness / Connecticut Ave NW", 38.9445, -77.0630, 15, "Northwest"),
]


def _stable_id(prefix: str, key: str, width: int = 8) -> str:
    digest = hashlib.md5(key.encode("utf-8")).hexdigest()[:width].upper()
    return f"{prefix}{digest}"


def build_stations() -> pd.DataFrame:
    rows = []
    for sid, name, lat, lng, cap, zone in STATIONS:
        rows.append(
            {
                "station_id": sid,
                "station_name": name,
                "latitude": lat,
                "longitude": lng,
                "dock_capacity": cap,
                "zone": zone,
                "is_tourist_area": int(zone in {"National Mall", "Georgetown", "Downtown"}),
            }
        )
    return pd.DataFrame(rows)


def build_renters(n_registered: int = 12000, n_casual: int = 8000) -> pd.DataFrame:
    rows = []
    for i in range(1, n_registered + 1):
        rows.append(
            {
                "renter_id": f"R{i:05d}",
                "member_type": "registered",
                "signup_year": int(RNG.choice([2010, 2011, 2012], p=[0.25, 0.45, 0.30])),
                "home_zone": str(RNG.choice([s[5] for s in STATIONS])),
            }
        )
    for i in range(1, n_casual + 1):
        rows.append(
            {
                "renter_id": f"C{i:05d}",
                "member_type": "casual",
                "signup_year": None,
                "home_zone": str(RNG.choice([s[5] for s in STATIONS])),
            }
        )
    return pd.DataFrame(rows)


def _station_weights(hour: int, workingday: int, member_type: str, stations: pd.DataFrame) -> np.ndarray:
    """Bias start stations by commute vs leisure patterns."""
    zones = stations["zone"].to_numpy()
    tourist = stations["is_tourist_area"].to_numpy()
    w = np.ones(len(stations), dtype=float)

    if member_type == "registered" and workingday == 1 and hour in {7, 8, 9}:
        w *= np.where(np.isin(zones, ["Northwest", "Northeast", "West End", "Capitol Hill"]), 2.2, 1.0)
        w *= np.where(np.isin(zones, ["Downtown", "Southwest"]), 1.6, 1.0)
    elif member_type == "registered" and workingday == 1 and hour in {16, 17, 18, 19}:
        w *= np.where(np.isin(zones, ["Downtown", "Southwest", "National Mall"]), 2.0, 1.0)
    elif member_type == "casual":
        w *= np.where(tourist == 1, 2.4, 1.0)
        if hour >= 10 and hour <= 18:
            w *= np.where(np.isin(zones, ["National Mall", "Georgetown"]), 1.8, 1.0)
    else:
        w *= 1.0 + 0.3 * tourist

    return w / w.sum()


def _pick_end_station(start_idx: int, n: int) -> int:
    """Prefer a different station; allow same-station rarely."""
    if RNG.random() < 0.04:
        return start_idx
    choices = [i for i in range(n) if i != start_idx]
    return int(RNG.choice(choices))


def build_trips(
    hour: pd.DataFrame,
    stations: pd.DataFrame,
    renters: pd.DataFrame,
    target_trips: int = 100_000,
) -> pd.DataFrame:
    """Sample synthetic trips proportional to hourly cnt (casual/registered mix preserved)."""
    total_cnt = int(hour["cnt"].sum())
    # Probability that each rental becomes a synthetic trip row
    keep_p = min(1.0, target_trips / max(total_cnt, 1))

    reg_ids = renters.loc[renters["member_type"] == "registered", "renter_id"].to_numpy()
    cas_ids = renters.loc[renters["member_type"] == "casual", "renter_id"].to_numpy()
    n_stations = len(stations)

    records: list[dict] = []
    trip_seq = 0

    for row in hour.itertuples(index=False):
        # Expected samples this hour
        n_cas = int(RNG.binomial(int(row.casual), keep_p))
        n_reg = int(RNG.binomial(int(row.registered), keep_p))
        if n_cas + n_reg == 0:
            continue

        date = pd.Timestamp(row.dteday)
        for member_type, n_trips in (("casual", n_cas), ("registered", n_reg)):
            if n_trips <= 0:
                continue
            weights = _station_weights(int(row.hr), int(row.workingday), member_type, stations)
            start_idxs = RNG.choice(n_stations, size=n_trips, p=weights)
            pool = cas_ids if member_type == "casual" else reg_ids

            for start_idx in start_idxs:
                end_idx = _pick_end_station(int(start_idx), n_stations)
                minute = int(RNG.integers(0, 60))
                start_ts = date + pd.Timedelta(hours=int(row.hr), minutes=minute)
                # Casual rides tend to last longer
                if member_type == "casual":
                    duration_min = float(np.clip(RNG.lognormal(mean=3.0, sigma=0.55), 8, 180))
                else:
                    duration_min = float(np.clip(RNG.lognormal(mean=2.4, sigma=0.45), 5, 90))
                end_ts = start_ts + pd.Timedelta(minutes=duration_min)

                trip_seq += 1
                ride_id = f"TRP{trip_seq:07d}"
                renter_id = str(RNG.choice(pool))
                bike_id = f"BK{int(RNG.integers(1, 2501)):04d}"
                start = stations.iloc[int(start_idx)]
                end = stations.iloc[int(end_idx)]

                records.append(
                    {
                        "ride_id": ride_id,
                        "renter_id": renter_id,
                        "bike_id": bike_id,
                        "member_type": member_type,
                        "start_station_id": start["station_id"],
                        "end_station_id": end["station_id"],
                        "start_station_name": start["station_name"],
                        "end_station_name": end["station_name"],
                        "start_latitude": start["latitude"],
                        "start_longitude": start["longitude"],
                        "end_latitude": end["latitude"],
                        "end_longitude": end["longitude"],
                        "start_zone": start["zone"],
                        "end_zone": end["zone"],
                        "started_at": start_ts.strftime("%Y-%m-%d %H:%M:%S"),
                        "ended_at": end_ts.strftime("%Y-%m-%d %H:%M:%S"),
                        "duration_min": round(duration_min, 1),
                        "dteday": row.dteday,
                        "hr": int(row.hr),
                        "season": int(row.season),
                        "yr": int(row.yr),
                        "mnth": int(row.mnth),
                        "weekday": int(row.weekday),
                        "workingday": int(row.workingday),
                        "holiday": int(row.holiday),
                        "weathersit": int(row.weathersit),
                        "temp": float(row.temp),
                        "atemp": float(row.atemp),
                        "hum": float(row.hum),
                        "windspeed": float(row.windspeed),
                        "data_source": "synthetic_enhanced_from_hour_csv",
                    }
                )

    trips = pd.DataFrame.from_records(records)
    return trips


def build_station_hour_summary(trips: pd.DataFrame) -> pd.DataFrame:
    """Analytics-ready rollup: demand by start station and hour."""
    g = (
        trips.groupby(["dteday", "hr", "start_station_id", "start_station_name", "start_zone", "member_type"], as_index=False)
        .agg(
            trips=("ride_id", "count"),
            avg_duration_min=("duration_min", "mean"),
            unique_renters=("renter_id", "nunique"),
        )
    )
    g["avg_duration_min"] = g["avg_duration_min"].round(2)
    return g


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hour = pd.read_csv(RAW / "hour.csv")

    stations = build_stations()
    renters = build_renters()
    trips = build_trips(hour, stations, renters, target_trips=100_000)
    station_hour = build_station_hour_summary(trips)

    stations.to_csv(OUT / "stations.csv", index=False)
    renters.to_csv(OUT / "renters.csv", index=False)
    trips.to_csv(OUT / "trips.csv", index=False)
    station_hour.to_csv(OUT / "station_hour_summary.csv", index=False)

    readme = OUT / "README.md"
    readme.write_text(
        f"""# Enhanced / redesigned dataset (synthetic)

This folder is a **supervisor-driven redesign** of the UCI aggregate files.

## Why

`day.csv` / `hour.csv` only give city-wide counts. Adding **ride IDs**, **renter IDs**, and **station locations** unlocks station heatmaps, OD flows, duration analysis, and rebalancing-style analytics.

## Important

| Item | Detail |
| --- | --- |
| Raw files | Unchanged in `data/raw/` |
| Nature | **Synthetic** trips sampled from `hour.csv` demand patterns |
| Not official | Not real Capital Bikeshare trip-history exports |
| Flag | `data_source = synthetic_enhanced_from_hour_csv` on every trip |

## Tables

| File | Grain | Key columns |
| --- | --- | --- |
| `stations.csv` | 1 row = station | `station_id`, name, lat/lng, capacity, zone |
| `renters.csv` | 1 row = renter | `renter_id`, `member_type`, signup_year, home_zone |
| `trips.csv` | 1 row = ride | `ride_id`, `renter_id`, `bike_id`, start/end station + coords, times, duration, weather/calendar |
| `station_hour_summary.csv` | station × hour × member_type | trip counts, avg duration, unique renters |

## Scale generated

- Stations: {len(stations)}
- Renters: {len(renters)} ({(renters.member_type=='registered').sum()} registered, {(renters.member_type=='casual').sum()} casual)
- Trips: {len(trips):,} (target ~100k sample across 2011–2012)
- Date range in trips: {trips['dteday'].min()} → {trips['dteday'].max()}

## New analytics unlocked

1. Top start/end stations and zones
2. Origin–destination (OD) flows between zones
3. Trip duration by member type / hour / weather
4. Repeat-renter behaviour (`renter_id`)
5. Bike utilization (`bike_id`)
6. Station-hour demand for staffing / rebalancing hypotheses
7. Map visuals using latitude / longitude

## Regenerate

```bash
py -3 scripts/generate_enhanced_dataset.py
```
""",
        encoding="utf-8",
    )

    print("Wrote enhanced dataset to", OUT)
    print("stations", len(stations), "| renters", len(renters), "| trips", len(trips))


if __name__ == "__main__":
    main()
