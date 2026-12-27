"""PDF and Word versions of the Part D / Module 4 Power BI report. How the dashboard was built and what every chart shows.

Figures quoted in the text are calculated from the CSV files. Those in CHARTS were checked against the same files. Screenshots are in report/figures/powerbi.
"""
from pathlib import Path

from build_powerbi_project import HELPERS, MEASURES, load
from report_tools import Report

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report/figures/powerbi"
report = Report("Power BI Module Report")
p, bullets, steps, table = report.p, report.bullets, report.steps, report.table


# Dashboard page -> (chart title, what it represents, what we see)
CHARTS = {
    "01_executive": [
        ("Six KPI cards", "Total, registered and casual rentals, average rentals per day, growth from 2011 to 2012, and the busiest hour.", "99,552 rentals in 730 days. 81.2% are registered. The busiest hour is 17:00, with 10.2% of all rentals."),
        ("Daily rentals and 7-day average", "One point per day. The grey line is the actual count and the teal line is the average of that day and the six before it.", "Demand rises to the warm months, falls in winter, and is higher in 2012. The best day is 9 Sep 2012 (278). The lowest is 26 Jan 2011 (8)."),
        ("Growth by month", "The percentage change in each month's rentals from 2011 to 2012. The three teal bars are the fastest-growing months.", "Every month grew. March grew most (164%) and June least (42%)."),
        ("Where the added rentals came from", "The extra rentals in 2012 compared with 2011, by day type. Colours split registered and casual riders.", "Working days added most, mainly from registered riders (15,255 extra)."),
        ("Rentals by user type", "Total rentals per year, split by user type. Drill down to see quarters and months.", "Both groups grew. Registered rentals rose from 30,298 to 50,523 and casual from 7,365 to 11,366."),
    ],
    "02_calendar_weather": [
        ("Average daily rentals by month and year", "Average rentals per day in each month, with one line per year.", "The 2012 line is above 2011 in every month. The peak is June in 2011 (142.6) and September in 2012 (218.7)."),
        ("By season", "Average rentals per day in each season.", "Summer is highest (170.3) and winter lowest (78.6)."),
        ("By weather of the day", "Average rentals per day, grouped by the day's most common weather.", "Clear days average 144.8, misty days 120.7 and days with light rain or snow 57.3."),
        ("Temperature and daily rentals", "Each dot is one day. Position across shows temperature and height shows rentals.", "Warmer days usually have more rentals (correlation 0.64). The rise levels off on the hottest days."),
    ],
    "03_weekday_demand": [
        ("By weekday", "Average rentals per day for each weekday. The highest day is highlighted.", "Thursday is highest (141.8) and Sunday lowest (126.0). The differences are small."),
        ("By day type", "Average rentals per day on working days, weekends and holidays.", "Working days average 139.0, weekends 132.3 and holidays 115.0. There are only 21 holidays."),
        ("Demand level mix", "All days are ranked and split into three equal groups: low, medium and high demand. Each column shows the share of each group in a season.", "53% of summer days are high demand, against 4% of winter days."),
    ],
    "04_hourly_users": [
        ("Hourly profile by schedule", "Average rentals per day in each hour. One line is for working days and one for non-working days.", "Working days peak at 17:00 (15.8), with a second peak at 08:00 (14.5). Non-working days have one wide peak from midday (11.4 at 12:00)."),
        ("Hourly profile by user type", "Average rentals per day in each hour for registered and casual riders.", "Registered riders follow commuting times and peak at 17:00 (11.7). Casual riders peak in the afternoon (2.3 at 16:00)."),
        ("User mix by season", "Each column is 100% of a season's rentals, split into registered and casual shares.", "The casual share is largest in spring (22.3%) and smallest in winter (12.8%)."),
        ("Average rentals by weekday and hour", "A heatmap. Rows are weekdays, columns are hours, and a brighter cell means more rentals.", "Bright cells mark the commuter hours from Monday to Friday, and late morning to late afternoon at weekends. Tuesday at 17:00 is highest (16.4)."),
    ],
    "05_stations": [
        ("Departures and arrivals by station", "Two bars per station: rides that start there and rides that end there.", "Departures vary from 2,121 to 3,858. Arrivals are nearly even (2,695 to 2,917)."),
        ("Net outflow by station", "Departures minus arrivals. A positive value means more bikes leave than arrive.", "Lincoln Memorial loses most (+1,163). Eastern Market gains most (-701)."),
    ],
    "06_map_docks": [
        ("Station map: departures", "Each bubble is a station at its longitude and latitude. A bigger bubble means more departures. Orange marks tourist areas.", "The larger bubbles are the tourist-area stations in the centre and south-west."),
        ("Station map: arrivals", "The same map, with bubble size for rides that end at the station.", "Bubbles are almost the same size, because end stations were picked at random."),
        ("Dock capacity and departures", "Each dot is a station. Position across shows its docks and height shows its departures.", "Larger stations tend to have more departures, but the link is moderate (correlation 0.51)."),
        ("Departures per dock by station", "Departures divided by the number of docks, which shows how hard each dock works.", "34th & M St NW is highest (218) and Union Station lowest (58)."),
        ("Departures per dock by zone", "Zone departures divided by the zone's total docks.", "Georgetown is highest (172) and Northeast lowest (100)."),
    ],
    "07_station_hours": [
        ("Departures by station and hour", "A heatmap. Rows are stations, columns are start hours, and a brighter cell means more departures.", "The brightest cell is Lincoln Memorial at 17:00 (492). Few rides start between 02:00 and 05:00 at any station."),
    ],
    "08_zones": [
        ("Rentals from start zone to end zone", "A matrix of flows. Read across a row to see where rides from that zone end.", "The largest flows are within Northwest (6,844) and from Downtown to Northwest (6,800)."),
        ("Departures and arrivals by zone", "Rentals that start and end in each zone, side by side.", "Downtown has more departures than arrivals. Northwest has more arrivals."),
        ("Net outflow by zone", "Departures minus arrivals for each zone.", "Downtown, National Mall and Georgetown are positive. The other six zones are negative."),
        ("User mix by start zone", "Each bar is 100% of a zone's rentals, split into casual and registered shares.", "Casual riders have the largest share in Georgetown (35%) and the smallest in Southwest (12%)."),
    ],
    "09_ride_length": [
        ("Three KPI cards", "Median ride length, average ride length, and the share of rentals that end where they started.", "The median is 12.0 minutes and the average 14.3, because a few rides are very long. 4.0% are round trips."),
        ("Rentals by ride length", "A histogram. Each column counts the rides in a 5-minute band, split by user type.", "67% of rides are shorter than 15 minutes, and 0.4% last an hour or more."),
        ("Median by user type", "The middle ride length for each user type.", "20 minutes for casual riders and 11 for registered riders."),
        ("Average ride length by start hour", "Average minutes per ride in each start hour, with one line per user type.", "Both lines are nearly flat. Casual rides are longer at every hour. The early-morning bumps come from few rides."),
    ],
    "10_ride_length_groups": [
        ("By start zone", "Average ride length for rides that start in each zone.", "Georgetown is highest (16.2 minutes), because it has the largest casual share."),
        ("By season", "Average ride length in each season.", "From 13.6 minutes in winter to 14.7 in spring."),
        ("By weather at the time", "Average ride length in each weather category.", "Little change across the first three groups (13.9 to 14.4). Heavy rain has only 6 rentals, so ignore its bar."),
    ],
    "11_renters": [
        ("Three KPI cards", "Renters with at least one rental, the share with two or more, and average rentals per renter.", "19,215 active renters, 90.2% of them repeat renters, with 5.2 rentals each on average."),
        ("Renters by number of rentals", "How many renters took 0, 1, 2 or more rentals over the two years, split by user type.", "Two rentals is the most common count (2,492 renters). Casual renters are mostly on the left and registered on the right."),
        ("Active renters by month and year", "Number of different renters with at least one rental in each month.", "2012 is above 2011 in every month. The peak is September 2012 (5,444)."),
        ("Renters by home zone", "Number of renters living in each zone, split by user type.", "Northwest has most (5,533), because it has the most stations in the dataset."),
        ("Renters by signup year", "Number of renters by the year they signed up.", "Casual renters (8,000) have no signup year. For registered renters, 2011 is most common (5,405)."),
    ],
    "12_bikes": [
        ("Three KPI cards", "Different bikes used, average rentals per bike, and total hours ridden.", "2,500 bikes, 39.8 rentals each on average, 23,746 hours in total."),
        ("Bikes by rentals made", "Number of bikes in each band of rentals made.", "90% of bikes made 30 to 49 rentals, so use is even."),
        ("Hours ridden by bike", "Total riding time of each bike, highest first.", "The most used bike was ridden for 16.5 hours. The top bikes are very close."),
    ],
    "13_weather_conditions": [
        ("By temperature", "Number of rentals in each 5 °C band.", "The largest group is 20 to 25 °C (25,813)."),
        ("By feels-like", "Number of rentals in each 10 °C band of feels-like temperature.", "The largest group is 20 to 30 °C (36,857)."),
        ("By humidity", "Number of rentals in each 10-point humidity band.", "The two largest groups are 40 to 50% and 50 to 60%. 15 rentals have no valid reading."),
        ("By wind speed", "Number of rentals in each wind band, on the dataset's own scale.", "The 15 to 20 band has most (30,031). Few rentals are in strong wind."),
        ("By weather at the time", "Number of rentals in each weather category.", "71% of rentals are in clear or partly cloudy weather."),
    ],
    "14_growth": [
        ("Four decision cards", "Each card gives one action, the figure behind it, the reason, and what to track.", "The actions are to protect commuter peaks, turn casual riders into members, fill the midday gap, and plan for winter and wet days."),
        ("Three growth selectors", "The user picks a growth rate from 0% to 20% for commuter peak, midday and weekend casual rentals.", "The default is 10% for each. The three groups do not overlap."),
        ("Added rentals and Total growth cards", "The extra rentals at the chosen rates, as a number and as a share of all 2012 rentals.", "At 10% each: 2,996 rentals, or 4.8%."),
        ("Added rentals by lever", "The extra rentals from each of the three groups at the chosen rates.", "At 10%, commuter peak adds 1,421, midday 999 and weekend casual 576."),
    ],
    "15_definitions": [
        ("Metric definitions", "A table with the meaning of the 26 main measures.", "Use it to check how a number was calculated."),
        ("Data and limits", "Text on the data source, how it was made, missing values and limits.", "Read it before using a figure outside this project."),
    ],
}


