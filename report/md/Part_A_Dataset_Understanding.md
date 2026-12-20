# Part A – Dataset Understanding and Problem Definition

**Course:** Data Visualization (5th Semester)  
**Group:** Group 02  
**Project:** Bike Sharing Demand & Mobility Analytics System  
**Dataset:** Bike Sharing Dataset (UCI Machine Learning Repository)  
**Official source:** https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset  
**Citation:** Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894  
**Files used:** `day.csv`, `hour.csv`  
**Download / local copy date:** 4 December 2026  

### Group members

| Name | Roll number |
| --- | --- |
| Toqir Dar | 2024-DS-34 |
| Abdullah Amjad | 2024-DS-55 |
| Essam Bhatti | 2024-DS-10 |
| Huzaifa Muzammil | 2024-DS-47 |

---

## 1. Real-world context

Bike-sharing systems automate membership, rental and return so users can take a bicycle from one location and return it at another. The UCI Bike Sharing Dataset records Capital Bikeshare rentals in Washington, D.C., together with calendar attributes (season, month, weekday, holiday, working day) and weather attributes (weather situation, temperature, feeling temperature, humidity, wind speed).

For this assignment we act as a junior analyst team supporting a city mobility operator. The business goal is to explain **when** demand is highest, **how** weather and calendar conditions relate to usage, and what that implies for staffing and bicycle availability planning. The data support descriptive and associative analysis only; they do not prove causal weather effects or station-level shortages.

---

## 2. Observation unit, coverage and files used

| Aspect | Detail |
| --- | --- |
| System | Capital Bikeshare (Washington, D.C. area) |
| Time coverage | 1 January 2011 – 31 December 2012 (two full calendar years) |
| Geography | City-system aggregate (no station coordinates, routes or inventory) |
| Daily file (`day.csv`) | One row = one calendar day of system-wide rentals (**731** rows, 16 columns) |
| Hourly file (`hour.csv`) | One row = one hour of system-wide rentals (**17,379** rows, 17 columns; includes `hr`) |
| Target measures | `casual`, `registered`, and total rentals `cnt` (= casual + registered) |

**Analysis grain for this project**

- **Primary grain for most calendar / weather / season questions:** daily (`day.csv`).
- **Primary grain for time-of-day questions (Section 5 Q7–Q8):** hourly (`hour.csv`).
- Totals must **not** be added across both files for the same period, or the same rentals would be double-counted.

Official documentation reports no missing values. Instant counts may differ slightly from UCI metadata (e.g. “17,389” instances) because some hours are absent in the hourly file; our local files contain 17,379 hourly rows and 731 daily rows.

---

## 3. Data dictionary (every field used)

Codes below follow the official UCI Readme / variable documentation.

### 3.1 Fields present in both `day.csv` and `hour.csv`

| Field | Source type | Analytical type | Meaning | Analytical role |
| --- | --- | --- | --- | --- |
| `instant` | Integer | Identifier | Record index (row ID) | Primary key / join key within a single file; not a business measure |
| `dteday` | Date (string in CSV) | Date/time | Calendar date of the observation | Time axis, filtering, year-over-year and trend analysis |
| `season` | Integer code | Categorical | Season: 1 = winter, 2 = spring, 3 = summer, 4 = fall | Segment demand by season |
| `yr` | Integer code | Categorical | Year: 0 = 2011, 1 = 2012 | Compare demand between years |
| `mnth` | Integer | Categorical (ordered) | Month number 1–12 | Monthly seasonality and planning |
| `holiday` | Binary integer | Categorical / binary | 1 = holiday, 0 = not (D.C. holiday schedule) | Compare holiday vs non-holiday demand |
| `weekday` | Integer code | Categorical | Day of week (0–6; Sunday–Saturday in this dataset) | Weekday ranking and staffing patterns |
| `workingday` | Binary integer | Categorical / binary | 1 if neither weekend nor holiday; else 0 | Working-day vs non-working-day profiles |
| `weathersit` | Integer code | Categorical (ordered severity) | 1 Clear/Partly cloudy; 2 Mist/Cloudy; 3 Light rain/snow; 4 Heavy rain/snow/fog | Associate weather situation with demand |
| `temp` | Float (normalized) | Numerical | Normalized temperature in °C: \((t - t_{min})/(t_{max}-t_{min})\), \(t_{min}=-8\), \(t_{max}=+39\) (hourly scale) | Correlate temperature with rentals |
| `atemp` | Float (normalized) | Numerical | Normalized feeling temperature in °C: \(t_{min}=-16\), \(t_{max}=+50\) (hourly scale) | Correlate perceived temperature with rentals |
| `hum` | Float (normalized) | Numerical | Normalized humidity (divided by 100) | Correlate humidity with rentals |
| `windspeed` | Float (normalized) | Numerical | Normalized wind speed (divided by 67) | Correlate wind with rentals |
| `casual` | Integer | Numerical (count) | Count of casual (non-registered) rentals | User-mix and leisure demand |
| `registered` | Integer | Numerical (count) | Count of registered-member rentals | Commuter / member demand |
| `cnt` | Integer | Numerical (count) | Total rentals = casual + registered | Primary demand KPI |

