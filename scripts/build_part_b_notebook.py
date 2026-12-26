"""Assemble Part_B_Data_Preparation_EDA.ipynb with full Module 2 content."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "notebooks" / "Part_B_Data_Preparation_EDA.ipynb"


def md(source: str) -> dict:
    lines = source.strip("\n").split("\n")
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [ln + "\n" for ln in lines[:-1]] + ([lines[-1] + "\n"] if lines else []),
    }


def code(source: str) -> dict:
    lines = source.strip("\n").split("\n")
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [ln + "\n" for ln in lines[:-1]] + ([lines[-1] + "\n"] if lines else []),
    }


cells: list[dict] = []

cells.append(md(r"""
# Part B — Python, NumPy & Pandas: Data Preparation and EDA
## Group 02 | Module 2 / Assignment Part B

| Name | Roll number |
| --- | --- |
| Toqir Dar | 2024-DS-34 |
| Abdullah Amjad | 2024-DS-55 |
| Essam Bhatti | 2024-DS-10 |
| Huzaifa Muzammil | 2024-DS-47 |

**Goal:** Load raw UCI bike-sharing files, validate and clean them (raw untouched), use NumPy + Pandas for analysis, answer the 12 project questions, produce ≥10 visuals and ≥5 evidence-based findings.

**Also used:** enhanced redesign tables in `data/enhanced/` (stations / trips) for merge/join demos and location analytics — clearly labeled synthetic.
"""))

cells.append(md(r"""
## B0. Setup and project paths

Preserve originals under `data/raw/`. Write cleaned outputs to `data/processed/` and figures to `report/figures/`.
"""))

cells.append(code(r"""
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore", category=FutureWarning)
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.figsize"] = (9, 4.5)
plt.rcParams["axes.titlesize"] = 12

ROOT = Path("..").resolve()
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
ENHANCED = ROOT / "data" / "enhanced"
FIG = ROOT / "report" / "figures"
PROCESSED.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

SEASON_MAP = {1: "Winter", 2: "Spring", 3: "Summer", 4: "Fall"}
YR_MAP = {0: 2011, 1: 2012}
WEEKDAY_MAP = {0: "Sun", 1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat"}
WEATHER_MAP = {
    1: "Clear / Partly cloudy",
    2: "Mist / Cloudy",
    3: "Light rain / snow",
    4: "Heavy rain / snow / fog",
}

print("ROOT:", ROOT)
print("RAW exists:", RAW.exists(), "| ENHANCED exists:", ENHANCED.exists())
"""))

cells.append(md(r"""
## B1. Reusable functions (validation, cleaning, helpers)

User-defined functions keep the notebook reproducible and avoid copy-paste.
"""))

cells.append(code(r"""
def load_raw_bike_data(raw_dir: Path):
    # Load original day/hour CSVs without modifying them on disk.
    day = pd.read_csv(raw_dir / "day.csv")
    hour = pd.read_csv(raw_dir / "hour.csv")
    return day, hour


def basic_profile(df: pd.DataFrame, name: str) -> dict:
    # Return a compact validation profile for a frame.
    return {
        "name": name,
        "rows": len(df),
        "cols": df.shape[1],
        "duplicated_rows": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum()),
        "missing_by_col": df.isna().sum().to_dict(),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
    }


def validate_ranges(df: pd.DataFrame, is_hourly: bool = False) -> pd.DataFrame:
    # Flag logically invalid rows (out-of-range codes / negative counts).
    issues = pd.DataFrame(index=df.index)
    issues["bad_season"] = ~df["season"].isin([1, 2, 3, 4])
    issues["bad_yr"] = ~df["yr"].isin([0, 1])
    issues["bad_mnth"] = ~df["mnth"].between(1, 12)
    issues["bad_weekday"] = ~df["weekday"].between(0, 6)
    issues["bad_holiday"] = ~df["holiday"].isin([0, 1])
    issues["bad_workingday"] = ~df["workingday"].isin([0, 1])
    issues["bad_weathersit"] = ~df["weathersit"].isin([1, 2, 3, 4])
    for col in ["temp", "atemp", "hum", "windspeed"]:
        issues[f"bad_{col}"] = ~df[col].between(0, 1.05)  # tiny tolerance
    for col in ["casual", "registered", "cnt"]:
        issues[f"bad_{col}"] = df[col] < 0
    issues["cnt_mismatch"] = df["cnt"] != (df["casual"] + df["registered"])
    if is_hourly:
        issues["bad_hr"] = ~df["hr"].between(0, 23)
    issues["any_issue"] = issues.any(axis=1)
    return issues


def add_labels_and_features(df: pd.DataFrame, is_hourly: bool = False) -> pd.DataFrame:
    # Cleaning/transform layer: labels, day type, denormalized weather helpers, rates.
    out = df.copy()
    out["dteday"] = pd.to_datetime(out["dteday"])
    out["season_label"] = out["season"].map(SEASON_MAP)
    out["year"] = out["yr"].map(YR_MAP)
    out["weekday_label"] = out["weekday"].map(WEEKDAY_MAP)
    out["weathersit_label"] = out["weathersit"].map(WEATHER_MAP)

    # Explicit day type (A5 risk: workingday=0 mixes weekend + holiday)
    conditions = [
        out["holiday"] == 1,
        (out["workingday"] == 0) & (out["holiday"] == 0),
        out["workingday"] == 1,
    ]
    choices = ["Holiday", "Weekend", "Working"]
    out["day_type"] = np.select(conditions, choices, default="Unknown")

    # Denormalize for communication (UCI formulas)
    # temp: (t + 8) / 47 ; atemp: (t + 16) / 66 ; hum already /100 ; wind /67
    out["temp_c"] = out["temp"] * 47.0 - 8.0
    out["atemp_c"] = out["atemp"] * 66.0 - 16.0
    out["hum_pct"] = out["hum"] * 100.0
    out["windspeed_raw"] = out["windspeed"] * 67.0

    out["casual_share"] = np.where(out["cnt"] > 0, out["casual"] / out["cnt"], np.nan)
    out["registered_share"] = np.where(out["cnt"] > 0, out["registered"] / out["cnt"], np.nan)

    # Temperature band for categorical comparison
    out["temp_band"] = pd.cut(
        out["temp_c"],
        bins=[-10, 5, 15, 25, 45],
        labels=["Cold", "Cool", "Mild", "Warm"],
    )

    if is_hourly:
        out["hour_band"] = pd.cut(
            out["hr"],
            bins=[-0.1, 5, 10, 15, 20, 23.1],
            labels=["Night", "Morning", "Midday", "Evening", "Late"],
        )
    return out