def page(name, title, caption, built, reads):
    """One dashboard page: heading, screenshot, how it was built and what it shows."""
    report.need(6.6)  # keeps the chart table next to its screenshot
    if report.figures:
        report.word_break()
    report.figure(FIG / f"{name}.png", caption, 0.9, title, (f"<b>How we made it.</b> {built}", f"<b>What it shows.</b> {reads}"), word_share=1)
    table(["Chart", "What it represents", "What we see"], [(f"<b>{a}</b>", b, c) for a, b, c in CHARTS[name]], [1.5, 2.9, 2.9])


# ---------- figures used in the text ----------
trips, stations, renters, day = load()
year, season = day.groupby("year").cnt.sum(), day.groupby("season").cnt.mean()
work = trips[trips.workingday == 1]
peak = work.hr.isin([8, 17, 18]).mean()
casual_off = (trips[trips.member_type == "casual"].workingday == 0).mean()
zones = trips.start_zone.value_counts()
net = zones - trips.end_zone.value_counts()
median = trips.groupby("member_type").duration_min.median()
per, bikes = trips.renter_id.value_counts(), trips.bike_id.value_counts()
sid = stations.set_index("station_id")
top = trips.start_station_id.value_counts()
dock = (top / sid.dock_capacity).sort_values()
tourist = trips.start_station_id.map(sid.is_tourist_area).mean()
casual_zone = trips.assign(c=trips.member_type == "casual").groupby("start_zone").c.mean()
early = (trips.year < trips.renter_id.map(renters.set_index("renter_id").signup_year)).sum()

