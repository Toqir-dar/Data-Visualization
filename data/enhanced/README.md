# Enhanced / redesigned dataset (synthetic)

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

- Stations: 36
- Renters: 20000 (12000 registered, 8000 casual)
- Trips: 99,552 (target ~100k sample across 2011–2012)
- Date range in trips: 2011-01-01 → 2012-12-31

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