def print_profile(profile: dict) -> None:
    print(f"=== {profile['name']} ===")
    print(f"Shape: {profile['rows']} rows × {profile['cols']} cols")
    print(f"Duplicated rows: {profile['duplicated_rows']}")
    print(f"Missing cells: {profile['missing_cells']}")
    miss = {k: v for k, v in profile["missing_by_col"].items() if v}
    print("Missing by column:", miss if miss else "none")


print("Helper functions ready.")
"""))

cells.append(md(r"""
## B2. Load raw data and inspect

Raw files are read only — never overwritten.
"""))

cells.append(code(r"""
day_raw, hour_raw = load_raw_bike_data(RAW)

day_profile = basic_profile(day_raw, "day.csv (raw)")
hour_profile = basic_profile(hour_raw, "hour.csv (raw)")
print_profile(day_profile)
print()
print_profile(hour_profile)
print()
print("Daily dtypes:\n", day_raw.dtypes)
print("\nDaily describe (numeric):")
display(day_raw.describe().T)
print("Hourly sample:")
display(hour_raw.head(3))

# Before-cleaning key totals
before_stats = {
    "day_rows": len(day_raw),
    "hour_rows": len(hour_raw),
    "day_cnt_sum": int(day_raw["cnt"].sum()),
    "hour_cnt_sum": int(hour_raw["cnt"].sum()),
    "day_casual_sum": int(day_raw["casual"].sum()),
    "day_registered_sum": int(day_raw["registered"].sum()),
}
print("\nBefore-cleaning totals:", before_stats)
assert before_stats["day_cnt_sum"] == before_stats["hour_cnt_sum"], "Grain check failed: day vs hour cnt sums differ"
print("OK: day and hour cnt totals match (no double-count if using one file).")
"""))

cells.append(md(r"""
## B3. Data-quality checks (missing, duplicates, invalid ranges)
"""))

cells.append(code(r"""
day_issues = validate_ranges(day_raw, is_hourly=False)
hour_issues = validate_ranges(hour_raw, is_hourly=True)

print("Daily rows with any issue:", int(day_issues["any_issue"].sum()))
print("Hourly rows with any issue:", int(hour_issues["any_issue"].sum()))
print("\nDaily issue counts:")
print(day_issues.drop(columns=["any_issue"]).sum().sort_values(ascending=False).head(10))
print("\nHourly issue counts:")
print(hour_issues.drop(columns=["any_issue"]).sum().sort_values(ascending=False).head(12))

# Category value checks
for col, expected in [("season", {1,2,3,4}), ("weathersit", {1,2,3,4}), ("yr", {0,1})]:
    print(f"day {col} values:", sorted(day_raw[col].unique()), "| ok?", set(day_raw[col].unique()).issubset(expected))

# Missing hours relative to full calendar
expected_hours = day_raw["dteday"].nunique() * 24
print(f"\nExpected hour rows if complete: {expected_hours}; actual: {len(hour_raw)}; gap: {expected_hours - len(hour_raw)}")
"""))

cells.append(md(r"""
## B4. Clean + transform (labels, day_type, denormalized weather)

Cleaning rules documented:
1. Parse `dteday` to datetime.
2. Map coded categories to readable labels.
3. Build explicit `day_type` = Working / Weekend / Holiday.
4. Denormalize temp/atemp/hum/windspeed for stakeholder-friendly charts.
5. Add shares and temperature / hour bands.
6. Drop rows only if hard invalid (negative counts or cnt ≠ casual+registered). None expected in official files.
7. Raw CSVs remain unchanged on disk.
"""))

cells.append(code(r"""
# Remove hard-invalid rows if any (transparent rule)
day_hard = day_issues["cnt_mismatch"] | (day_raw[["casual", "registered", "cnt"]] < 0).any(axis=1)
hour_hard = hour_issues["cnt_mismatch"] | (hour_raw[["casual", "registered", "cnt"]] < 0).any(axis=1)
print("Hard-invalid daily rows removed:", int(day_hard.sum()))
print("Hard-invalid hourly rows removed:", int(hour_hard.sum()))

day = add_labels_and_features(day_raw.loc[~day_hard].copy(), is_hourly=False)
hour = add_labels_and_features(hour_raw.loc[~hour_hard].copy(), is_hourly=True)

after_stats = {
    "day_rows": len(day),
    "hour_rows": len(hour),
    "day_cnt_sum": int(day["cnt"].sum()),
    "hour_cnt_sum": int(hour["cnt"].sum()),
}
print("After-cleaning totals:", after_stats)
print("Row change day:", after_stats["day_rows"] - before_stats["day_rows"])
print("Row change hour:", after_stats["hour_rows"] - before_stats["hour_rows"])
print("cnt sum change day:", after_stats["day_cnt_sum"] - before_stats["day_cnt_sum"])

# Save processed (not raw)
day.to_csv(PROCESSED / "day_clean.csv", index=False)
hour.to_csv(PROCESSED / "hour_clean.csv", index=False)
print("Saved:", PROCESSED / "day_clean.csv")
print("Saved:", PROCESSED / "hour_clean.csv")
display(day[["dteday", "season_label", "day_type", "temp_c", "weathersit_label", "cnt"]].head())
"""))

cells.append(md(r"""
## B5. NumPy: arrays, descriptive stats, vectorized operations

