"""Build the Part C SQLite submission and check its results against Part B."""
from contextlib import closing
from pathlib import Path
import math
import re
import sqlite3
import tempfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DATA = ROOT / "data"
DATABASE = SQL / "Bike_Sharing.sqlite"


def load(db, table, frame):
    """Use the declared SQL schema instead of allowing pandas to replace constraints."""
    columns = [row[1] for row in db.execute(f"PRAGMA table_info({table})")]
    records = frame[columns].astype(object)
    records = records.where(records.notna(), None)
    placeholders = ", ".join("?" for _ in columns)
    db.executemany(
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
        records.itertuples(index=False, name=None),
    )
    count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    if count != len(frame):
        raise ValueError(f"{table}: received {count} of {len(frame)} rows")
    print(f"{table}: {count:,} rows")


def load_synthetic(db):
    # Project the normalized fields, avoiding repeated station / weather descriptions.
    for table in ("stations", "renters"):
        load(db, table, pd.read_csv(DATA / "enhanced" / f"{table}.csv"))
    cols = [col[1] for col in db.execute("PRAGMA table_info(trips)")]
    trips = pd.read_csv(DATA / "enhanced/trips.csv")
    # Current trip exports omit the synthetic marker and use DD/MM/YYYY times.
    if "data_source" not in trips.columns:
        trips["data_source"] = "synthetic_enhanced_from_hour_csv"
    for field in ("started_at", "ended_at"):
        trips[field] = pd.to_datetime(trips[field], dayfirst=True).dt.strftime("%Y-%m-%d %H:%M:%S")
    missing = [col for col in cols + ["member_type"] if col not in trips.columns]
    if missing:
        raise ValueError(f"trips.csv is missing {missing}")
    load(db, "trips", trips)
    joined = pd.read_sql_query(
        "SELECT ride_id, member_type FROM trips JOIN renters USING (renter_id)", db
    )
    pd.testing.assert_series_equal(
        joined.set_index("ride_id").member_type.sort_index(),
        trips.set_index("ride_id").member_type.sort_index(),
    )