# ---------- cover and summary ----------
report.cover("Power BI Module Report", "Part D: an interactive dashboard for bike sharing demand", "Group 02 · Data Visualization, Assignment 02",
             "Toqir Dar 2024-DS-34 · Abdullah Amjad 2024-DS-55 · Essam Bhatti 2024-DS-10 · Huzaifa Muzammil 2024-DS-47")
p("1. Summary", "h1")
p("We built one Power BI dashboard, <b>powerbi/Project_Dashboard.pbix</b>, on our enhanced bike sharing dataset. It covers demand over time, weather, riders, stations, zones, ride length, renters and bikes, and ends with four decisions to test.")
n_charts = sum(len(v) for v in CHARTS.values())
table(["Item", "Dashboard"], [
    ["Data", f"{len(trips):,} rentals, {len(stations)} stations, {len(renters):,} renters and {len(bikes):,} bikes, January 2011 to December 2012"],
    ["Pages", str(len(CHARTS))],
    ["Charts and matrices", "45"],
    ["KPI cards", "17"],
    ["Filters", "Year, Season, User type and Start zone, plus three planner selectors"],
    ["DAX measures", f"{len(MEASURES)} main measures, {len(HELPERS)} chart helpers and 4 caption measures"],
], [1.3, 5])
p("<b>Main findings</b>", "p")
bullets(f"Rentals grew {year[2012] / year[2011] - 1:.1%}, from {year[2011]:,} in 2011 to {year[2012]:,} in 2012.",
        f"An average summer day had {season['Summer']:,.0f} rentals, {season['Summer'] / season['Winter']:.1f} times an average winter day ({season['Winter']:,.0f}).",
        f"Three hours (08:00, 17:00 and 18:00) carried {peak:.0%} of working-day rentals.",
        f"Weekends and holidays carried {casual_off:.0%} of casual rentals.",
        f"The median casual ride lasted {median['casual']:.0f} minutes, against {median['registered']:.0f} for registered riders.")