Convert key measures to NumPy arrays; compute mean/min/max/std/median; use vectorized math (faster and clearer than Python loops for elementwise work).
"""))

cells.append(code(r"""
# At least two numerical fields as NumPy arrays
cnt_day = day["cnt"].to_numpy(dtype=float)
temp_c_day = day["temp_c"].to_numpy(dtype=float)
casual_day = day["casual"].to_numpy(dtype=float)
registered_day = day["registered"].to_numpy(dtype=float)

# Transparent missing / invalid handling before stats
cnt_day = cnt_day[np.isfinite(cnt_day)]
temp_c_day = temp_c_day[np.isfinite(temp_c_day)]


def describe_array(name: str, arr: np.ndarray) -> None:
    print(
        f"{name}: n={arr.size} | mean={arr.mean():.2f} | median={np.median(arr):.2f} | "
        f"min={arr.min():.2f} | max={arr.max():.2f} | std={arr.std(ddof=1):.2f}"
    )


describe_array("daily cnt", cnt_day)
describe_array("daily temp_c", temp_c_day)

# Vectorized operation 1: registered share per day (no Python for-loop)
reg_share = np.divide(
    registered_day,
    np.clip(casual_day + registered_day, 1, None),
)
print(f"Vectorized registered share — mean={reg_share.mean():.3f}, std={reg_share.std(ddof=1):.3f}")

# Vectorized operation 2: z-score of daily demand (standardization)
cnt_z = (cnt_day - cnt_day.mean()) / cnt_day.std(ddof=1)
print(f"Vectorized cnt z-score — mean≈{cnt_z.mean():.3f}, std≈{cnt_z.std(ddof=1):.3f}")
print("Why vectorized? Elementwise math on whole arrays avoids slow Python loops and matches NumPy's optimized C backend.")

# High-demand days: z > 1.5
high_mask = cnt_z > 1.5
print(f"High-demand days (z>1.5): {high_mask.sum()} of {len(cnt_z)}")
"""))

cells.append(md(r"""
## B6. Pandas toolkit — filter, sort, groupby, value_counts, pivot_table, merge

Lookup tables for labels are merged (valid relationships). Enhanced `trips` ⋈ `stations` demonstrates the supervisor redesign joins.
"""))

cells.append(code(r"""
# value_counts / filtering / sorting
print("Day type counts:")
print(day["day_type"].value_counts())
print("\nTop 5 demand days:")
display(day.sort_values("cnt", ascending=False)[["dteday", "day_type", "season_label", "weathersit_label", "cnt"]].head())

# groupby aggregation
by_month = day.groupby(["year", "mnth"], as_index=False).agg(
    total_cnt=("cnt", "sum"),
    avg_cnt=("cnt", "mean"),
    avg_temp_c=("temp_c", "mean"),
)
print("\nMonthly aggregates (sample):")
display(by_month.head())

# pivot_table: average demand by weekday × day_type
pivot_wd = day.pivot_table(values="cnt", index="weekday_label", columns="day_type", aggfunc="mean")
# reorder weekdays
order = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
pivot_wd = pivot_wd.reindex(order)
print("\nPivot: mean cnt by weekday × day_type")
display(pivot_wd.round(1))

# merge with a label lookup (documented relationship)
season_lookup = pd.DataFrame({"season": [1, 2, 3, 4], "season_name_lookup": ["Winter", "Spring", "Summer", "Fall"]})
day_merged_lookup = day.merge(season_lookup, on="season", how="left")
assert (day_merged_lookup["season_label"] == day_merged_lookup["season_name_lookup"]).all()
print("Merge check OK: season_label matches lookup table.")

# Enhanced redesign merge: trips with station attributes (if available)
if (ENHANCED / "trips.csv").exists() and (ENHANCED / "stations.csv").exists():
    trips = pd.read_csv(ENHANCED / "trips.csv")
    stations = pd.read_csv(ENHANCED / "stations.csv")
    trips_stations = trips.merge(
        stations[["station_id", "dock_capacity", "is_tourist_area"]],
        left_on="start_station_id",
        right_on="station_id",
        how="left",
        suffixes=("", "_station"),
    )
    top_starts = (
        trips_stations.groupby(["start_station_id", "start_station_name", "start_zone"], as_index=False)
        .size()
        .rename(columns={"size": "trips"})
        .sort_values("trips", ascending=False)
    )
    print("\nEnhanced merge: top start stations (synthetic trips)")
    display(top_starts.head(8))
else:
    trips_stations = None
    print("Enhanced files not found — skip station merge demo.")
"""))

# Q1-Q12 section
cells.append(md(r"""
## B7. Analytical questions Q1–Q12 (Pandas answers)

Grain reminder: daily file for calendar/weather; hourly file for time-of-day. Do not add day+hour totals.
"""))

cells.append(code(r"""
# Q1 — totals and distribution
total_cnt = int(day["cnt"].sum())
total_casual = int(day["casual"].sum())
total_reg = int(day["registered"].sum())
print("Q1 Total rentals (day grain):", total_cnt)
print(f"  Casual: {total_casual} ({total_casual/total_cnt:.1%})")
print(f"  Registered: {total_reg} ({total_reg/total_cnt:.1%})")

# Q2 — month and season
q2_season = day.groupby("season_label", as_index=False)["cnt"].agg(["mean", "sum"])
q2_month = day.groupby("mnth", as_index=False)["cnt"].mean()
print("\nQ2 Mean daily cnt by season:")
display(day.groupby("season_label")["cnt"].mean().reindex(["Winter", "Spring", "Summer", "Fall"]).round(1))
print("Q2 Mean daily cnt by month:")
display(q2_month.set_index("mnth")["cnt"].round(1))

# Q3 — weekdays
q3 = day.groupby("weekday_label")["cnt"].mean().reindex(order)
print("\nQ3 Mean cnt by weekday — high:", q3.idxmax(), round(q3.max(), 1), "| low:", q3.idxmin(), round(q3.min(), 1))
display(q3.round(1))

