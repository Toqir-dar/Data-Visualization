# Module 3 / Part C — Bike Sharing SQL

Open [Bike_Sharing.sqlite](Bike_Sharing.sqlite) in DB Browser for SQLite or another
SQLite client. Under **Execute SQL**, open [Analytics_Queries.sql](Analytics_Queries.sql).
Run a selected statement, including its `WITH` clause, or run the whole file against
the supplied database. The schema uses `IF NOT EXISTS`; rerunning it does not reload
or duplicate records. Enable `PRAGMA foreign_keys = ON` in any new editing session.

For a quick demonstration, run `kpi_totals`, `check_totals`, `check_coverage`, then
`q12_staffing`. The exported [results](results/) include the headline totals, two
checks, 14 analytical outputs for the 12 questions, and one separate synthetic
example. See [the findings](../report/md/Part_C_Findings.md) for interpretation and
operational recommendations.

Headline totals from [kpi_totals.csv](results/kpi_totals.csv):

| Total | Value | Source |
| --- | ---: | --- |
| Days | 731 | Official daily file |
| Hourly records | 17,379 | Official hourly file |
| Casual rentals | 620,017 | Official daily file |
| Registered rentals | 2,672,662 | Official daily file |
| All rentals | 3,292,679 | Official daily file |
| Stations | 36 | Synthetic redesign |
| Renters | 20,000 | Synthetic redesign |
| Synthetic trips | 99,552 | Synthetic redesign |

Do not add the official rental totals to the synthetic trip totals.

## Rebuild from the project root

Use Python 3.10+, pandas and SQLite 3.37+ (for `STRICT` tables). The supplied database
was built with Python 3.14.7, pandas 3.0.6 and SQLite 3.50.4. The standalone Q6 query
needs SQLite math functions; the Python runner supplies `sqrt` if missing.

```powershell
python -m pip install pandas
python scripts/run_part_c.py
```

The `.sql` file alone creates empty tables in a new database. The
[loader](../scripts/run_part_c.py) reads its schema and runs parameterized inserts:

1. Read `data/processed/day_clean.csv` and `hour_clean.csv` from Part B. These are
   the cleaned 2011–2012 daily and hourly files from the [UCI Bike Sharing Dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset).
   Neither the raw files nor the prepared CSVs are modified.
2. Load calendar dates from the daily frame and distinct weather codes from **both**
   frames. Insert the two observation tables with foreign keys enabled.
3. Load `data/enhanced/stations.csv`, `renters.csv` and `trips.csv` into independent
   demo tables. If `data_source` is absent, the loader writes the synthetic marker.
   Trip times are stored as ISO timestamps so overnight rides sort correctly.
   Do not append trips or their station-hour summary to official demand.
4. Execute each `-- result: name` block, compare the outputs to pandas, then
   write `results/name.csv` and replace the database. Close other SQLite clients
   before rebuilding. The loader builds a fresh database, so save any personal
   queries or schema changes outside that file.

## Schema and relationships

SQLite stores ISO dates and timestamps as `TEXT`, codes and counts as `INTEGER`,
and continuous measurements, coordinates and proportions as `REAL`.

| Table | Rows | Primary key | Meaning and references |
| --- | ---: | --- | --- |
| `calendar` | 731 | `dteday` | One date; month, year, weekday, season and day type shared by both files |
| `weather` | 4 | `weathersit` | Weather code and its Part B label; code 4 occurs only hourly |
| `daily` | 731 | `instant` | One observation per unique `dteday`; references calendar and weather |
| `hourly` | 17,379 | `instant` | One observation per unique `(dteday, hr)`; references calendar and weather |
| `stations` | 36 | `station_id` | Synthetic station name, zone, coordinates and capacity |
| `renters` | 20,000 | `renter_id` | Synthetic member type, home zone and nullable signup year |
| `trips` | 99,552 | `ride_id` | Synthetic ride; references a renter and two stations (origin and destination) |

`day_clean` and `hour_clean` are views that restore every prepared CSV field by
joining the two lookups. Calendar fields are shared, but weather measurements
belong to their own time interval. Each observation has nonnegative rider counts
and `cnt = casual + registered`. `instant` is local to each source, **not** a join
key between files. The coverage check first rolls hours up to dates. Never add
the two grains or sum daily counts after joining them to individual hours.

The trip demo stores station details and member type once in their corresponding
tables. Its `data_source` constraint requires the synthetic marker. The timestamps
are simulated and must not be treated as real customer histories.

## Verification and SQL features

- Reconstructed rows match all 28 daily and 30 hourly columns in pandas, ordered
  by source ID. Both files report **620,017 casual + 2,672,662 registered = 3,292,679**
  rentals. No dates disagree on any of these three counts.
- There are **165 absent hour slots on 76 dates**. Hourly means use observed
  records only. No data were filled with zero; missing weather-group means are NULL.
- The loader checks foreign keys and database integrity, plus grouped averages,
  medians, hourly profiles, correlations, annual growth, the high-demand cutoff,
  user mix and staffing ranks against pandas. A mismatch stops the rebuild.
- Join examples: Q2, Q5, Q8 and the zone demo. Subqueries: the daily reconciliation,
  Q10’s denominator and Q12’s ranked hours. Q12 uses `HAVING` before ranking and
  `WHERE` after ranking. Q3 and Q5 include `COUNT`, `AVG`, `MIN` and `MAX`;
  Q1 and Q11 use `SUM` to calculate rental-weighted shares.