# ---------- data ----------
p("2. The enhanced dataset", "h1")
p("The original UCI files only count rentals per day and per hour. They have no stations, trips or riders. Following our supervisor's advice, we redesigned the data at trip level. The enhanced dataset keeps the calendar and weather fields and adds locations, renters, bikes and ride length.")
p("<b>How it was made.</b> Our script generate_enhanced_dataset.py simulated the rentals from the UCI hourly file. It is a sample of about 3% of the real volume. It keeps the real pattern by date, hour, user type and weather. "
  "Start stations and ride length follow rules in the script. End stations, bikes, home zones and signup years were assigned at random. The individual rentals are therefore not real trip records.")
p("<b>Difference from Parts B and C.</b> Those parts report the original UCI total of 3,292,679 rentals. This dashboard reports the 99,552 rentals of the enhanced dataset. Shares and patterns can be compared between the parts, but counts cannot.")

# ---------- method ----------
p("3. How we built the dashboard", "h1")
steps("<b>Loaded the data with Power Query.</b> Each query picks the columns it needs, sets data types and gives fields readable names. A <i>ProjectFolder</i> parameter holds the folder path, so the report can be moved to another computer.",
      "<b>Prepared the fields.</b> Weather values were converted to normal units with the formulas from Part B. Ride length, temperature, humidity and wind were grouped into bands.",
      "<b>Built a star schema.</b> Lookup tables for dates, stations, renters and bikes filter one table of rentals.",
      "<b>Wrote DAX measures.</b> All measures sit in one Key Measures table, each with a description.",
      "<b>Designed the pages.</b> Every page has the same menu on the left and a headline that states the main point. Chart pages also have filters and a short note.",
      "<b>Checked the numbers.</b> We compared the dashboard with pandas (section 6).")