# Q4 — working / weekend / holiday
q4 = day.groupby("day_type")["cnt"].agg(["mean", "median", "count"])
print("\nQ4 Demand by day_type:")
display(q4.round(1))

# Q5 — weather situation
q5 = day.groupby("weathersit_label")["cnt"].mean().sort_values(ascending=False)
print("\nQ5 Mean cnt by weather (association, not causation):")
display(q5.round(1))

# Q6 — temperature association
q6_corr_temp = day["temp_c"].corr(day["cnt"])
q6_corr_atemp = day["atemp_c"].corr(day["cnt"])
print(f"\nQ6 Correlation temp_c vs cnt: {q6_corr_temp:.3f}")
print(f"Q6 Correlation atemp_c vs cnt: {q6_corr_atemp:.3f}")
display(day.groupby("temp_band", observed=True)["cnt"].mean().round(1))
"""))

cells.append(code(r"""
# Q7 — peak / low hours
q7 = hour.groupby("hr")["cnt"].mean()
print("Q7 Highest hour:", int(q7.idxmax()), "avg", round(q7.max(), 1))
print("Q7 Lowest hour:", int(q7.idxmin()), "avg", round(q7.min(), 1))
print("Note: hour.csv has fewer than 731×24 rows — peak ranks may be slightly biased.")

# Q8 — hourly profile working vs non-working
q8 = hour.groupby(["workingday", "hr"])["cnt"].mean().unstack(0)
q8.columns = ["Non-working (0)", "Working (1)"]
print("\nQ8 Hourly mean cnt (head):")
display(q8.round(1).head())

# Q9 — YoY
q9 = day.groupby("year")["cnt"].agg(["sum", "mean"])
yoy = (q9.loc[2012, "sum"] / q9.loc[2011, "sum"] - 1) * 100
print("\nQ9 Year totals:")
display(q9.round(1))
print(f"YoY change in total rentals: {yoy:.1f}% (2011–2012 only; do not over-generalize)")

# Q10 — high-demand conditions (top 10% days)
thr = day["cnt"].quantile(0.90)
high_days = day[day["cnt"] >= thr]
print(f"\nQ10 High-demand threshold (90th pct): {thr:.0f}  | days: {len(high_days)}")
print("Season mix among high days:")
print(high_days["season_label"].value_counts(normalize=True).round(3))
print("Weather mix among high days:")
print(high_days["weathersit_label"].value_counts(normalize=True).round(3))
print("Day type mix among high days:")
print(high_days["day_type"].value_counts(normalize=True).round(3))

# Q11 — registered vs casual by season
q11 = day.groupby("season_label")[["casual", "registered", "cnt"]].sum()
q11["casual_share"] = q11["casual"] / q11["cnt"]
q11["registered_share"] = q11["registered"] / q11["cnt"]
print("\nQ11 User mix by season:")
display(q11.reindex(["Winter", "Spring", "Summer", "Fall"]).round(3))

# Q12 — recommendations (printed as evidence-linked bullets; details in findings section)
print("\nQ12 Operational recommendations — see B9 findings (evidence-linked).")
"""))

cells.append(md(r"""
## B8. Exploratory visualizations (≥10)

Charts cover distributions, comparisons, relationships, and trends. Each figure is saved under `report/figures/`.
"""))

cells.append(code(r"""
figures = []

def save_fig(name: str):
    path = FIG / name
    plt.tight_layout()
    plt.savefig(path, dpi=140, bbox_inches="tight")
    figures.append(path.name)
    plt.show()
    print("Saved", path.name)

# 1 Distribution of daily demand
plt.figure()
sns.histplot(day["cnt"], bins=30, kde=True, color="#2A6F7F")
plt.title("Fig 1 — Distribution of daily total rentals (cnt)")
plt.xlabel("Daily rentals")
save_fig("fig01_daily_cnt_dist.png")

# 2 Monthly trend
plt.figure()
sns.lineplot(data=day, x="mnth", y="cnt", hue="year", marker="o", estimator="mean", errorbar=None)
plt.title("Fig 2 — Mean daily rentals by month and year")
plt.xlabel("Month")
plt.ylabel("Mean cnt")
plt.xticks(range(1, 13))
save_fig("fig02_monthly_trend.png")

# 3 Season comparison
plt.figure()
sns.barplot(data=day, x="season_label", y="cnt", order=["Winter", "Spring", "Summer", "Fall"], color="#1B3A4B", errorbar=None)
plt.title("Fig 3 — Mean daily rentals by season")
plt.ylabel("Mean cnt")
save_fig("fig03_season_bar.png")

# 4 Weekday comparison
plt.figure()
sns.barplot(data=day, x="weekday_label", y="cnt", order=order, color="#2A6F7F", errorbar=None)
plt.title("Fig 4 — Mean daily rentals by weekday")
plt.ylabel("Mean cnt")
save_fig("fig04_weekday_bar.png")

# 5 Working / weekend / holiday
plt.figure()
sns.boxplot(data=day, x="day_type", y="cnt", order=["Working", "Weekend", "Holiday"])
plt.title("Fig 5 — Demand distribution by day type")
save_fig("fig05_daytype_box.png")
"""))

cells.append(code(r"""
# 6 Weather association
plt.figure(figsize=(10, 4.5))
sns.barplot(
    data=day,
    x="weathersit_label",
    y="cnt",
    order=[WEATHER_MAP[code] for code in sorted(day["weathersit"].unique())],
    color="#4C7C8A",
    errorbar=None,
)
plt.title("Fig 6 — Mean daily rentals by weather situation (association)")
# Weather code 4 never describes a whole day, so there is no daily mean to plot.
severe_hours = int((hour["weathersit"] == 4).sum())
plt.xlabel(f"Weather situation (no day was classed heavy rain / snow / fog; it occurs in {severe_hours} hourly records)")
plt.xticks(rotation=15, ha="right")
plt.ylabel("Mean cnt")
save_fig("fig06_weather_bar.png")