### 3.2 Field only in `hour.csv`

| Field | Source type | Analytical type | Meaning | Analytical role |
| --- | --- | --- | --- | --- |
| `hr` | Integer | Categorical (ordered) / date-time part | Hour of day, 0–23 | Peak-hour detection; working vs non-working hourly profiles |

### 3.3 Field classification summary

| Class | Fields |
| --- | --- |
| Identifier | `instant` |
| Date/time | `dteday`; `hr` (hour-of-day part); also calendar parts `yr`, `mnth`, `weekday` as time attributes |
| Categorical / binary | `season`, `yr`, `mnth`, `hr`, `holiday`, `weekday`, `workingday`, `weathersit` |
| Numerical (continuous normalized) | `temp`, `atemp`, `hum`, `windspeed` |
| Numerical (counts / outcomes) | `casual`, `registered`, `cnt` |

---

## 4. Project-specific analytical questions

These include the required Section 5 questions and will drive Python/Pandas, SQL, Power BI and Streamlit work.

1. How many rentals are recorded in total, and how are casual and registered rentals distributed?
2. How does total rental demand vary by month and season?
3. Which weekdays have the highest and lowest average rentals?
4. How does demand differ between working days, weekends and holidays?
5. Which weather situations are associated with higher or lower average rentals?
6. How are temperature and feeling temperature associated with rental volume?
7. At what hours is demand highest and lowest in the hourly dataset?
8. How does the hourly demand profile differ between working days and non-working days?
9. How has rental demand changed between the available years (2011 vs 2012)?
10. Which conditions are associated with unusually high-demand periods?
11. What is the contribution of registered versus casual users across seasons?
12. What operational recommendations can be made from observed demand patterns?

---

## 5. Data-quality and interpretation risks (minimum five)

| # | Risk | How it may affect results |
| --- | --- | --- |
| 1 | **Normalized weather scales** (`temp`, `atemp`, `hum`, `windspeed`) | Values are not raw °C or % humidity. Treating them as absolute physical units misleads charts, thresholds and stakeholder communication. Comparisons within the dataset remain valid; absolute temperature statements need denormalization or clear labeling. |
| 2 | **City-wide aggregate only** | No station inventory, docks or trip routes. Peak `cnt` cannot be interpreted as a proven station shortage or empty-dock problem; recommendations must stay at system/time-of-day level. |
| 3 | **Association ≠ causation for weather** | Lower rentals under `weathersit` 3–4 may coincide with season, day type or events. Reporting “rain causes drop” overstates evidence; phrase as association. |
| 4 | **Possible missing hours in `hour.csv`** | Not every day has all 24 hours (17,379 rows < 731×24). Hourly averages and “peak hour” ranks can be biased if missingness correlates with low-demand hours or outages. Daily file is safer for day totals. |
| 5 | **Double-counting across files** | Summing `cnt` from both `day.csv` and `hour.csv` for the same dates duplicates the same rentals. Analyses must state grain and use one file per total. |
| 6 | **Encoded categories (`season`, `weekday`, `yr`)** | Integer codes look numeric but are categorical. Averaging `season` or treating `yr` as continuous distorts results. Season labels (winter/spring/summer/fall) must follow the official mapping, which may not match local “meteorological season” intuition for every month. |
| 7 | **Holiday / working-day definition** | Holidays follow a D.C. schedule; weekends and holidays both set `workingday = 0`. Confusing “weekend” with “non-working day” mixes holidays into weekend comparisons unless `holiday` and `weekday` are used carefully. |
| 8 | **Two-year window only (2011–2012)** | Year-over-year change is limited to one comparison. Trends may not generalize to later years, COVID-era shifts, or other cities. |

---

## 6. Problem definition (analytical framing)

**Business problem:** Explain bike rental demand over time and across weather, season and calendar conditions so operations can plan staffing and bicycle availability more effectively.

**Analytical approach:** Descriptive and comparative analysis of historical Capital Bikeshare counts using Python (NumPy/Pandas), SQL, Power BI and Streamlit—consistent metric definitions across tools.

**Success criteria for later parts:** Answer the twelve questions above with documented cleaning rules, reproducible totals, clear visuals, interactive dashboards/apps, and recommendations that respect the limitations in Section 5.

---

*End of Part A*