p("A Python script, build_powerbi_project.py, generates the data model and page layouts as a Power BI project. We opened the project in Power BI Desktop, loaded the data and saved it as a .pbix file. This keeps every page in the same style and makes each step repeatable.")
p("Data model", "h2")
table(["Table", "Rows", "Role"], [
    ["Trips", f"{len(trips):,}", "One row per rental. Source of every measure."], ["Calendar", f"{len(day)}", "Dates, seasons, weekdays, day types, daily weather and demand level"],
    ["Stations", str(len(stations)), "Name, zone, position, docks and tourist area"], ["Renters", f"{len(renters):,}", "User type, home zone and signup year"], ["Bikes", f"{len(bikes):,}", "One row per bike"],
    ["Peak, Midday and Weekend Lever; Lever Names", "5, 5, 5, 3", "Choices for the growth planner; not linked to other tables"]], [2.4, 0.9, 3.8])
bullets("<b>Two links to Stations.</b> A rental has a start and an end station. The start link is active. Arrivals use the second link through USERELATIONSHIP.",
        "<b>Daily weather.</b> Weather can change during a day, so daily averages use the weather with the most rentals that day. Charts of single rentals use the weather at the time.",
        "<b>station_hour_summary.csv is not loaded.</b> It is a summary of the trips file, and the Station Hours page shows the same departures.")
p("Design choices", "h2")
bullets("<b>Readable pages.</b> Each page covers one topic with at most five charts.",
        "Blue always means registered riders and orange means casual riders in user-type charts. Teal marks the main message or a single series. Purple and green show a pair, such as departures and arrivals.",
        "Clicking a mark filters the other charts on that page. Filters stay in sync between pages.",
        "On the first page, <i>Rentals by user type</i> drills down from year to quarter to month.")

# ---------- pages ----------
report.need(7)
report.word_break()
p("4. The dashboard, page by page", "h1")
p("Each page has a screenshot, a note on how we made it, and a table that explains every chart. All figures are for both years with no filters applied.")
page("01_executive", "4.1 Executive Demand Overview", "Six KPI cards, daily trend, growth by month, source of growth and user split.",
     "The cards use measures such as Total Rentals and Year-over-Year Change. The line chart pairs daily rentals with a 7-day average, which smooths out weekday effects.",
     "Registered riders brought 83% of the added rentals, and 72% of the added rentals came on working days.")
page("02_calendar_weather", "4.2 Calendar, Weather & Seasonal Patterns", "Demand by month, season, weather and temperature.",
     "These charts use average rentals per day, because seasons and weather groups contain different numbers of days. The scatter plot has one point per day.",
     "Warm, dry days had more rentals. These are associations, not proof of cause.")
page("03_weekday_demand", "4.3 Weekdays and Demand Levels", "Demand by weekday and day type, and the mix of low, medium and high demand days.",
     "The bars show average rentals per day. Demand levels are three equal groups of days, set by a calculated column, and the stacked columns show their share in each season.",
     "Weekdays differ little. The season matters far more.")
page("04_hourly_users", "4.4 Hourly and User-Type Analysis", "Hourly profiles, user mix by season, and a weekday by hour heatmap.",
     "Rentals in each hour are divided by the number of days, so working days and weekends can be compared fairly. The heatmap is a matrix with a colour scale on its background.",
     "Working days have two commuter peaks, at 08:00 and 17:00. Weekend demand rises slowly and stays high through the afternoon.")