# 7 Temperature relationship
plt.figure()
sns.scatterplot(data=day, x="temp_c", y="cnt", hue="season_label", alpha=0.7)
plt.title("Fig 7 — Daily rentals vs temperature (°C, denormalized)")
plt.xlabel("Temperature °C")
save_fig("fig07_temp_scatter.png")

# 8 Feeling temperature
plt.figure()
sns.regplot(data=day, x="atemp_c", y="cnt", scatter_kws={"alpha": 0.35}, line_kws={"color": "crimson"})
plt.title("Fig 8 — Feeling temperature vs daily rentals")
plt.xlabel("Feeling temperature °C")
save_fig("fig08_atemp_reg.png")

# 9 Hourly profile overall
plt.figure()
sns.lineplot(data=hour, x="hr", y="cnt", estimator="mean", errorbar=None, marker="o", color="#1B3A4B")
plt.title("Fig 9 — Mean rentals by hour of day")
plt.xlabel("Hour")
plt.xticks(range(0, 24, 2))
save_fig("fig09_hourly_profile.png")

# 10 Hourly working vs non-working
plt.figure()
sns.lineplot(
    data=hour.assign(schedule=hour["workingday"].map({1: "Working day", 0: "Non-working day"})),
    x="hr",
    y="cnt",
    hue="schedule",
    hue_order=["Working day", "Non-working day"],
    estimator="mean",
    errorbar=None,
)
plt.title("Fig 10 — Mean hourly rentals: working vs non-working days")
plt.xlabel("Hour")
plt.ylabel("Mean rentals per hour")
plt.legend(title=None)
plt.xticks(range(0, 24, 2))
save_fig("fig10_hourly_workingday.png")
"""))

cells.append(code(r"""
# 11 Casual vs registered by season (totals and shares)
USER_COLORS = {"casual": "#C45C26", "registered": "#2A78D6"}
q11_plot = day.groupby("season_label")[["casual", "registered"]].sum().reindex(["Winter", "Spring", "Summer", "Fall"])
q11_share = q11_plot.div(q11_plot.sum(axis=1), axis=0) * 100
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
(q11_plot / 1000).plot(kind="bar", stacked=True, color=USER_COLORS, ax=axes[0], rot=0, legend=False)
axes[0].set(title="Total rentals", xlabel="Season", ylabel="Rentals (thousands)")
q11_share.plot(kind="bar", stacked=True, color=USER_COLORS, ax=axes[1], rot=0, legend=False)
axes[1].set(title="Share of rentals", xlabel="Season", ylabel="Share (%)", ylim=(0, 100))
for bars in axes[1].containers:
    axes[1].bar_label(bars, fmt="%.1f%%", label_type="center", color="white")
for ax in axes:
    ax.grid(axis="x", visible=False)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, ["Casual", "Registered"], loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False)
fig.suptitle("Fig 11 — Casual vs registered rentals by season")
save_fig("fig11_user_mix_season.png")

# 12 YoY total comparison
plt.figure()
sns.barplot(data=day, x="year", y="cnt", estimator="sum", errorbar=None, color="#2A6F7F")
plt.title("Fig 12 — Total rentals by year (2011 vs 2012)")
plt.ylabel("Total cnt")
save_fig("fig12_yoy_totals.png")

# 13 Enhanced location chart (if available)
if trips_stations is not None:
    plt.figure(figsize=(9, 5))
    top8 = top_starts.head(8)
    sns.barplot(data=top8, y="start_station_name", x="trips", color="#1B3A4B")
    plt.title("Fig 13 — Top start stations (synthetic enhanced trips)")
    plt.xlabel("Trip count (sample)")
    save_fig("fig13_top_stations_enhanced.png")

    od = (
        trips_stations.groupby(["start_zone", "end_zone"], as_index=False)
        .size()
        .rename(columns={"size": "trips"})
    )
    od_pivot = od.pivot(index="start_zone", columns="end_zone", values="trips").fillna(0)
    plt.figure(figsize=(8, 6))
    sns.heatmap(od_pivot, cmap="YlGnBu", annot=False)
    plt.title("Fig 14 — Zone OD flows (synthetic enhanced trips)")
    save_fig("fig14_zone_od_heatmap.png")

print("Figures saved:", figures)
"""))

cells.append(md(r"""
### B8.1 Additional charts — remaining fields and patterns

Figs 15–23 use the official daily/hourly data. **Figs 24–25 are synthetic demonstrations only.**
All relationships are associations, not causal effects.
"""))

cells.append(code(r"""
SEASON_ORDER = ["Winter", "Spring", "Summer", "Fall"]
WEATHER_ORDER = [WEATHER_MAP[code] for code in (1, 2, 3)]  # code 4 has no daily rows
DAY_TYPE_ORDER = ["Working", "Weekend", "Holiday"]

# 15 Humidity and wind speed
# A daily mean humidity of 0% is not physically plausible, so it is left out of the humidity panel only.
valid_hum = day[day["hum_pct"] > 0]
print("Days left out of humidity panel (0% humidity):", day.loc[day["hum_pct"] == 0, "dteday"].dt.date.astype(str).tolist())
corr_hum = valid_hum["hum_pct"].corr(valid_hum["cnt"])
corr_wind = day["windspeed_raw"].corr(day["cnt"])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
for ax, frame, col, label, r in [
    (axes[0], valid_hum, "hum_pct", "Humidity (%)", corr_hum),
    (axes[1], day, "windspeed_raw", "Wind speed (dataset units × 67)", corr_wind),
]:
    sns.regplot(data=frame, x=col, y="cnt", ax=ax, color="#2A6F7F", scatter_kws={"alpha": 0.35}, line_kws={"color": "crimson"})
    ax.set(title=f"r = {r:.2f}, n = {len(frame)} days", xlabel=label, ylabel="Daily rentals")
