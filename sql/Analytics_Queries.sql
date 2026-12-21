-- Group 02 | Module 3 (Part C) | SQLite 3.37+ with math functions
-- Source: https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset
-- From the repository root: python scripts/run_part_c.py
-- The loader runs this schema, imports calendar/weather then both Part B
-- CSVs, loads the separate synthetic example, checks Pandas totals, and
-- runs each named result below. Open sql/Bike_Sharing.sqlite to rerun any
-- SELECT or the entire script. The DDL is non-destructive.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS calendar (
    dteday TEXT PRIMARY KEY CHECK (date(dteday) IS dteday),
    yr INTEGER NOT NULL CHECK (yr IN (0, 1)),
    year INTEGER NOT NULL CHECK (year = 2011 + yr AND year = CAST(strftime('%Y', dteday) AS INTEGER)),
    mnth INTEGER NOT NULL CHECK (mnth = CAST(strftime('%m', dteday) AS INTEGER)),
    weekday INTEGER NOT NULL CHECK (weekday = CAST(strftime('%w', dteday) AS INTEGER)),
    weekday_label TEXT NOT NULL,
    season INTEGER NOT NULL CHECK (season BETWEEN 1 AND 4),
    season_label TEXT NOT NULL,
    holiday INTEGER NOT NULL CHECK (holiday IN (0, 1)),
    workingday INTEGER NOT NULL CHECK (workingday IN (0, 1)),
    day_type TEXT NOT NULL CHECK (day_type = CASE WHEN holiday = 1 THEN 'Holiday'
        WHEN workingday = 1 THEN 'Working' ELSE 'Weekend' END)
) STRICT;

CREATE TABLE IF NOT EXISTS weather (
    weathersit INTEGER PRIMARY KEY CHECK (weathersit BETWEEN 1 AND 4),
    weathersit_label TEXT UNIQUE NOT NULL
) STRICT;

-- Weather readings belong to each observation, not to the calendar.
CREATE TABLE IF NOT EXISTS daily (
    instant INTEGER PRIMARY KEY,
    dteday TEXT NOT NULL UNIQUE REFERENCES calendar(dteday),
    weathersit INTEGER NOT NULL REFERENCES weather(weathersit),
    temp REAL NOT NULL, atemp REAL NOT NULL, hum REAL NOT NULL, windspeed REAL NOT NULL,
    temp_c REAL NOT NULL, atemp_c REAL NOT NULL, temp_band TEXT NOT NULL,
    hum_pct REAL NOT NULL CHECK (hum_pct BETWEEN 0 AND 100),
    windspeed_raw REAL NOT NULL,
    casual INTEGER NOT NULL CHECK (casual >= 0),
    registered INTEGER NOT NULL CHECK (registered >= 0),
    cnt INTEGER NOT NULL CHECK (cnt = casual + registered),
    casual_share REAL CHECK (casual_share BETWEEN 0 AND 1),
    registered_share REAL CHECK (registered_share BETWEEN 0 AND 1)
) STRICT;

CREATE TABLE IF NOT EXISTS hourly (
    instant INTEGER PRIMARY KEY,
    dteday TEXT NOT NULL REFERENCES calendar(dteday),
    hr INTEGER NOT NULL CHECK (hr BETWEEN 0 AND 23),
    hour_band TEXT NOT NULL,
    weathersit INTEGER NOT NULL REFERENCES weather(weathersit),
    temp REAL NOT NULL, atemp REAL NOT NULL, hum REAL NOT NULL, windspeed REAL NOT NULL,
    temp_c REAL NOT NULL, atemp_c REAL NOT NULL, temp_band TEXT NOT NULL,
    hum_pct REAL NOT NULL CHECK (hum_pct BETWEEN 0 AND 100),
    windspeed_raw REAL NOT NULL,
    casual INTEGER NOT NULL CHECK (casual >= 0),
    registered INTEGER NOT NULL CHECK (registered >= 0),
    cnt INTEGER NOT NULL CHECK (cnt = casual + registered),
    casual_share REAL CHECK (casual_share BETWEEN 0 AND 1),
    registered_share REAL CHECK (registered_share BETWEEN 0 AND 1),
    UNIQUE (dteday, hr)
) STRICT;

-- These views restore all Part B fields, with one row per original observation.
CREATE VIEW IF NOT EXISTS day_clean AS
SELECT * FROM daily JOIN calendar USING (dteday) JOIN weather USING (weathersit);
CREATE VIEW IF NOT EXISTS hour_clean AS
SELECT * FROM hourly JOIN calendar USING (dteday) JOIN weather USING (weathersit);