page("05_stations", "4.5 Stations", "Departures, arrivals and net outflow by station.",
     "Departures use the active link to Stations and arrivals use the second link. Net Outflow is departures minus arrivals. Scroll in Power BI to see all 36 stations.",
     f"{sid.station_name[top.index[0]]} starts the most rentals ({top.iloc[0]:,}).")
page("06_map_docks", "4.6 Map and Docks", "Station maps, dock capacity and departures per dock.",
     "The maps are scatter charts of longitude and latitude. They need no online map service, but they have no street background. Rentals per Dock divides departures by dock capacity.",
     f"Tourist-area stations start {tourist:.0%} of the rentals. {sid.station_name[dock.index[-1]]} has the most departures per dock ({dock.iloc[-1]:,.0f}).")
page("07_station_hours", "4.7 Station Hours", "Heatmap of departures by station and hour.",
     "A matrix with 36 stations as rows and 24 hours as columns, using the same colour scale as the other heatmaps. Scroll in Power BI to see every station.",
     "Tourist stations are busiest at 17:00. Stations in Northwest, Northeast, West End and Capitol Hill are busiest at 08:00 overall.")
page("08_zones", "4.8 Zone Flows", "Origin-destination matrix, departures against arrivals, and user mix by zone.",
     "The matrix puts start zones in rows and end zones in columns.",
     f"{zones.index[0]} has the largest net outflow ({net[zones.index[0]]:+,}) and Northwest the largest net inflow ({net['Northwest']:+,}). Casual riders start {casual_zone['Georgetown']:.0%} of rentals in Georgetown.")
page("09_ride_length", "4.9 Ride Length", "Three cards, ride length distribution, median by user type and average by hour.",
     "Power Query groups ride length into 5-minute bands for the histogram. We compare user types with the median, because a few rides are very long.",
     f"The median casual ride lasts {median['casual']:.0f} minutes and the median registered ride {median['registered']:.0f}.")
page("10_ride_length_groups", "4.10 Ride Length by Group", "Average ride length by start zone, season and weather.",
     "All three charts use the Average Ride Length measure and start at zero, so small differences look small.",
     "Differences by zone and season follow the share of casual riders.")
page("11_renters", "4.11 Renters", "Three cards, rentals per renter, active renters, home zone and signup year.",
     "A calculated column counts the rentals linked to each renter, then groups them into bands.",
     f"{(per > 1).mean():.0%} of active renters rode more than once, and {len(renters) - len(per)} renters have no rental in the two years.")
page("12_bikes", "4.12 Bikes", "Three cards, rentals per bike and hours per bike.",
     "The Bikes table has one row per bike in the trips file. The left chart covers both years and does not follow the filters. The cards and the right chart do.",
     f"Bikes made {bikes.min()} to {bikes.max()} rentals each. Bikes were assigned at random, so an even spread is expected.")
page("13_weather_conditions", "4.13 Weather Conditions", "Rentals by temperature, feels-like temperature, humidity, wind and weather.",
     "The normalised values were converted back with the same formulas as Part B, then grouped into bands.",
     "The bars count rentals, and some conditions occur more often than others. To compare demand, use the daily averages in 4.2.")
page("14_growth", "4.14 Growth Decisions", "Four suggested actions and a what-if planner.",
     "Three small tables hold growth rates from 0% to 20%. SELECTEDVALUE reads the chosen rate, and the scenario measures multiply it by the matching 2012 rentals.",
     "At 10% for each group, the planner adds 2,996 rentals, or 4.8% of the 2012 total. This is arithmetic, not a forecast.")
page("15_definitions", "4.15 Definitions and Limitations", "Metric definitions and data limits.",
     "The table is filled from the same list that creates the measures, so the definitions always match the report.",
     "It documents each metric, how the dataset was made and what it cannot show.")