axes[1].set_ylabel("")
fig.suptitle("Fig 15 — Humidity and wind speed vs daily rentals")
save_fig("fig15_humidity_wind.png")

# 16 Correlation heatmap
corr_labels = {
    "temp_c": "Temperature", "atemp_c": "Feeling temp.", "hum_pct": "Humidity", "windspeed_raw": "Wind speed",
    "casual": "Casual", "registered": "Registered", "cnt": "Total rentals",
}
# Same humidity rule as Fig 15: the 0% day is treated as missing.
corr = day.assign(hum_pct=day["hum_pct"].where(day["hum_pct"] > 0))[list(corr_labels)].rename(columns=corr_labels).corr()
corr_view = corr.iloc[1:, :-1]  # drop the empty first row and last column of the lower triangle
plt.figure(figsize=(8.5, 6.5))
sns.heatmap(
    corr_view, mask=np.triu(np.ones_like(corr_view, dtype=bool), k=1), annot=True, fmt=".2f", cmap="RdBu_r",
    vmin=-1, vmax=1, center=0, linewidths=1, cbar_kws={"label": "Pearson correlation"},
)
plt.grid(False)
plt.title("Fig 16 — Correlations between daily numeric fields")
save_fig("fig16_correlation_heatmap.png")
"""))

cells.append(code(r"""
# 17 Hourly profile by user type and day type
user_hour = hour.groupby(["day_type", "hr"])[["casual", "registered"]].mean()
fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), sharey=True)
for ax, day_type in zip(axes, DAY_TYPE_ORDER):
    profile = user_hour.loc[day_type]
    for user in ["registered", "casual"]:
        ax.plot(profile.index, profile[user], color=USER_COLORS[user], linewidth=2, label=user.capitalize())
    n_days = hour.loc[hour["day_type"] == day_type, "dteday"].nunique()
    ax.set(title=f"{day_type} ({n_days} days)", xlabel="Hour", xticks=range(0, 24, 4))
axes[0].set_ylabel("Mean rentals per hour")
axes[0].legend(loc="upper left")
fig.suptitle("Fig 17 — Hourly demand by user type and day type")
save_fig("fig17_hourly_user_type.png")

# 18 Weekday × hour heatmap
week_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
week_hour = hour.pivot_table(index="weekday_label", columns="hr", values="cnt", aggfunc="mean").reindex(week_order)
plt.figure(figsize=(12, 4.5))
sns.heatmap(week_hour, cmap="Blues", cbar_kws={"label": "Mean rentals per hour"})
plt.title("Fig 18 — Mean rentals by weekday and hour")
plt.xlabel("Hour")
plt.ylabel("")
plt.yticks(rotation=0)
save_fig("fig18_weekday_hour_heatmap.png")

# 19 Month × hour heatmap
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
month_hour = hour.pivot_table(index="mnth", columns="hr", values="cnt", aggfunc="mean")
month_hour.index = month_names
plt.figure(figsize=(12, 5.5))
sns.heatmap(month_hour, cmap="Blues", cbar_kws={"label": "Mean rentals per hour"})
plt.title("Fig 19 — Mean rentals by month and hour (2011–2012 combined)")
plt.xlabel("Hour")
plt.ylabel("")
plt.yticks(rotation=0)
save_fig("fig19_month_hour_heatmap.png")
"""))

cells.append(code(r"""
# 20 Full daily timeline with trailing 7-day mean
timeline = day.sort_values("dteday").set_index("dteday")["cnt"]
low_date, high_date = timeline.idxmin(), timeline.idxmax()
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(timeline.index, timeline, color="#A9B4BA", linewidth=0.9, label="Daily rentals")
ax.plot(timeline.index, timeline.rolling(7).mean(), color="#2A78D6", linewidth=2, label="7-day average (trailing)")
for date, offset, align in [(low_date, (-12, 4), "right"), (high_date, (-12, 6), "right")]:
    ax.scatter(date, timeline[date], color="#1B3A4B", s=36, zorder=3)
    ax.annotate(
        f"{date.day} {date:%b %Y}: {timeline[date]:,}", (date, timeline[date]),
        xytext=offset, textcoords="offset points", ha=align,
    )
ax.set(title="Fig 20 — Daily rentals, 2011–2012", xlabel="", ylabel="Rentals per day", ylim=(0, timeline.max() * 1.12))
ax.legend(loc="upper left")
save_fig("fig20_daily_timeline.png")

# 21 Share of days in each condition that reach the Q10 high-demand threshold
fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), sharey=True)
for ax, col, levels, label in [
    (axes[0], "season_label", SEASON_ORDER, "Season"),
    (axes[1], "weathersit_label", WEATHER_ORDER, "Weather"),
    (axes[2], "day_type", DAY_TYPE_ORDER, "Day type"),
]:
    hits = (day["cnt"] >= thr).groupby(day[col]).agg(["sum", "count"]).reindex(levels)
    bars = ax.bar([x.replace(" / ", " /\n") for x in levels], hits["sum"] / hits["count"] * 100, color="#2A6F7F", width=0.6)
    ax.bar_label(bars, labels=[f"{int(a)} of {int(b)}" for a, b in hits.to_numpy()], padding=3)
    ax.set(title=label, xlabel="")
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("High-demand days (% of group)")
axes[0].margins(y=0.15)
fig.suptitle(f"Fig 21 — How often each condition reaches high demand (≥ {thr:,.0f} rentals, 90th percentile)")
save_fig("fig21_high_demand_conditions.png")
"""))

cells.append(code(r"""
# 22 Rule-based demand categories (descriptive terciles, NOT a predictive model)
low_cut, high_cut = day["cnt"].quantile([1 / 3, 2 / 3])
day_levels = day.assign(
    demand_level=np.select([day["cnt"] <= low_cut, day["cnt"] <= high_cut], ["Low", "Medium"], default="High")
)
print(f"Demand rule: Low <= {low_cut:.0f}; Medium <= {high_cut:.0f}; High above that")
print(day_levels["demand_level"].value_counts().reindex(["Low", "Medium", "High"]))
level_colors = {"Low": "#B9D5F4", "Medium": "#5E9FE3", "High": "#174E91"}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
for ax, col, levels, label in [
    (axes[0], "season_label", SEASON_ORDER, "Season"),
    (axes[1], "weathersit_label", WEATHER_ORDER, "Weather"),
]:
    counts = pd.crosstab(day_levels[col], day_levels["demand_level"]).reindex(index=levels, columns=list(level_colors))
    share = counts.div(counts.sum(axis=1), axis=0) * 100
    share.index = [f"{name}\n(n = {n})" for name, n in counts.sum(axis=1).items()]
    share.plot(kind="bar", stacked=True, color=level_colors, ax=ax, rot=0, legend=False)
    for bars, text_color in zip(ax.containers, ["#1B1B1B", "#1B1B1B", "white"]):
        ax.bar_label(bars, labels=[f"{v:.0f}%" if v >= 6 else "" for v in bars.datavalues], label_type="center", color=text_color)
    ax.set(title=label, xlabel="", ylabel="Share of days (%)", ylim=(0, 100))
    ax.grid(axis="x", visible=False)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=3, frameon=False)
