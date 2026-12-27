# Part E — Streamlit application

An interactive web app for exploring bike rental demand in Washington, D.C.

## Run it

You need Python 3.10 or later and the whole project folder, because the app reads `../data`.
Open a terminal in the project folder and run:

```bash
cd streamlit_app
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows, use `py -3` if `python` is not found. The app opens at http://localhost:8501.
Press Ctrl+C in the terminal to stop it. It works without an internet connection.

## Pages

| Page | Shows |
| --- | --- |
| Home | The project, the data and links to each page |
| Demand Overview | Five KPIs, daily trend, months by year and rider mix |
| Calendar and Weather | Season, weekday, day type, weather, temperature and demand level |
| Hourly Patterns | Working days against days off, rider types, weekday by hour heatmap |
| Stations and Rides | Station map, top stations, ride length and flows between zones |
| Data and Quality | Preview, quality checks, summary and CSV download |
| Findings | Findings, recommendations and limitations |

**Filters:** dates, season, day type, weather of the day and riders. They stay the same between
pages. Stations and Rides also has a start zone filter.

## Data

| Pages | Files |
| --- | --- |
| Demand, calendar and hourly pages | `data/processed/day_clean.csv` and `hour_clean.csv`: the cleaned UCI files, 3,292,679 rentals |
| Stations and Rides | `data/enhanced/trips.csv` and `stations.csv`: 99,552 trips that we simulated from the UCI hourly file |

Definitions match the other parts. A holiday counts as a holiday, not as a weekend. Averages per
hour use only recorded hours. Growth appears only when the filters keep similar days from both years.
