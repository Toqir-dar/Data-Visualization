# Part D — Power BI dashboard

Open [Project_Dashboard.pbix](Project_Dashboard.pbix) in Power BI Desktop. It already
contains the data, so it opens ready to use. The full write-up is the
[Power BI module report](../report/pdf/Power_BI_Module_Report.pdf).

**On another computer:** go to Transform data > Edit parameters and set `ProjectFolder`
to the folder that contains `data` and `powerbi`. Then refresh.

## Data

Every page uses the [enhanced dataset](../data/enhanced/README.md): 99,552 rentals, 36 stations,
20,000 renters and 2,500 bikes, January 2011 to December 2012. Our group simulated the rentals
from the UCI hourly file, as our supervisor advised. They are a sample of about 3% of the real
volume, so counts here differ from the 3,292,679 rentals in Parts B and C.

## Pages

| Page | Shows |
| --- | --- |
| Executive Demand Overview | KPI cards, daily trend, growth by month and its source |
| Calendar, Weather & Seasonal Patterns | Average rentals by month, season, weather and temperature |
| Weekdays and Demand Levels | Weekday, day type, and low, medium and high demand days |
| Hourly and User-Type Analysis | Hourly profiles, user mix and a weekday by hour heatmap |
| Stations | Departures, arrivals and net outflow by station |
| Map and Docks | Station maps, dock capacity and departures per dock |
| Station Hours | Departures by station and hour |
| Zone Flows | Start zone to end zone matrix, net outflow and user mix by zone |
| Ride Length | Distribution, by user type and by hour |
| Ride Length by Group | By zone, season and weather |
| Renters | Rentals per renter, active renters, home zone and signup year |
| Bikes | Rentals and hours per bike |
| Weather Conditions | Rentals by temperature, humidity, wind and weather |
| Growth Decisions | Four actions to test and a what-if planner |
| Definitions and Limitations | Metric definitions and data limits |

**Interactions:** the side menu switches pages (hold Ctrl while clicking in Power BI Desktop).
Year, Season, User type and Start zone filters stay in sync between pages. Selecting a mark
filters the other visuals. *Rentals by user type* drills from year to quarter to month.
Headlines and notes describe all the data and do not change with the filters.

**Growth planner:** choose a rate from 0% to 20% for commuter peak, midday and weekend casual
rentals. The groups do not overlap. At 10% each, they add 2,996 rentals, or 4.8% of 2012. This
is arithmetic, not a forecast.

## Data model

| Table | Rows | Role |
| --- | ---: | --- |
| Trips | 99,552 | One row per rental; source of every measure |
| Calendar | 730 | Dates, seasons, day types, daily weather and demand level |
| Stations | 36 | Name, zone, position and docks |
| Renters | 20,000 | User type, home zone and signup year |
| Bikes | 2,500 | One row per bike |
| Peak, Midday and Weekend Lever; Lever Names | 5, 5, 5, 3 | Choices for the growth planner |

Trips has two links to Stations. The start-station link is active; arrivals use the end-station
link. `station_hour_summary.csv` is a summary of the trips, so it is not loaded. 29 October 2012
has no rentals, so Calendar has 730 dates.

## Measures

| Measure | Meaning |
| --- | --- |
| Total Rentals | All rentals, casual plus registered. One row in Trips is one rental. |
| Registered Rentals | Rentals by registered users. Counts rentals, not people. |
| Casual Rentals | Rentals by casual users. Counts rentals, not people. |
| Registered Share | Registered rentals as a share of all rentals. |
| Casual Share | Casual rentals as a share of all rentals. |
| Average Rentals per Day | Mean rentals per day. Compares groups with different numbers of days. |
| Number of Days | Days with rentals in the current selection. |
| Year-over-Year Change | Growth in rentals from 2011 to 2012. Ignores the Year filter. |
| Added Rentals | Rentals gained from 2011 to 2012. Ignores the Year filter. |
| Peak Hour | Hour of day with the most rentals. |
| 7-Day Average | Mean rentals over the current day and the six before it. |
| Average Temperature | Mean daily temperature in Celsius. |
| Arrivals | Rentals that end at the station or zone. |
| Net Outflow | Departures minus arrivals. Above zero, more bikes leave than arrive. |
| Rentals per Dock | Departures divided by dock capacity. |
| Average Ride Length | Mean ride length in minutes. |
| Median Ride Length | Middle ride length in minutes. Less affected by very long rides. |
| Round Trip Share | Rentals that end at the station where they started. |
| Active Renters | Different renters with at least one rental in the selection. |
| Repeat Renter Share | Active renters with two or more rentals in the selection. |
| Rentals per Renter | Mean rentals per active renter. |
| Bikes Used | Different bikes with at least one rental. |
| Rentals per Bike | Mean rentals per bike used. |
| Bike Hours | Total riding time in hours. |
| Scenario Added Rentals | Sum of the three planner levers. Arithmetic on 2012, not a forecast. |
| Scenario Growth | Added rentals as a share of all 2012 rentals. |

Chart helpers:

| Measure | Meaning |
| --- | --- |
| Docks | Dock capacity of the selected stations. |
| Longitude | Station position, east to west. |
| Latitude | Station position, south to north. |
| Renters | Renters in the renter list, with or without rentals. |
| Bikes | Bikes, grouped by how many rentals each one made. |
| Scenario Peak | 2012 rentals at 08:00, 17:00 and 18:00 on working days, times the chosen rate. |
| Scenario Midday | 2012 rentals from 10:00 to 15:59 on working days, times the chosen rate. |
| Scenario Weekend | 2012 casual rentals on weekends and holidays, times the chosen rate. |
| Scenario by Lever | Added rentals split by lever, for the planner chart. |

Four hidden text measures supply captions on the KPI cards.

Main DAX:

```dax
Total Rentals = COUNTROWS(Trips)

Average Rentals per Day = DIVIDE([Total Rentals], [Number of Days])

Year-over-Year Change = 
VAR Rentals2011 = CALCULATE([Total Rentals], Calendar[Year] = 2011)
VAR Rentals2012 = CALCULATE([Total Rentals], Calendar[Year] = 2012)
RETURN DIVIDE(Rentals2012 - Rentals2011, Rentals2011)

Peak Hour = 
VAR TopHour = MAXX(TOPN(1, VALUES(Trips[Hour]), [Total Rentals], DESC, Trips[Hour], ASC), Trips[Hour])
RETURN IF([Total Rentals] > 0, FORMAT(TopHour, "00") & ":00")

7-Day Average = 
IF(
    NOT ISBLANK([Total Rentals]),
    CALCULATE([Average Rentals per Day], DATESINPERIOD(Calendar[Date], MAX(Calendar[Date]), -7, DAY))
)

Arrivals = CALCULATE([Total Rentals], USERELATIONSHIP(Trips[End Station ID], Stations[Station ID]))
```

## Checks

54 comparisons between the saved file and pandas (27 totals and 27 breakdowns) all match.

## Rebuild

`py -3 scripts/build_powerbi_project.py --force` recreates the editable project
(`Project_Dashboard.pbip` and its two folders) from the root folder. Git ignores those files,
and they are not needed to use the `.pbix`.

The rebuilt project opens without data. Click **Refresh now**. If Power BI reports a "cyclic
reference", close the message, click **Apply changes** and wait for it to finish, then click
**Refresh now** again. The saved `.pbix` does not need this.