fig.suptitle(f"Fig 22 — Demand level by season and weather (Low ≤ {low_cut:,.0f}; High > {high_cut:,.0f} rentals)")
save_fig("fig22_demand_categories.png")

# 23 Missing hourly records (absent rows are not assumed to be zero demand)
full_index = pd.MultiIndex.from_product([day["dteday"], range(24)], names=["dteday", "hr"])
present = pd.MultiIndex.from_frame(hour[["dteday", "hr"]])
missing = full_index.difference(present).to_frame(index=False)
assert len(missing) == len(day) * 24 - len(hour)
missing_by_date = missing.groupby("dteday").size()
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), width_ratios=[2, 1])
axes[0].vlines(missing_by_date.index, 0, missing_by_date, color="#2A6F7F", linewidth=2)
axes[0].set(title="By date", xlabel="", ylabel="Missing hours", ylim=(0, 24), yticks=range(0, 25, 4))
axes[1].bar(range(24), missing.groupby("hr").size().reindex(range(24), fill_value=0), color="#2A6F7F", width=0.7)
axes[1].set(title="By hour of day", xlabel="Hour", ylabel="Missing dates", xticks=range(0, 24, 4))
fig.suptitle(f"Fig 23 — {len(missing)} missing hourly records across {len(missing_by_date)} dates")
save_fig("fig23_missing_hours.png")
"""))

cells.append(code(r"""
# 24 Station map — synthetic demonstration, not evidence about real stations
if trips_stations is not None:
    departures = trips.groupby("start_station_id").size().rename("departures")
    station_map = stations.merge(departures, left_on="station_id", right_index=True, how="left").fillna({"departures": 0})
    fig, ax = plt.subplots(figsize=(9, 7.5))
    points = ax.scatter(
        station_map["longitude"], station_map["latitude"], s=station_map["departures"] / 12,
        c=station_map["departures"], cmap="Blues", vmin=0, edgecolor="#1B3A4B", linewidth=0.8, alpha=0.9,
    )
    fig.colorbar(points, ax=ax, label="Simulated departures", shrink=0.8)
    for rank, row in enumerate(station_map.nlargest(5, "departures").itertuples(), 1):
        ax.annotate(str(rank), (row.longitude, row.latitude), ha="center", va="center", color="white", fontweight="bold")
        ax.text(0.22, 0.98 - 0.04 * (rank - 1), f"{rank}. {row.station_name}", transform=ax.transAxes, va="top", fontsize=10)
    ax.set_aspect(1 / np.cos(np.deg2rad(station_map["latitude"].mean())))
    ax.margins(0.08)
    ax.set(title="Fig 24 — Departures by station (SYNTHETIC enhanced trips)", xlabel="Longitude", ylabel="Latitude")
    save_fig("fig24_station_map_synthetic.png")

# 25 Trip duration — synthetic demonstration; durations come from our generator, not real rides
if trips_stations is not None:
    print("Synthetic trip duration (minutes) by user type:")
    display(trips.groupby("member_type")["duration_min"].describe().round(1))
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    bins = np.arange(0, 62, 2)
    for user in ["registered", "casual"]:
        durations = trips.loc[trips["member_type"] == user, "duration_min"]
        axes[0].hist(
            durations, bins=bins, weights=np.full(len(durations), 100 / len(durations)),
            histtype="step", linewidth=2, color=USER_COLORS[user],
            label=f"{user.capitalize()} (median {durations.median():.1f} min)",
        )
        hourly_median = trips[trips["member_type"] == user].groupby("hr")["duration_min"].median()
        axes[1].plot(hourly_median.index, hourly_median, linewidth=2, color=USER_COLORS[user], label=user.capitalize())
    over_60 = (trips["duration_min"] > bins[-1]).mean() * 100
    axes[0].set(
        title="Distribution by user type", ylabel="Share of user type's trips (%)",
        xlabel=f"Trip duration (minutes; {over_60:.1f}% of trips over {bins[-1]} min not shown)",
    )
    axes[1].set(title="Median by start hour", xlabel="Hour", ylabel="Median duration (minutes)", xticks=range(0, 24, 4))
    axes[1].set_ylim(bottom=0)
    for ax in axes:
        ax.legend()
    fig.suptitle("Fig 25 — Trip duration by user type (SYNTHETIC enhanced trips)")
    save_fig("fig25_trip_duration_synthetic.png")

print("All figures saved:", len(figures))
"""))

cells.append(md(r"""
## B9. Evidence-based findings (≥5) and Q12 recommendations
"""))

cells.append(code(r"""
findings = []