def verify(db, day, hour, answers):
    # Check every source column after reconstructing both grains, not just the grand total.
    for grain, source in (("day", day), ("hour", hour)):
        restored = pd.read_sql_query(f"SELECT * FROM {grain}_clean ORDER BY instant", db)
        pd.testing.assert_frame_equal(
            restored[source.columns], source.sort_values("instant").reset_index(drop=True),
            check_dtype=False, check_exact=True,
        )
        totals = answers["check_totals"].set_index("grain").loc[grain]
        for field in ("casual", "registered", "cnt"):
            if totals["rentals" if field == "cnt" else field] != source[field].sum():
                raise ValueError(f"{grain}: {field} total differs from Pandas")
    kpis = answers["kpi_totals"].iloc[0]
    expected = {
        "total_days": len(day),
        "total_hourly_records": len(hour),
        "total_casual": int(day.casual.sum()),
        "total_registered": int(day.registered.sum()),
        "total_rentals": int(day.cnt.sum()),
        "total_stations": db.execute("SELECT COUNT(*) FROM stations").fetchone()[0],
        "total_renters": db.execute("SELECT COUNT(*) FROM renters").fetchone()[0],
        "total_casual_renters": db.execute(
            "SELECT COUNT(*) FROM renters WHERE member_type = 'casual'"
        ).fetchone()[0],
        "total_registered_renters": db.execute(
            "SELECT COUNT(*) FROM renters WHERE member_type = 'registered'"
        ).fetchone()[0],
        "total_synthetic_trips": db.execute("SELECT COUNT(*) FROM trips").fetchone()[0],
        "total_casual_trips": db.execute(
            "SELECT COUNT(*) FROM trips AS t JOIN renters AS r USING (renter_id) "
            "WHERE r.member_type = 'casual'"
        ).fetchone()[0],
        "total_registered_trips": db.execute(
            "SELECT COUNT(*) FROM trips AS t JOIN renters AS r USING (renter_id) "
            "WHERE r.member_type = 'registered'"
        ).fetchone()[0],
    }
    for field, value in expected.items():
        if int(kpis[field]) != value:
            raise ValueError(f"KPI {field}: {kpis[field]} != {value}")
    if int(kpis.total_casual) + int(kpis.total_registered) != int(kpis.total_rentals):
        raise ValueError("Casual and registered totals do not add to total rentals")
    if int(kpis.total_casual_trips) + int(kpis.total_registered_trips) != int(kpis.total_synthetic_trips):
        raise ValueError("Synthetic trip totals do not add up")
    coverage = answers["check_coverage"].iloc[0]
    if coverage.mismatched_days or coverage.missing_hours != len(day) * 24 - len(hour):
        raise ValueError("Hourly observations do not reconcile to the daily data")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Unmatched foreign keys")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity check failed")

    def compare(result, key, field, expected, tolerance=0.00501):
        actual = answers[result].set_index(key)[field].sort_index()
        pd.testing.assert_series_equal(
            actual, expected.sort_index(), check_names=False, check_dtype=False,
            check_exact=False, rtol=0, atol=tolerance, obj=f"{result}.{field}",
        )

    for result, key in [("q02_month", "mnth"), ("q02_season", "season_label"),
                        ("q03_weekdays", "weekday_label"), ("q04_day_types", "day_type"),
                        ("q06_temperature_bands", "temp_band"), ("q09_growth", "year")]:
        compare(result, key, "mean_daily", day.groupby(key).cnt.mean())
    compare("q04_day_types", "day_type", "median_daily", day.groupby("day_type").cnt.median())
    weather = day.groupby("weathersit").cnt.mean().reindex(sorted(hour.weathersit.unique()))
    compare("q05_weather", "weathersit", "mean_daily", weather)
    for field, column in [("temp_r", "temp_c"), ("feels_like_r", "atemp_c")]:
        observed = answers["q06_correlations"].iloc[0][field]
        if not math.isclose(observed, day[column].corr(day.cnt), abs_tol=5.01e-7):
            raise ValueError(f"{column}: SQL and Pandas correlations disagree")
    compare("q07_hours", "hr", "mean_hourly", hour.groupby("hr").cnt.mean())
    for flag, field in [(1, "working_mean"), (0, "nonworking_mean")]:
        profile = hour[hour.workingday == flag].groupby("hr").cnt.mean()
        compare("q08_hour_profile", "hr", field, profile)
        schedule = "Working" if flag else "Non-working"
        picks = answers["q12_staffing"]
        eligible = hour[hour.workingday == flag].groupby("hr").size() >= 100
        expected = profile[eligible].rank(method="dense", ascending=False)
        if set(picks.loc[picks.schedule == schedule, "hr"]) != set(expected[expected <= 3].index):
            raise ValueError(f"Unexpected peak hours for {schedule}")
    annual = day.groupby("year").cnt.sum()
    compare("q09_growth", "year", "total_growth_pct", annual.pct_change() * 100)
    threshold = day.cnt.quantile(0.9)
    high = answers["q10_high_demand"]
    if not high.p90.eq(threshold).all():
        raise ValueError("SQL and Pandas P90 disagree")
    for dimension, key in [("season", "season_label"), ("weather", "weathersit_label"),
                           ("day_type", "day_type")]:
        actual = high[high.dimension == dimension].set_index("category").high_days
        expected = day.cnt.ge(threshold).groupby(day[key]).sum()
        pd.testing.assert_series_equal(actual.sort_index(), expected.sort_index(), check_names=False)
    seasonal = day.groupby("season_label")[["registered", "cnt"]].sum()
    compare("q11_season_mix", "season_label", "registered_pct", seasonal.registered / seasonal.cnt * 100)
    if answers["demo_zone_flows"].simulated_trips.sum() != db.execute("SELECT COUNT(*) FROM trips").fetchone()[0]:
        raise ValueError("Synthetic joins lost or duplicated trips")


def main():
    day = pd.read_csv(DATA / "processed/day_clean.csv")
    hour = pd.read_csv(DATA / "processed/hour_clean.csv")
    weather = pd.concat([day, hour], ignore_index=True)[["weathersit", "weathersit_label"]]
    script = (SQL / "Analytics_Queries.sql").read_text(encoding="utf-8")
    schema, *parts = re.split(r"^-- result: (\w+)\s*$", script, flags=re.MULTILINE)
    # Build separately so a validation failure leaves the previous submission intact.
    with tempfile.TemporaryDirectory(dir=SQL) as work:
        staging = Path(work) / DATABASE.name
        with closing(sqlite3.connect(staging)) as db:
            if not db.execute("SELECT 1 FROM pragma_function_list WHERE name='sqrt'").fetchone():
                db.create_function("sqrt", 1, math.sqrt)
            db.executescript(schema)
            with db:
                load(db, "calendar", day)
                load(db, "weather", weather.drop_duplicates())
                load(db, "daily", day)
                load(db, "hourly", hour)
                load_synthetic(db)
            answers = {
                name: pd.read_sql_query(query, db)
                for name, query in zip(parts[::2], parts[1::2], strict=True)
            }
            verify(db, day, hour, answers)
        results = SQL / "results"
        results.mkdir(exist_ok=True)
        for name, frame in answers.items():
            frame.to_csv(results / f"{name}.csv", index=False, lineterminator="\n")
        staging.replace(DATABASE)
    print(answers["check_totals"].to_string(index=False))
    print(answers["check_coverage"].to_string(index=False))
    print(answers["kpi_totals"].T.rename(columns={0: "total"}).to_string())
    print(f"Verified {DATABASE.name}; exported {len(answers)} results to sql/results.")


if __name__ == "__main__":
    main()
