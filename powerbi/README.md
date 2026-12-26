# Part D — Power BI dashboard

Open [Project_Dashboard.pbix](Project_Dashboard.pbix) in Power BI Desktop. It already
contains the data, so it opens ready to use.

**On another computer:** go to Transform data > Edit parameters and set `ProjectFolder`
to the folder that contains `data`, `sql` and `powerbi`. Then refresh.

**For submission:** File > Export > PDF gives a copy for the report.

## The story, page by page

| Page | Question it answers | Main message (all 2011–2012 data) |
| --- | --- | --- |
| Executive Demand Overview | Where are we now? | Rides grew 65%; registered riders brought 84% of the added rides |
| Calendar, Weather & Seasonal Patterns | What moves demand? | Summer days carry 2.2 times the rides of winter days |
| Hourly and User-Type Analysis | Who rides, and when? | 08:00, 17:00 and 18:00 carry 32% of working-day rides |
| Growth Decisions | What should we do next? | Four actions to test, each with evidence and a measure to track |
| Definitions and Limitations | How do I read the numbers? | Metric definitions and data limits |

**Interactions:** the side menu switches pages (hold Ctrl while clicking in Power BI
Desktop). Year, Season, Day type and Weather filters stay in sync across the first three
pages. Selecting a mark filters the other visuals. *Rentals by user type* drills from year
to quarter to month. Headlines and the "What it means" strips describe all the data and do
not change with the filters.

## Growth planner

On **Growth Decisions**, choose a growth rate from 0% to 20% for three groups of 2012 rides:

| Lever | Rides it covers | 2012 rides |
| --- | --- | ---: |
| Commuter peak | Working days at 08:00, 17:00 and 18:00 | 466,942 |
| Midday | Working days, 10:00–15:59 | 337,471 |
| Weekend casual | Casual rides on weekends and holidays | 187,834 |

The groups do not overlap. At 10% each, they add 99,225 rides, or 4.8% of the 2012 total.
This is arithmetic, **not a forecast**: nothing in the data shows that an offer would reach
a given rate.

## Data model

| Table | Rows | Role |
| --- | ---: | --- |
| Calendar | 731 | Dates, seasons, weekdays and day types; filters Daily and Hourly |
| Weather | 4 | Weather categories; filters Daily and Hourly |
| Daily | 731 | Source of every rental total |
| Hourly | 17,379 | Source of hourly averages and the growth planner |
| Peak, Midday and Weekend Lever; Lever Names | 5, 5, 5, 3 | Choices and labels for the growth planner; not linked to other tables |

Daily and hourly rows describe the same rentals, so never add them together. Synthetic
trips and stations are not in this report.

The Weather slicer uses the day's category in daily visuals and the hour's category in
hourly visuals. The two can therefore cover different rentals when it is set.

## Measures

| Measure | Business meaning |
| --- | --- |
| Total Rentals | All rides, casual plus registered. Daily table only, so hourly rows are never double-counted. |
| Registered Rentals | Rides by registered users. Counts rides, not people. |
| Casual Rentals | Rides by casual users. Counts rides, not people. |
| Registered Share | Registered rides as a share of all rides. |
| Casual Share | Casual rides as a share of all rides. |
| Average Rentals per Day | Mean rides per day. Compares groups that contain different numbers of days. |
| Average Rentals per Hour | Mean rides per recorded hour. The 165 missing hours are left out, not counted as zero. |
| Average Registered per Hour | Mean registered rides per recorded hour. |
| Average Casual per Hour | Mean casual rides per recorded hour. |
| Year-over-Year Change | Growth in total rides from 2011 to 2012. Ignores the Year slicer; follows the other slicers. |
| Peak Hour | Hour of day with the highest mean rides. Shows when to have most bikes and staff ready. |
| 7-Day Average | Mean rides over the current day and the six before it. Smooths out weekday effects. |
| Average Temperature | Mean daily temperature in Celsius, converted from the normalised source value. |
| Number of Days | Days included in the current selection. |
| High-Demand Days | Days at or above the 90th percentile of all 731 days (7,290 rides). |
| Added Registered Rentals | Registered rides gained from 2011 to 2012. Ignores the Year filter. |
| Added Casual Rentals | Casual rides gained from 2011 to 2012. Ignores the Year filter. |
| Scenario Peak Rides | 2012 rides at 08:00, 17:00 and 18:00 on working days, times the chosen rate. |
| Scenario Midday Rides | 2012 rides from 10:00 to 15:59 on working days, times the chosen rate. |
| Scenario Weekend Rides | 2012 casual rides on weekends and holidays, times the chosen rate. |
| Scenario Added Rides | Sum of the three levers. Arithmetic on 2012 rides, not a forecast. |
| Scenario Rides by Lever | Added rides split by lever, for the planner chart. |
| Scenario Growth | Added rides as a share of all 2012 rides. |

Four hidden text measures supply the captions on the KPI cards.

Main DAX:

```dax
Total Rentals = SUM(Daily[Rentals])

Average Rentals per Day = AVERAGE(Daily[Rentals])

Year-over-Year Change = 
VAR Rentals2011 = CALCULATE([Total Rentals], Calendar[Year] = 2011)
VAR Rentals2012 = CALCULATE([Total Rentals], Calendar[Year] = 2012)
RETURN DIVIDE(Rentals2012 - Rentals2011, Rentals2011)

Peak Hour = 
VAR HourlyMeans = ADDCOLUMNS(VALUES(Hourly[Hour]), "@Mean", [Average Rentals per Hour])
VAR TopHour = MAXX(TOPN(1, HourlyMeans, [@Mean], DESC, Hourly[Hour], ASC), Hourly[Hour])
RETURN IF(NOT ISBLANK([Average Rentals per Hour]), FORMAT(TopHour, "00") & ":00")

7-Day Average = 
IF(
    NOT ISBLANK([Total Rentals]),
    CALCULATE([Average Rentals per Day], DATESINPERIOD(Calendar[Date], MAX(Calendar[Date]), -7, DAY))
)

High-Demand Days = 
VAR Threshold = CALCULATE(PERCENTILE.INC(Daily[Rentals], 0.9), REMOVEFILTERS(Daily))
RETURN COUNTROWS(FILTER(Daily, Daily[Rentals] >= Threshold)) + 0
```

## Checks

The measures were queried in Power BI Desktop and compared with the
[Part C SQL results](../sql/results/): totals, user shares, averages by season, weekday,
day type and weather, 2011–2012 growth (64.88%), the 17:00 peak and the 74 high-demand
days all match. The growth and planner measures were compared with pandas, including a
second set of growth rates, and also match.

## Rebuild

`py -3 scripts/build_powerbi_project.py --force` recreates the editable project
(`Project_Dashboard.pbip` and its two folders of JSON and TMDL files) from the root folder.
Git ignores those generated files. Rebuilding replaces edits made to that project, but does
not change the `.pbix`.