# Finding 1
f1 = (
    f"Registered riders dominate demand: {total_reg/total_cnt:.1%} of all rentals vs "
    f"{total_casual/total_cnt:.1%} casual (Q1)."
)
findings.append(f1)

# Finding 2
season_means = day.groupby("season_label")["cnt"].mean()
f2 = (
    f"Seasonality is strong: highest mean daily demand in {season_means.idxmax()} "
    f"({season_means.max():.0f}) and lowest in {season_means.idxmin()} ({season_means.min():.0f}) (Q2, Fig 3)."
)
findings.append(f2)

# Finding 3
f3 = (
    f"Weekday pattern: highest average on {q3.idxmax()} ({q3.max():.0f}), "
    f"lowest on {q3.idxmin()} ({q3.min():.0f}) (Q3, Fig 4)."
)
findings.append(f3)

# Finding 4
f4 = (
    f"Worse weather is associated with lower average daily rentals "
    f"(Clear≈{q5.iloc[0]:.0f} vs lowest weather class≈{q5.iloc[-1]:.0f}); association only (Q5, Fig 6)."
)
findings.append(f4)

# Finding 5
f5 = (
    f"Temperature positively associates with demand (corr temp_c vs cnt = {q6_corr_temp:.2f}) (Q6, Fig 7–8)."
)
findings.append(f5)

# Finding 6
f6 = (
    f"Hourly profile peaks at hour {int(q7.idxmax())} (avg {q7.max():.0f}) and troughs at hour "
    f"{int(q7.idxmin())} (avg {q7.min():.0f}); working days show commute twin-peaks (Q7–Q8, Fig 9–10)."
)
findings.append(f6)

# Finding 7
f7 = (
    f"Demand rose from 2011 to 2012 by about {yoy:.1f}% in total rentals — limited to this two-year window (Q9, Fig 12)."
)
findings.append(f7)

# Finding 8
work_reg = user_hour.loc["Working", "registered"]
weekend_casual = user_hour.loc["Weekend", "casual"]
f8 = (
    f"User types follow different clocks: working-day registered rentals peak at {int(work_reg.idxmax())}:00 "
    f"(avg {work_reg.max():.0f}), while weekend casual rentals peak at {int(weekend_casual.idxmax())}:00 "
    f"(avg {weekend_casual.max():.0f}) (Fig 17)."
)
findings.append(f8)

# Finding 9
f9 = (
    f"Humidity (r = {corr_hum:.2f}) and wind speed (r = {corr_wind:.2f}) have weaker linear associations "
    f"with daily rentals than temperature (r = {q6_corr_temp:.2f}) (Figs 15–16)."
)
findings.append(f9)

# Finding 10
level_share = pd.crosstab(day_levels["season_label"], day_levels["demand_level"], normalize="index")
f10 = (
    f"Using tercile demand levels, {level_share.loc['Summer', 'High']:.0%} of Summer days were high demand "
    f"versus {level_share.loc['Winter', 'High']:.0%} of Winter days (Fig 22); a descriptive rule, not a prediction."
)
findings.append(f10)

print("=== Evidence-based findings ===")
for i, f in enumerate(findings, 1):
    print(f"{i}. {f}")

print("\n=== Q12 Operational recommendations (system-level; respect A5 limits) ===")
recommendations = [
    "Staff and stage more bikes ahead of weekday commute peaks (around the top hourly means), especially on working days.",
    "Plan higher capacity in warmer months / Summer–Fall peaks; reduce baseline in Winter.",
    "Expect lower demand under light/heavy precipitation weather classes — schedule maintenance windows preferentially then (associative guidance).",
    "Treat weekends and holidays separately from plain 'non-working' when planning leisure vs commute fleets.",
    "If enhanced station data is adopted operationally, use top start stations / OD zones for rebalancing hypotheses (synthetic demo only until real trip feeds exist).",
]
for i, r in enumerate(recommendations, 1):
    print(f"R{i}. {r}")

# Persist a short findings text for the report folder
findings_path = ROOT / "report" / "md" / "Part_B_Findings.md"
findings_path.write_text(
    "# Part B — Findings and recommendations\n\n"
    + "## Findings\n\n"
    + "\n".join(f"{i}. {f}" for i, f in enumerate(findings, 1))
    + "\n\n## Q12 Recommendations\n\n"
    + "\n".join(f"{i}. {r}" for i, r in enumerate(recommendations, 1))
    + "\n",
    encoding="utf-8",
)
print("\nWrote", findings_path)
"""))

cells.append(md(r"""
## B10. Module 2 checklist (assignment coverage)

| Requirement | Where addressed |
| --- | --- |
| Load original data; reproducible sections | B0–B2 |
| Variables, conditions, loops, user-defined functions | B1 helpers; `np.select` day_type; validation loops |
| Validation/cleaning functions | `basic_profile`, `validate_ranges`, `add_labels_and_features` |
| NumPy arrays (≥2) + mean/min/max/std/median | B5 |
| ≥2 vectorized operations + explanation | registered share; z-scores |
| Missing/invalid handling before stats | B3–B5 |
| Pandas inspect / missing / duplicates / ranges | B2–B3 |
| Cleaning rules; raw preserved | B4 → `data/processed/`; raw untouched |
| filter, sort, groupby, value_counts, pivot_table | B6 |
| merge/join with lookup / enhanced stations | B6 |
| Derived fields | day_type, labels, temp_c, shares, bands |
| Before vs after counts | B2 vs B4 |
| ≥10 visualizations | B8 (Figs 1–12 and 15–23; synthetic 13, 14, 24 and 25 if present) |
| ≥5 evidence-based findings | B9 |
| Answer Section 5 questions in Python | B7 Q1–Q12 |

**Next (Module 3 / Part C):** load cleaned tables into SQLite/MySQL and write analytical SQL aligned with these totals.
"""))

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "pygments_lexer": "ipython3"},
    },
    "cells": cells,
}

OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("Wrote", OUT, "cells=", len(cells))