-- Synthetic redesign only. No synthetic trips contribute to Q1-Q12.
CREATE TABLE IF NOT EXISTS stations (
    station_id TEXT PRIMARY KEY, station_name TEXT NOT NULL,
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    dock_capacity INTEGER NOT NULL CHECK (dock_capacity > 0),
    zone TEXT NOT NULL, is_tourist_area INTEGER NOT NULL CHECK (is_tourist_area IN (0, 1))
) STRICT;
CREATE TABLE IF NOT EXISTS renters (
    renter_id TEXT PRIMARY KEY,
    member_type TEXT NOT NULL CHECK (member_type IN ('casual', 'registered')),
    signup_year INTEGER, home_zone TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS trips (
    ride_id TEXT PRIMARY KEY,
    renter_id TEXT NOT NULL REFERENCES renters(renter_id),
    bike_id TEXT NOT NULL,
    start_station_id TEXT NOT NULL REFERENCES stations(station_id),
    end_station_id TEXT NOT NULL REFERENCES stations(station_id),
    started_at TEXT NOT NULL, ended_at TEXT NOT NULL CHECK (ended_at > started_at),
    duration_min REAL NOT NULL CHECK (duration_min > 0),
    data_source TEXT NOT NULL CHECK (data_source = 'synthetic_enhanced_from_hour_csv')
) STRICT;
CREATE INDEX IF NOT EXISTS trip_renter ON trips(renter_id);
CREATE INDEX IF NOT EXISTS trip_origin ON trips(start_station_id);
CREATE INDEX IF NOT EXISTS trip_destination ON trips(end_station_id);

-- result: check_totals
-- Compare these rows; never add them. They describe the same rentals.
SELECT 'day' AS grain, COUNT(*) AS observations, MIN(dteday) AS first_date,
       MAX(dteday) AS last_date, SUM(casual) AS casual, SUM(registered) AS registered, SUM(cnt) AS rentals
FROM daily
UNION ALL
SELECT 'hour', COUNT(*), MIN(dteday), MAX(dteday), SUM(casual), SUM(registered), SUM(cnt)
FROM hourly;

-- result: kpi_totals
-- One row of headline totals. Official rentals come from the daily file only.
-- Synthetic stations, renters and trips are a separate redesign and must not be
-- added to the UCI rental counts.
SELECT
    (SELECT COUNT(*) FROM daily) AS total_days,
    (SELECT COUNT(*) FROM hourly) AS total_hourly_records,
    (SELECT SUM(casual) FROM daily) AS total_casual,
    (SELECT SUM(registered) FROM daily) AS total_registered,
    (SELECT SUM(cnt) FROM daily) AS total_rentals,
    (SELECT COUNT(*) FROM stations) AS total_stations,
    (SELECT COUNT(*) FROM renters) AS total_renters,
    (SELECT COUNT(*) FROM renters WHERE member_type = 'casual') AS total_casual_renters,
    (SELECT COUNT(*) FROM renters WHERE member_type = 'registered') AS total_registered_renters,
    (SELECT COUNT(*) FROM trips) AS total_synthetic_trips,
    (SELECT COUNT(*) FROM trips AS t JOIN renters AS r USING (renter_id)
     WHERE r.member_type = 'casual') AS total_casual_trips,
    (SELECT COUNT(*) FROM trips AS t JOIN renters AS r USING (renter_id)
     WHERE r.member_type = 'registered') AS total_registered_trips;

-- result: check_coverage
-- Aggregate first so the join cannot repeat daily counts. Missing hours are not zeros.
SELECT COUNT(*) AS days, SUM(24 - COALESCE(h.hours, 0)) AS missing_hours,
       SUM(CASE WHEN h.hours = 24 THEN 0 ELSE 1 END) AS incomplete_days,
       SUM(CASE WHEN d.cnt = h.rentals AND d.casual = h.casual AND d.registered = h.registered
                THEN 0 ELSE 1 END) AS mismatched_days
FROM daily AS d LEFT JOIN (
    SELECT dteday, COUNT(*) AS hours, SUM(cnt) AS rentals,
           SUM(casual) AS casual, SUM(registered) AS registered
    FROM hourly GROUP BY dteday
) AS h USING (dteday);

-- result: q01_rentals
-- Q1. Shares of all rentals, not the unweighted average of daily shares.
SELECT COUNT(*) AS days, SUM(cnt) AS rentals, SUM(casual) AS casual, SUM(registered) AS registered,
       ROUND(100.0 * SUM(casual) / SUM(cnt), 2) AS casual_pct,
       ROUND(100.0 * SUM(registered) / SUM(cnt), 2) AS registered_pct
FROM daily;

-- result: q02_month
-- Q2. Pool the two years by month, as in Part B. Daily means adjust for month length.
SELECT c.mnth, COUNT(*) AS days, SUM(d.cnt) AS rentals, ROUND(AVG(d.cnt), 2) AS mean_daily
FROM daily AS d JOIN calendar AS c USING (dteday)
GROUP BY c.mnth ORDER BY c.mnth;

-- result: q02_season
SELECT c.season, c.season_label, COUNT(*) AS days, SUM(d.cnt) AS rentals,
       ROUND(AVG(d.cnt), 2) AS mean_daily
FROM daily AS d JOIN calendar AS c USING (dteday)
GROUP BY c.season, c.season_label ORDER BY c.season;

-- result: q03_weekdays
-- Q3. First and last rows are the highest and lowest averages.
SELECT weekday_label, COUNT(*) AS days, ROUND(AVG(cnt), 2) AS mean_daily,
       MIN(cnt) AS min_daily, MAX(cnt) AS max_daily
FROM day_clean GROUP BY weekday_label ORDER BY AVG(cnt) DESC, weekday_label;

-- result: q04_day_types
-- Q4. Include both middle observations for even-sized groups.
WITH ranked AS (
    SELECT day_type, cnt, ROW_NUMBER() OVER (PARTITION BY day_type ORDER BY cnt) AS pos,
           COUNT(*) OVER (PARTITION BY day_type) AS n
    FROM day_clean
)
SELECT day_type, COUNT(*) AS days, ROUND(AVG(cnt), 2) AS mean_daily,
       AVG(CASE WHEN pos IN ((n+1)/2, (n+2)/2) THEN cnt END) AS median_daily
FROM ranked GROUP BY day_type ORDER BY AVG(cnt) DESC;

-- result: q05_weather
-- Q5. Include the hourly-only weather code as zero observed days, not zero demand.
SELECT w.weathersit, w.weathersit_label, COUNT(d.instant) AS days,
       ROUND(AVG(d.cnt), 2) AS mean_daily, MIN(d.cnt) AS min_daily, MAX(d.cnt) AS max_daily
FROM weather AS w LEFT JOIN daily AS d USING (weathersit)
GROUP BY w.weathersit, w.weathersit_label ORDER BY AVG(d.cnt) DESC;

-- result: q06_correlations
-- Q6. Pearson r = sum of centred products / square root of the two sums of squares multiplied.
WITH centred AS (
    SELECT temp_c - AVG(temp_c) OVER () AS t, atemp_c - AVG(atemp_c) OVER () AS a,
           cnt - AVG(cnt) OVER () AS y
    FROM daily
)
SELECT ROUND(SUM(t*y) / NULLIF(SQRT(SUM(t*t) * SUM(y*y)), 0), 6) AS temp_r,
       ROUND(SUM(a*y) / NULLIF(SQRT(SUM(a*a) * SUM(y*y)), 0), 6) AS feels_like_r
FROM centred;

-- result: q06_temperature_bands
SELECT temp_band, COUNT(*) AS days, ROUND(AVG(cnt), 2) AS mean_daily
FROM daily GROUP BY temp_band ORDER BY MIN(temp_c);

-- result: q07_hours
-- Q7. Rank by observed mean; no zero-filling of unrecorded hours.
SELECT hr, COUNT(*) AS observations, ROUND(AVG(cnt), 2) AS mean_hourly,
       DENSE_RANK() OVER (ORDER BY AVG(cnt) DESC) AS demand_rank
FROM hourly GROUP BY hr ORDER BY demand_rank, hr;

-- result: q08_hour_profile
-- Q8. Non-working includes both weekends and holidays.
SELECT h.hr, COUNT(*) FILTER (WHERE c.workingday = 1) AS working_n,
       ROUND(AVG(h.cnt) FILTER (WHERE c.workingday = 1), 2) AS working_mean,
       COUNT(*) FILTER (WHERE c.workingday = 0) AS nonworking_n,
       ROUND(AVG(h.cnt) FILTER (WHERE c.workingday = 0), 2) AS nonworking_mean
FROM hourly AS h JOIN calendar AS c USING (dteday)
GROUP BY h.hr ORDER BY h.hr;

-- result: q09_growth
-- Q9. Compare totals and per-day means because 2012 has an extra day.
WITH annual AS (
    SELECT year, COUNT(*) AS days, SUM(cnt) AS rentals, AVG(cnt) AS daily_mean
    FROM day_clean GROUP BY year
)
SELECT year, days, rentals, ROUND(daily_mean, 2) AS mean_daily,
       ROUND(100.0 * (rentals * 1.0 / LAG(rentals) OVER (ORDER BY year) - 1), 2) AS total_growth_pct,
       ROUND(100.0 * (daily_mean / LAG(daily_mean) OVER (ORDER BY year) - 1), 2) AS mean_growth_pct
FROM annual ORDER BY year;

-- result: q10_high_demand
-- Q10. Linear P90 as in pandas quantile(.90). Include ties at the threshold.
-- Compare category composition among high days with the rate within each category.
WITH ordered AS (
    SELECT cnt, ROW_NUMBER() OVER (ORDER BY cnt) - 1 AS i,
           0.90 * (COUNT(*) OVER () - 1) AS pos
    FROM daily
), cutoff AS (
    SELECT MAX(cnt) FILTER (WHERE i <= pos) AS lower_value,
           MIN(cnt) FILTER (WHERE i >= pos) AS upper_value,
           MAX(pos - CAST(pos AS INTEGER)) AS fraction
    FROM ordered
), labelled AS (
    SELECT d.*, lower_value + fraction * (upper_value - lower_value) AS p90
    FROM day_clean AS d CROSS JOIN cutoff
), categories AS (
    SELECT 'season' AS dimension, season_label AS category, cnt, p90 FROM labelled
    UNION ALL SELECT 'weather', weathersit_label, cnt, p90 FROM labelled
    UNION ALL SELECT 'day_type', day_type, cnt, p90 FROM labelled
)
SELECT dimension, category, p90, COUNT(*) AS days, SUM(cnt >= p90) AS high_days,
       ROUND(100.0 * AVG(cnt >= p90), 2) AS high_rate_pct,
       ROUND(100.0 * SUM(cnt >= p90) / (SELECT COUNT(*) FROM labelled WHERE cnt >= p90), 2)
           AS share_of_high_days_pct
FROM categories GROUP BY dimension, category, p90 ORDER BY dimension, high_days DESC, category;

-- result: q11_season_mix
-- Q11. Share of rentals, not share of distinct people.
SELECT season_label, SUM(cnt) AS rentals, SUM(casual) AS casual, SUM(registered) AS registered,
       ROUND(100.0 * SUM(casual) / SUM(cnt), 2) AS casual_pct,
       ROUND(100.0 * SUM(registered) / SUM(cnt), 2) AS registered_pct
FROM day_clean GROUP BY season, season_label ORDER BY season;

-- result: q12_staffing
-- Q12. Candidate hours to cover: three busiest per schedule with adequate observations.
-- Stage bikes before these windows. This does not identify station shortages.
SELECT schedule, hr, observations, ROUND(mean_hourly, 2) AS mean_hourly, priority
FROM (
    SELECT CASE workingday WHEN 1 THEN 'Working' ELSE 'Non-working' END AS schedule,
           hr, COUNT(*) AS observations, AVG(cnt) AS mean_hourly,
           DENSE_RANK() OVER (PARTITION BY workingday ORDER BY AVG(cnt) DESC) AS priority
    FROM hour_clean GROUP BY workingday, hr HAVING COUNT(*) >= 100
)
WHERE priority <= 3 ORDER BY schedule DESC, priority, hr;

-- result: demo_zone_flows
-- Synthetic only: two station roles and the renter dimension; not measured UCI routes.
SELECT origin.zone AS start_zone, destination.zone AS end_zone, r.member_type,
       COUNT(*) AS simulated_trips, COUNT(DISTINCT t.renter_id) AS simulated_renters,
       ROUND(AVG(t.duration_min), 2) AS mean_minutes
FROM trips AS t
JOIN stations AS origin ON t.start_station_id = origin.station_id
JOIN stations AS destination ON t.end_station_id = destination.station_id
JOIN renters AS r USING (renter_id)
GROUP BY origin.zone, destination.zone, r.member_type
ORDER BY simulated_trips DESC, start_zone, end_zone, r.member_type;
