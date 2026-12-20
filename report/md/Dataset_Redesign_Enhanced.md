# Dataset redesign — locations & renter IDs

**Group 02** | Bike Sharing Demand & Mobility Analytics  
**Trigger:** Supervisor feedback to enhance the dataset for richer analytics  

---

## 1. Problem with the original design

| Original file | Grain | Limitation |
| --- | --- | --- |
| `day.csv` | 1 row = 1 city-day | No stations, no riders, no trips |
| `hour.csv` | 1 row = 1 city-hour | Same — only aggregate `casual` / `registered` / `cnt` |

You can answer “when is city demand high?” but **not**:

- which stations are hotspots  
- where rides start and end  
- how long rides last  
- which renters ride repeatedly  
- whether a dock area needs rebalancing  

---

## 2. Redesigned schema

Raw files stay in `data/raw/`. New tables live in `data/enhanced/`.

```text
stations 1───* trips *───1 renters
              │
              └── bike_id (asset attribute on trip)
```

### 2.1 `stations.csv`

| Column | Meaning |
| --- | --- |
| `station_id` | Location key (e.g. ST014) |
| `station_name` | Human-readable dock name |
| `latitude`, `longitude` | Map coordinates |
| `dock_capacity` | Approx. docks at station |
| `zone` | Area label (Downtown, National Mall, …) |
| `is_tourist_area` | 1/0 helper for leisure vs commute bias |

### 2.2 `renters.csv`

| Column | Meaning |
| --- | --- |
| `renter_id` | Person key (`R#####` registered, `C#####` casual) |
| `member_type` | `registered` or `casual` |
| `signup_year` | For members only (synthetic) |
| `home_zone` | Preferred zone (synthetic) |

### 2.3 `trips.csv` (ride-level fact table)

| Column | Meaning |
| --- | --- |
| `ride_id` | Unique trip ID |
| `renter_id` | Who rented |
| `bike_id` | Which bike |
| `member_type` | casual / registered |
| `start_station_id` / `end_station_id` | OD locations |
| `start_*` / `end_*` name, lat, lng, zone | Location attributes |
| `started_at` / `ended_at` | Timestamps |
| `duration_min` | Trip length |
| calendar + weather fields | Joined from the source hour row |
| `data_source` | Always `synthetic_enhanced_from_hour_csv` |

### 2.4 `station_hour_summary.csv`

Ready-made rollup for dashboards: trips, average duration, unique renters by station × hour × member type.

---

## 3. Honesty / methodology

Trips are **synthetic**, sampled from `hour.csv` so that:

- busy hours produce more rides  
- casual vs registered mix follows the hour’s `casual` / `registered` counts  
- start stations are biased toward commute zones for registered peak hours and tourist zones for casual riders  

This is **not** official Capital Bikeshare trip history. It is an analytics redesign layer for the course project, as recommended by the supervisor. Do not invent these IDs inside `data/raw/`.

---

## 4. New analytics unlocked

1. **Top stations** — starts/ends by `station_id`  
2. **Zone OD matrix** — `start_zone` → `end_zone` flows  
3. **Duration analysis** — by hour, weather, member type  
4. **Renter behaviour** — trips per `renter_id`, repeat riders  
5. **Bike utilization** — rides per `bike_id`  
6. **Map visuals** — scatter/heatmap with lat/lng  
7. **Station-hour staffing** — from `station_hour_summary.csv`  
8. **SQL joins** — real keys (`ride_id`, `renter_id`, `station_id`) for Part C  

---

## 5. How to regenerate

```bash
py -3 data/enhanced/generate_enhanced_dataset.py
```

---

## 6. Suggested next use in Parts B–E

- **Part B:** EDA on `trips.csv` + maps/OD charts (keep aggregate questions on raw files too)  
- **Part C:** Tables `stations`, `renters`, `trips` with PK/FK  
- **Part D/E:** Station and zone slicers; duration KPIs; OD visuals  