# ---------- coverage ----------
p("5. Coverage check", "h1")
p("We checked that the dashboard uses the whole dataset. The rule was that <b>every column must be used by at least one chart, map, matrix or card</b>. All 41 columns in the trips, stations and renters files pass. Start and end times appear as the start hour and the ride length.")
table(["Columns", "Power BI page"], [
    ["ride_id, dteday, yr, mnth, member_type", "Executive Demand Overview"], ["season, weathersit, temp", "Calendar, Weather & Seasonal Patterns; Weather Conditions"], ["weekday, workingday, holiday", "Weekdays and Demand Levels"],
    ["hr, started_at", "Hourly and User-Type Analysis"], ["start and end station id and name", "Stations"], ["latitude, longitude, dock_capacity, is_tourist_area", "Map and Docks"], ["zone, start_zone, end_zone", "Zone Flows"],
    ["duration_min, ended_at", "Ride Length"], ["renter_id, home_zone, signup_year", "Renters"], ["bike_id", "Bikes"], ["atemp, hum, windspeed", "Weather Conditions"]], [3.4, 3.6])
report.need(2.5)
p("Assignment requirements for Part D", "h2")
table(["Requirement", "Dashboard"], [
    ["At least 3 pages with the named topics", "15 pages, including all three named pages"], ["At least 5 KPI cards", "6 on the overview, 9 on topic pages and 2 in the planner"], ["At least 8 visuals, covering the listed types", "45 charts and matrices; every listed type is present"],
    ["At least 3 slicers", "Year, Season, User type and Start zone, plus 3 planner selectors"], ["At least 4 DAX measures, explained", f"{len(MEASURES)} measures, defined on the Definitions page"], ["Useful interactions", "Cross-filtering, synced filters, drill-down and what-if selectors"],
    ["Insight statements and definitions", "Headline on every page, a note on each chart page, and a definitions page"]], [3, 4])

# ---------- DAX and checks ----------
p("6. Key measures and checks", "h1")
by = {n: (d, m) for n, d, _, m in MEASURES}
for name in ("Total Rentals", "Average Rentals per Day", "Year-over-Year Change", "7-Day Average", "Arrivals", "Net Outflow", "Repeat Renter Share"):
    dax, meaning = by[name]
    code = f"{name} =" + (dax if dax.startswith("\n") else f" {dax}")
    report.code(meaning, code)
p("Checks", "h2")
bullets("<b>Numbers.</b> We ran 54 comparisons between the data model and pandas: 27 totals and 27 breakdowns, such as rentals by season, hour, station and zone. All matched.",
        "<b>Match with the source.</b> Daily rentals in the enhanced dataset follow the UCI daily totals closely (correlation 0.98). Growth is 64.3%, against 64.9% in the UCI data.",
        "<b>Saved file.</b> We reopened the saved .pbix and repeated the 54 comparisons. All matched again.",
        "<b>Menu.</b> We checked the link behind every menu button on all 15 pages. Each one points to the page it names.",
        "<b>Layout.</b> We looked at every page in Power BI Desktop and fixed cut-off labels and hidden rows. Charts that still need scrolling say so in their titles.")

report.need(2)
p("7. Limitations", "h1")
bullets("The rentals are simulated. Differences between stations, zones and user types partly come from rules in our script, so they show the method rather than facts about real stations.",
        "The data covers one city and two years, so one year of growth is not a long-term trend.", "It has no prices, costs or live bike counts, and it cannot show shortages.",
        f"Signup years are not reliable: {early:,} rentals happen before their renter's signup year.", "One day, 29 October 2012, has no rentals in the dataset.", "The station maps show positions only, without streets.")
p("8. How to open the dashboard", "h1")
steps("Open powerbi/Project_Dashboard.pbix in Power BI Desktop. The data is already inside.", "To refresh on another computer, go to Transform data, then Edit parameters, and set ProjectFolder to the project folder.",
      "Hold Ctrl and click on the menu to change page inside Power BI Desktop. A normal click works in the published report.")

report.save(ROOT / "report/pdf/Power_BI_Module_Report.pdf", ROOT / "report/docx/Power_BI_Module_Report.docx")
