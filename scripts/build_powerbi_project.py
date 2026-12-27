"""Build the Part D Power BI project (powerbi/Project_Dashboard.pbip) from data/enhanced.

Writes the semantic model (TMDL), the report pages (PBIR) and the theme. Every page uses the
same three files: trips.csv, stations.csv and renters.csv. Insight text is calculated from
them too. Rebuilding replaces the generated folders, including anything edited in Power BI
Desktop, so it needs --force.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"
NAME = "Project_Dashboard"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
MT = "Key Measures"

# Dark theme on a gradient page. TITLE/INK/MUTED are text colours, CARD is the see-through panel.
TITLE, INK, MUTED, GRID = "#FFFFFF", "#E3EDF2", "#A9C3CE", "#2C4C5D"
CARD, CARD_CLEAR, LINE = "#0B2231", 26, "#2F5668"
GRADIENT = [(0.0, "#121A47"), (0.5, "#0D4A66"), (1.0, "#21A396")]  # top left to bottom right
REGISTERED, CASUAL, GREY = "#338CED", "#E76624", "#8CA6B3"
WORKING, NON_WORKING = "#9887EF", "#00A888"

WEATHER = {1: "Clear / Partly cloudy", 2: "Mist / Cloudy", 3: "Light rain / snow", 4: "Heavy rain / snow / fog"}
SEASON = {1: "Winter", 2: "Spring", 3: "Summer", 4: "Fall"}
WEEKDAY = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 0: "Sun"}

# name, DAX, format, meaning (used for model descriptions, the definitions page and the report)
MEASURES = [
    ("Total Rentals", "COUNTROWS(Trips)", "#,0", "All rentals, casual plus registered. One row in Trips is one rental."),
    ("Registered Rentals", "CALCULATE([Total Rentals], KEEPFILTERS(Trips[User Type] = \"Registered\"))", "#,0", "Rentals by registered users. Counts rentals, not people."),
    ("Casual Rentals", "CALCULATE([Total Rentals], KEEPFILTERS(Trips[User Type] = \"Casual\"))", "#,0", "Rentals by casual users. Counts rentals, not people."),
    ("Registered Share", "DIVIDE([Registered Rentals], [Total Rentals])", "0.0%", "Registered rentals as a share of all rentals."),
    ("Casual Share", "DIVIDE([Casual Rentals], [Total Rentals])", "0.0%", "Casual rentals as a share of all rentals."),
    ("Average Rentals per Day", "DIVIDE([Total Rentals], [Number of Days])", "#,0.0", "Mean rentals per day. Compares groups with different numbers of days."),
    ("Number of Days", "COUNTROWS(Calendar)", "#,0", "Days with rentals in the current selection."),
    ("Year-over-Year Change", """
VAR Rentals2011 = CALCULATE([Total Rentals], Calendar[Year] = 2011)
VAR Rentals2012 = CALCULATE([Total Rentals], Calendar[Year] = 2012)
RETURN DIVIDE(Rentals2012 - Rentals2011, Rentals2011)""", "+0.0%;-0.0%;0.0%", "Growth in rentals from 2011 to 2012. Ignores the Year filter."),
    ("Added Rentals", "CALCULATE([Total Rentals], Calendar[Year] = 2012) - CALCULATE([Total Rentals], Calendar[Year] = 2011)", "#,0", "Rentals gained from 2011 to 2012. Ignores the Year filter."),
    ("Peak Hour", """
VAR TopHour = MAXX(TOPN(1, VALUES(Trips[Hour]), [Total Rentals], DESC, Trips[Hour], ASC), Trips[Hour])
RETURN IF([Total Rentals] > 0, FORMAT(TopHour, "00") & ":00")""", None, "Hour of day with the most rentals."),
    ("7-Day Average", """
IF(
    NOT ISBLANK([Total Rentals]),
    CALCULATE([Average Rentals per Day], DATESINPERIOD(Calendar[Date], MAX(Calendar[Date]), -7, DAY))
)""", "#,0.0", "Mean rentals over the current day and the six before it."),
    ("Average Temperature", "AVERAGE(Calendar[Day Temperature])", "0.0", "Mean daily temperature in Celsius."),
    ("Arrivals", "CALCULATE([Total Rentals], USERELATIONSHIP(Trips[End Station ID], Stations[Station ID]))", "#,0", "Rentals that end at the station or zone."),
    ("Net Outflow", "[Total Rentals] - [Arrivals]", "+#,0;-#,0;0", "Departures minus arrivals. Above zero, more bikes leave than arrive."),
    ("Rentals per Dock", "DIVIDE([Total Rentals], [Docks])", "#,0", "Departures divided by dock capacity."),
    ("Average Ride Length", "AVERAGE(Trips[Duration Min])", "0.0", "Mean ride length in minutes."),
    ("Median Ride Length", "MEDIAN(Trips[Duration Min])", "0.0", "Middle ride length in minutes. Less affected by very long rides."),
    ("Round Trip Share", "DIVIDE(CALCULATE([Total Rentals], Trips[Round Trip] = \"Yes\"), [Total Rentals])", "0.0%", "Rentals that end at the station where they started."),
    ("Active Renters", "DISTINCTCOUNT(Trips[Renter ID])", "#,0", "Different renters with at least one rental in the selection."),
    ("Repeat Renter Share", """
VAR PerRenter = ADDCOLUMNS(VALUES(Trips[Renter ID]), "@Rentals", [Total Rentals])
RETURN DIVIDE(COUNTROWS(FILTER(PerRenter, [@Rentals] > 1)), COUNTROWS(PerRenter))""", "0.0%", "Active renters with two or more rentals in the selection."),
    ("Rentals per Renter", "DIVIDE([Total Rentals], [Active Renters])", "0.0", "Mean rentals per active renter."),
    ("Bikes Used", "DISTINCTCOUNT(Trips[Bike ID])", "#,0", "Different bikes with at least one rental."),
    ("Rentals per Bike", "DIVIDE([Total Rentals], [Bikes Used])", "0.0", "Mean rentals per bike used."),
    ("Bike Hours", "DIVIDE(SUM(Trips[Duration Min]), 60)", "#,0", "Total riding time in hours."),
    ("Scenario Added Rentals", "[Scenario Peak] + [Scenario Midday] + [Scenario Weekend]", "#,0", "Sum of the three planner levers. Arithmetic on 2012, not a forecast."),
    ("Scenario Growth", "DIVIDE([Scenario Added Rentals], CALCULATE([Total Rentals], Calendar[Year] = 2012))", "+0.0%;-0.0%;0.0%", "Added rentals as a share of all 2012 rentals."),
]
# Building blocks for charts. They have descriptions in the model but are left off the definitions page.
HELPERS = [
    ("Docks", "SUM(Stations[Dock Capacity])", "#,0", "Dock capacity of the selected stations."),
    ("Longitude", "AVERAGE(Stations[Station Longitude])", "0.000", "Station position, east to west."),
    ("Latitude", "AVERAGE(Stations[Station Latitude])", "0.000", "Station position, south to north."),
    ("Renters", "COUNTROWS(Renters)", "#,0", "Renters in the renter list, with or without rentals."),
    ("Bikes", "COUNTROWS(Bikes)", "#,0", "Bikes, grouped by how many rentals each one made."),
    ("Scenario Peak", """
CALCULATE([Total Rentals], Calendar[Year] = 2012, Calendar[Schedule] = "Working day", Trips[Hour] IN {8, 17, 18})
    * SELECTEDVALUE('Peak Lever'[Peak Growth], 10) / 100""", "#,0", "2012 rentals at 08:00, 17:00 and 18:00 on working days, times the chosen rate."),
    ("Scenario Midday", """
CALCULATE([Total Rentals], Calendar[Year] = 2012, Calendar[Schedule] = "Working day", Trips[Hour] >= 10 && Trips[Hour] <= 15)
    * SELECTEDVALUE('Midday Lever'[Midday Growth], 10) / 100""", "#,0", "2012 rentals from 10:00 to 15:59 on working days, times the chosen rate."),
    ("Scenario Weekend", """
CALCULATE([Casual Rentals], Calendar[Year] = 2012, Calendar[Schedule] = "Non-working day")
    * SELECTEDVALUE('Weekend Lever'[Weekend Growth], 10) / 100""", "#,0", "2012 casual rentals on weekends and holidays, times the chosen rate."),
    ("Scenario by Lever", """
SUMX(
    VALUES('Lever Names'[Lever]),
    SWITCH('Lever Names'[Lever], "Commuter peak", [Scenario Peak], "Midday", [Scenario Midday], "Weekend casual", [Scenario Weekend])
)""", "#,0", "Added rentals split by lever, for the planner chart."),
]
# Short captions under the KPI cards; they follow the filters.
TEXT_MEASURES = [
    ("Days Note", 'FORMAT([Number of Days], "#,0") & " days"'),
    ("Registered Note", 'FORMAT([Registered Share], "0.0%") & " of rentals"'),
    ("Casual Note", 'FORMAT([Casual Share], "0.0%") & " of rentals"'),
    ("Peak Note", 'FORMAT(DIVIDE(MAXX(VALUES(Trips[Hour]), [Total Rentals]), [Total Rentals]), "0.0%") & " of rentals"'),
]
# page key, short menu label
MENU = [("executive_overview", "Executive Overview"), ("calendar_weather", "Calendar and Weather"), ("weekday_demand", "Weekdays and Demand"), ("hourly_users", "Hours and User Types"),
        ("stations", "Stations"), ("map_docks", "Map and Docks"), ("station_hours", "Station Hours"), ("zones", "Zone Flows"), ("ride_length", "Ride Length"), ("ride_length_groups", "Ride Length by Group"),
        ("renters", "Renters"), ("bikes", "Bikes"), ("weather_conditions", "Weather Conditions"), ("growth_decisions", "Growth Decisions"), ("definitions", "Definitions")]
SLICERS = [("Year", "Calendar", "Year"), ("Season", "Calendar", "Season"), ("User type", "Trips", "User Type"), ("Start zone", "Stations", "Zone")]
LEVERS = [("Peak Lever", "Peak Growth"), ("Midday Lever", "Midday Growth"), ("Weekend Lever", "Weekend Growth")]


# ---------- semantic model ----------
def block(text: str, tabs: int) -> str:
    return "\n".join("\t" * tabs + line.replace("    ", "\t") if line else "" for line in text.strip("\n").split("\n"))


def column(name, dtype, fmt=None, hidden=False, sort=None, key=False, summarize="none", dax=None, desc=None):
    q = f"'{name}'" if " " in name else name
    lines = [f"\t/// {desc}"] if desc else []
    lines.append(f"\tcolumn {q}" + (f" =\n{block(dax, 3)}" if dax else ""))
    lines.append(f"\t\tdataType: {dtype}")
    if hidden:
        lines.append("\t\tisHidden")
    if key:
        lines.append("\t\tisKey")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    if not dax:
        lines.append(f"\t\tsourceColumn: {name}")
    if sort:
        lines.append(f"\t\tsortByColumn: " + (f"'{sort}'" if " " in sort else sort))
    return "\n".join(lines) + "\n"


def table(name, columns, m, extra="", desc="", props=""):
    q = f"'{name}'" if " " in name else name
    return (
        f"/// {desc}\ntable {q}\n{props}\n" + "\n".join(columns) + extra
        + f"\n\tpartition {q} = m\n\t\tmode: import\n\t\tsource =\n{block(m, 4)}\n"
    )


def csv_query(file, types, renames, extra_steps="", last="Renamed"):
    typed = ", ".join(f'{{"{c}", {t}}}' for c, t in types.items())
    keep = ", ".join(f'"{c}"' for c in types)
    ren = ", ".join(f'{{"{a}", "{b}"}}' for a, b in renames.items())
    return f"""
let
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\enhanced\\{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {{{keep}}}),
    Typed = Table.TransformColumnTypes(Selected, {{{typed}}}, "en-GB"),
    Renamed = Table.RenameColumns(Typed, {{{ren}}}){extra_steps}
in
    {last}"""


def m_text(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def notes_table(name, rows, desc):
    body = ",\n        ".join(f"{{{i}, {m_text(n)}, {m_text(t)}}}" for i, (n, _, _, t) in enumerate(rows, 1))
    return table(name, [column("Order", "int64", "0", hidden=True), column("Metric", "string", sort="Order"), column("Definition", "string")],
                 f"let\n    Source = #table(type table [Order = Int64.Type, Metric = text, Definition = text], {{\n        {body}\n    }})\nin\n    Source", desc=desc)


def lookup(codes, field):
    """M expression that turns a numeric code into its label."""
    return " else ".join(f'if [{field}] = {k} then "{v}"' for k, v in list(codes.items())[:-1]) + f' else "{list(codes.values())[-1]}"'


def band(source: str, step: int, top: int, name: str, unit: str = "") -> tuple[str, str]:
    """Two M steps' bodies: numeric sort key and text label for equal-width bands."""
    key = f"Number.From(List.Min({{Number.RoundDown([{source}] / {step}) * {step}, {top}}}))"
    text = f'if [{name} No] >= {top} then "{top}+{unit}" else Text.From([{name} No]) & " to " & Text.From([{name} No] + {step}) & "{unit}"'
    return key, text


def build_model(base: Path) -> None:
    d = base / "definition"
    (d / "tables").mkdir(parents=True)
    write = lambda p, s: (d / p).write_text(s, encoding="utf-8", newline="\n")
    dump(base / "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    write("database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    names = ["Calendar", "Stations", "Renters", "Bikes", "Trips", MT, "Metric Notes"] + [t for t, _ in LEVERS] + ["Lever Names"]
    refs = "\n".join("ref table " + (f"'{n}'" if " " in n else n) for n in names)
    write("model.tmdl", (
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\n"
        "\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = " + json.dumps(["ProjectFolder"] + names) + "\n\n" + refs + "\n"))
    write("expressions.tmdl", (
        "/// Folder that contains data and powerbi. Change this on another computer.\n"
        f'expression ProjectFolder = "{ROOT}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'))
    rels = [("trips_calendar", "Trips.Date", "Calendar.Date", ""), ("trips_start", "Trips.'Start Station ID'", "Stations.'Station ID'", ""),
            ("trips_end", "Trips.'End Station ID'", "Stations.'Station ID'", "\tisActive: false\n"),
            ("trips_renter", "Trips.'Renter ID'", "Renters.'Renter ID'", ""), ("trips_bike", "Trips.'Bike ID'", "Bikes.'Bike ID'", "")]
    write("relationships.tmdl", "\n".join(f"relationship {n}\n{x}\tfromColumn: {a}\n\ttoColumn: {c}\n" for n, a, c, x in rels))

    level = lambda a, b, c: f"""
VAR LowCut = PERCENTILE.INC(Calendar[Day Rentals], 1 / 3)
VAR HighCut = PERCENTILE.INC(Calendar[Day Rentals], 2 / 3)
RETURN SWITCH(TRUE(), Calendar[Day Rentals] <= LowCut, {a}, Calendar[Day Rentals] <= HighCut, {b}, {c})"""
    hierarchy = "\n\thierarchy 'Calendar Hierarchy'\n" + "".join(f"\n\t\tlevel {x}\n\t\t\tcolumn: {x}\n" for x in ["Year", "Quarter", "Month"])
    # Dates in trips.csv are written day/month/year.
    calendar = csv_query("trips.csv", {"dteday": "type date", "yr": "Int64.Type", "mnth": "Int64.Type", "weekday": "Int64.Type", "season": "Int64.Type", "workingday": "Int64.Type", "holiday": "Int64.Type"},
                         {"dteday": "Date", "mnth": "Month No", "season": "Season No"}, f""",
    Unique = Table.Distinct(Renamed),
    Year = Table.AddColumn(Unique, "Year", each 2011 + [yr], Int64.Type),
    Quarter = Table.AddColumn(Year, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    Month = Table.AddColumn(Quarter, "Month", each Date.ToText([Date], "MMM", "en-US"), type text),
    WeekdayNo = Table.AddColumn(Month, "Weekday No", each if [weekday] = 0 then 7 else [weekday], Int64.Type),
    Weekday = Table.AddColumn(WeekdayNo, "Weekday", each {lookup(WEEKDAY, "weekday")}, type text),
    Season = Table.AddColumn(Weekday, "Season", each {lookup(SEASON, "Season No")}, type text),
    DayTypeNo = Table.AddColumn(Season, "Day Type No", each if [holiday] = 1 then 3 else if [workingday] = 1 then 1 else 2, Int64.Type),
    DayType = Table.AddColumn(DayTypeNo, "Day Type", each if [holiday] = 1 then "Holiday" else if [workingday] = 1 then "Working" else "Weekend", type text),
    Schedule = Table.AddColumn(DayType, "Schedule", each if [workingday] = 1 then "Working day" else "Non-working day", type text),
    Final = Table.RemoveColumns(Schedule, {{"yr", "weekday", "workingday", "holiday"}})""", "Final")
    write("tables/Calendar.tmdl", table("Calendar", [
        column("Date", "dateTime", "dd mmm yyyy", key=True), column("Year", "int64", "0"), column("Quarter", "string"),
        column("Month No", "int64", "0", hidden=True), column("Month", "string", sort="Month No"),
        column("Weekday No", "int64", "0", hidden=True), column("Weekday", "string", sort="Weekday No"),
        column("Season No", "int64", "0", hidden=True), column("Season", "string", sort="Season No"),
        column("Day Type No", "int64", "0", hidden=True), column("Day Type", "string", sort="Day Type No"),
        column("Schedule", "string"),
        column("Day Rentals", "int64", "#,0", hidden=True, dax="COUNTROWS(RELATEDTABLE(Trips))"),
        column("Day Temperature", "double", "0.0", dax="AVERAGEX(RELATEDTABLE(Trips), Trips[Temperature C])", desc="Mean temperature of the day's rentals, in Celsius."),
        column("Day Weather No", "int64", "0", hidden=True, dax="""
VAR DayTrips = RELATEDTABLE(Trips)
VAR Counts = ADDCOLUMNS({1, 2, 3, 4}, "@n", COUNTROWS(FILTER(DayTrips, Trips[Weather Code] = [Value])))
RETURN MINX(TOPN(1, Counts, [@n], DESC, [Value], ASC), [Value])"""),
        column("Day Weather", "string", sort="Day Weather No", dax="SWITCH(Calendar[Day Weather No], " + ", ".join(f'{k}, "{v}"' for k, v in WEATHER.items()) + ")",
               desc="The weather with the most rentals that day."),
        column("Demand Level No", "int64", "0", hidden=True, dax=level(1, 2, 3)),
        column("Demand Level", "string", sort="Demand Level No", dax=level('"Low"', '"Medium"', '"High"'), desc="Days split into three equal groups by rentals. A descriptive rule, not a prediction."),
    ], calendar, hierarchy, "One row per date with rentals, taken from the trips file.", "\tdataCategory: Time\n"))

    write("tables/Stations.tmdl", table("Stations", [
        column("Station ID", "string", key=True), column("Station", "string"), column("Zone", "string"), column("Area Type", "string"),
        column("Dock Capacity", "int64", "0"), column("Station Latitude", "double", "0.0000"), column("Station Longitude", "double", "0.0000"),
    ], csv_query("stations.csv",
                 {"station_id": "type text", "station_name": "type text", "zone": "type text", "dock_capacity": "Int64.Type", "latitude": "type number", "longitude": "type number", "is_tourist_area": "Int64.Type"},
                 {"station_id": "Station ID", "station_name": "Station", "zone": "Zone", "dock_capacity": "Dock Capacity", "latitude": "Station Latitude", "longitude": "Station Longitude"}, """,
    AreaType = Table.AddColumn(Renamed, "Area Type", each if [is_tourist_area] = 1 then "Tourist area" else "Other area", type text),
    Final = Table.RemoveColumns(AreaType, {"is_tourist_area"})""", "Final"),
        desc="One row per station. Filters trips by start station; arrivals use the inactive end-station link."))

    per_row = "COUNTROWS(RELATEDTABLE(Trips)) + 0"
    write("tables/Renters.tmdl", table("Renters", [
        column("Renter ID", "string", key=True), column("Renter Type", "string"), column("Home Zone", "string"), column("Signup Year", "string"),
        column("Rentals Made", "int64", "0", dax=per_row, desc="Rentals per renter over both years. Does not follow the filters."),
        column("Rental Band No", "int64", "0", hidden=True, dax="MIN('Renters'[Rentals Made], 12)"),
        column("Rental Band", "string", sort="Rental Band No", dax="IF('Renters'[Rentals Made] >= 12, \"12+\", FORMAT('Renters'[Rentals Made], \"0\"))"),
    ], csv_query("renters.csv", {"renter_id": "type text", "member_type": "type text", "home_zone": "type text", "signup_year": "type number"},
                 {"renter_id": "Renter ID", "home_zone": "Home Zone"}, """,
    RenterType = Table.AddColumn(Renamed, "Renter Type", each Text.Proper([member_type]), type text),
    Signup = Table.AddColumn(RenterType, "Signup Year", each if [signup_year] = null then "None (casual)" else Text.From(Number.Round([signup_year])), type text),
    Final = Table.RemoveColumns(Signup, {"member_type", "signup_year"})""", "Final"), desc="One row per renter."))

    write("tables/Bikes.tmdl", table("Bikes", [
        column("Bike ID", "string", key=True),
        column("Rentals Made", "int64", "0", dax=per_row, desc="Rentals per bike over both years. Does not follow the filters."),
        column("Use Band No", "int64", "0", hidden=True, dax="FLOOR(Bikes[Rentals Made], 5)"),
        column("Use Band", "string", sort="Use Band No", dax="FORMAT(FLOOR(Bikes[Rentals Made], 5), \"0\") & \"–\" & FORMAT(FLOOR(Bikes[Rentals Made], 5) + 4, \"0\")"),
    ], csv_query("trips.csv", {"bike_id": "type text"}, {"bike_id": "Bike ID"}, """,
    Unique = Table.Distinct(Renamed)""", "Unique"), desc="One row per bike, taken from the trips file."))

    bands = [("duration_min", 5, 60, "Duration Band", ""), ("temp_c", 5, 35, "Temperature Band", " °C"), ("atemp_c", 10, 40, "Feels-Like Band", " °C"),
             ("hum_pct", 10, 90, "Humidity Band", "%"), ("wind_raw", 5, 40, "Wind Band", "")]
    steps, prev = ",\n    // Same conversions as the Part B cleaning step. 0% humidity is not plausible, so it is treated as missing.", "Renamed"
    for i, (n, e) in enumerate([("temp_c", "[temp] * 47 - 8"), ("atemp_c", "[atemp] * 66 - 16"), ("hum_pct", "if [hum] = 0 then null else [hum] * 100"), ("wind_raw", "[windspeed] * 67")]):
        steps += f'\n    C{i} = Table.AddColumn({prev}, "{n}", each {e}, type number),'
        prev = f"C{i}"
    steps += (f'\n    TypeName = Table.AddColumn({prev}, "User Type", each Text.Proper([member_type]), type text),'
              f'\n    WeatherName = Table.AddColumn(TypeName, "Weather", each {lookup(WEATHER, "Weather Code")}, type text),'
              '\n    RoundTrip = Table.AddColumn(WeatherName, "Round Trip", each if [Start Station ID] = [End Station ID] then "Yes" else "No", type text),')
    prev = "RoundTrip"
    for i, (src, step, top, name, unit) in enumerate(bands):
        key, text = band(src, step, top, name, unit)
        text = text.replace(f"[{name} No]", f'[#"{name} No"]' if "-" in name else f"[{name} No]")
        steps += (f'\n    K{i} = Table.AddColumn({prev}, "{name} No", each if [{src}] = null then -999 else {key}, Int64.Type),'
                  f'\n    L{i} = Table.AddColumn(K{i}, "{name}", each if [{src}] = null then "Missing" else {text}, type text),')
        prev = f"L{i}"
    steps += f'\n    Removed = Table.RemoveColumns({prev}, {{"member_type", "temp", "atemp", "hum", "windspeed", "atemp_c", "hum_pct", "wind_raw"}}),\n    Final = Table.RenameColumns(Removed, {{{{"temp_c", "Temperature C"}}}})'
    steps = steps.replace("[duration_min]", "[Duration Min]")
    write("tables/Trips.tmdl", table("Trips", [
        column("Ride ID", "string", hidden=True), column("Date", "dateTime", "dd mmm yyyy", hidden=True), column("Hour", "int64", "0"),
        column("Weather Code", "int64", "0", hidden=True), column("Weather", "string", sort="Weather Code"),
        *[column(c, "string", hidden=True) for c in ("Renter ID", "Bike ID", "Start Station ID", "End Station ID")],
        column("End Zone", "string"), column("User Type", "string"), column("Round Trip", "string"), column("Duration Min", "double", "0.0"), column("Temperature C", "double", "0.0"),
        *[x for *_, n, _ in bands for x in (column(f"{n} No", "int64", "0", hidden=True), column(n, "string", sort=f"{n} No"))],
    ], csv_query("trips.csv",
                 {"ride_id": "type text", "renter_id": "type text", "bike_id": "type text", "member_type": "type text", "start_station_id": "type text", "end_station_id": "type text",
                  "end_zone": "type text", "dteday": "type date", "hr": "Int64.Type", "weathersit": "Int64.Type", "duration_min": "type number",
                  "temp": "type number", "atemp": "type number", "hum": "type number", "windspeed": "type number"},
                 {"ride_id": "Ride ID", "renter_id": "Renter ID", "bike_id": "Bike ID", "start_station_id": "Start Station ID", "end_station_id": "End Station ID", "end_zone": "End Zone",
                  "dteday": "Date", "hr": "Hour", "weathersit": "Weather Code", "duration_min": "Duration Min"}, steps, "Final"),
        desc="One row per rental. Simulated from the UCI hourly file; see the Definitions page."))

    out = f"/// All report measures.\ntable '{MT}'\n\n"
    for name, dax, fmt, meaning in MEASURES + HELPERS:
        body = f" =\n{block(dax, 3)}" if "\n" in dax else f" = {dax}"
        out += f"\t/// {meaning}\n\tmeasure '{name}'{body}\n" + (f"\t\tformatString: {fmt}\n" if fmt else "") + "\n"
    for name, dax in TEXT_MEASURES:
        out += f"\tmeasure '{name}' = {dax}\n\t\tisHidden\n\n"
    out += "\tcolumn Placeholder\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Placeholder\n"
    out += f"\n\tpartition '{MT}' = m\n\t\tmode: import\n\t\tsource = #table(type table [Placeholder = text], {{}})\n"
    write(f"tables/{MT}.tmdl", out)
    write("tables/Metric Notes.tmdl", notes_table("Metric Notes", MEASURES, "Metric definitions shown on the definitions page."))
    write("tables/Lever Names.tmdl", table("Lever Names", [column("Order", "int64", "0", hidden=True), column("Lever", "string", sort="Order")], """
let
    Source = #table(type table [Order = Int64.Type, Lever = text], {{1, "Commuter peak"}, {2, "Midday"}, {3, "Weekend casual"}})
in
    Source""", desc="Lever names for the planner chart."))
    for t, c in LEVERS:
        write(f"tables/{t}.tmdl", table(t, [column(c, "int64", '0"%"')],
                                        f'let\n    Source = #table(type table [#"{c}" = Int64.Type], {{{{0}}, {{5}}, {{10}}, {{15}}, {{20}}}})\nin\n    Source',
                                        desc="Growth rates for the what-if planner. Not linked to other tables."))


# ---------- report ----------
def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def lit(v):
    if isinstance(v, bool):
        s = str(v).lower()
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(h):
    return {"solid": {"color": lit(h)}}


def props(selector=None, **kw):
    out = {"properties": {k: (color(v) if isinstance(v, str) and v.startswith("#") else v if isinstance(v, dict) else lit(v)) for k, v in kw.items()}}
    if selector:
        out["selector"] = selector
    return out


def col(t, c):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}


def mea(m, label=None):
    p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": MT}}, "Property": m}}, "queryRef": f"{MT}.{m}", "nativeQueryRef": label or m}
    return p | ({"displayName": label} if label else {})


def level(name):
    h = {"Hierarchy": {"Expression": {"SourceRef": {"Entity": "Calendar"}}, "Hierarchy": "Calendar Hierarchy"}}
    return {"field": {"HierarchyLevel": {"Expression": h, "Level": name}}, "queryRef": f"Calendar.Calendar Hierarchy.{name}", "nativeQueryRef": name}


def by_value(t, c, value):
    literal = f"{value}L" if isinstance(value, int) else f"'{value}'"
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col(t, c)["field"], "Right": {"Literal": {"Value": literal}}}}}]}


def by_measure(m):
    return {"metadata": f"{MT}.{m}"}


def visual(kind, box, roles=None, title=None, objects=None, alt=None, sort=None, container=None, extra=None):
    x, y, w, h = box
    v = {"visualType": kind}
    if roles:
        state = {}
        for role, items in roles.items():
            state[role] = {"projections": [dict(i) for i in items]}
            if role in ("Category", "Rows", "Columns") or kind == "slicer":
                state[role]["projections"][0]["active"] = True
        v["query"] = {"queryState": state}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort["field"], "direction": "Ascending"}], "isDefaultSort": False}
    if objects:
        v["objects"] = objects
    c = dict(container or {})
    c["title"] = c.pop("_title", None) or ([props(show=True, text=title)] if title else [props(show=False)])
    if alt:
        c["general"] = [props(altText=alt)]
    v["visualContainerObjects"] = c
    v["drillFilterOtherVisuals"] = True
    v.update(extra or {})
    return {"position": {"x": x, "y": y, "z": 0, "width": w, "height": h}, "visual": v}


def textbox(box, paragraphs, bg=None, pad=(8, 14)):
    paras = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": "Segoe UI", "fontSize": f"{s}pt", "color": c} | ({"fontWeight": "bold"} if b else {})}
                           for t, s, c, b in p]} for p in paragraphs]
    cont = {
        "background": [props(show=bool(bg), **({"color": bg, "transparency": 45 if bg == RAIL else CARD_CLEAR} if bg else {}))],
        "border": [props(show=True, color=LINE, radius=10) if bg == CARD else props(show=False)],
        "padding": [props(top=pad[0], bottom=pad[0], left=pad[1], right=pad[1])],
    }
    return visual("textbox", box, objects={"general": [{"properties": {"paragraphs": paras}}]}, container=cont)


def bar(box, fill):
    """Plain coloured strip used as an accent."""
    return visual("shape", box, objects={"shape": [props(tileShape="rectangle")], "fill": [props(show=True), props({"id": "default"}, fillColor=fill, transparency=0)],
                                         "outline": [props(show=False)]},
                  container={"background": [props(show=False)], "border": [props(show=False)], "padding": [props(top=0, bottom=0, left=0, right=0)]})


def axes(x_title=None, y_title=None, **cat):
    x = props(showAxisTitle=bool(x_title), **({"titleText": x_title} if x_title else {}), **cat)
    y = props(showAxisTitle=bool(y_title), **({"titleText": y_title} if y_title else {}))
    return {"categoryAxis": [x], "valueAxis": [y]}


LABELS = {"labels": [props(show=True, labelDisplayUnits=1, fontSize=9, color=INK)]}
NO_LEGEND = {"legend": [props(show=False)]}
LEGEND = {"legend": [props(show=True, position="Top", showTitle=False)]}
RAIL, RAIL_LIGHT, SOFT, HOT, MENU_ON = "#07141F", "#17394A", "#4F7183", "#35C2C1", "#17808A"
X0, WIDTH = 216, 1048  # content area to the right of the navigation rail


def measure_text(name):
    return {"expr": mea(name)["field"]}


def state(name, **kw):
    return props({"id": name}, **kw)


def draw_gradient(path: Path) -> None:
    """Diagonal three-colour page background, lightly dithered so it shows no bands."""
    w, h = 1920, 1080
    t = (np.linspace(0, 1, w)[None, :] * 0.6 + np.linspace(0, 1, h)[:, None] * 0.4)
    stops = [s for s, _ in GRADIENT]
    rgb = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for _, c in GRADIENT])
    pixels = np.stack([np.interp(t, stops, rgb[:, k]) for k in range(3)], axis=-1)
    pixels += np.random.default_rng(1).uniform(-0.5, 0.5, (h, w, 1))
    Image.fromarray(np.clip(pixels.round(), 0, 255).astype("uint8")).save(path, optimize=True)


def button(box, label, target, selected, size=9.5, align="left"):
    """Menu button that opens another page."""
    fill = [props(show=True), state("default", fillColor=MENU_ON if selected else RAIL_LIGHT if align == "center" else RAIL, transparency=0 if selected or align == "center" else 100),
            state("hover", fillColor=MENU_ON if selected else LINE, transparency=0)]
    text = [props(show=True)] + [state(s, text=label, fontColor="#FFFFFF" if selected or s == "hover" else "#D5E2E8", fontSize=size, fontFamily="Segoe UI", bold=selected, horizontalAlignment=align, leftMargin=8 if align == "left" else 0)
                                 for s in ("default", "hover")]
    return visual("actionButton", box, objects={"icon": [props(show=False)], "outline": [props(show=False)], "fill": fill, "text": text,
                                                "shape": [state("default", tileShape="rectangleRounded", rectangleRoundedCurve=8)]}, alt=f"Open {label}",
                  container={"background": [props(show=False)], "border": [props(show=False)], "padding": [props(top=0, bottom=0, left=0, right=0)],
                             "visualLink": [props(show=True, type="PageNavigation", navigationSection=target)]})


def rail(page, slicers=SLICERS, note=None):
    """Dark side panel: report name, page menu and the synced slicers."""
    items = {
        "rail": textbox((0, 0, 200, 720), [[("", 8, "#FFFFFF", False)]], RAIL),
        "brand": textbox((8, 8, 188, 34), [[("Bike Rental System", 13, "#FFFFFF", True)]], None, (3, 10)),
    }
    for i, (key, label) in enumerate(MENU):
        items[f"menu_{i + 1}"] = button((12, 48 + i * 25, 176, 23), label, key, key == page)
    if note:
        items["rail_note"] = textbox((8, 436, 184, 276), note, None, (6, 10))
        return items
    if slicers:
        items["filter_label"] = textbox((8, 428, 184, 24), [[("FILTERS", 9, "#A9C3CE", True)]], None, (3, 10))
    for i, (label, t, c) in enumerate(slicers):
        items[f"slicer_{c.lower().replace(' ', '_')}"] = visual(
            "slicer", (12, 452 + i * 65, 176, 61), {"Values": [col(t, c)]}, None,
            {"data": [props(mode="Dropdown")], "header": [props(show=False)], "items": [props(fontColor="#FFFFFF", background=RAIL_LIGHT, textSize=10)]},
            f"{label} filter, applied to every page that shows it",
            container={"background": [props(show=True, color=RAIL_LIGHT, transparency=0)], "border": [props(show=False)], "visualHeader": [props(show=False)], "padding": [props(top=3, bottom=1, left=10, right=10)],
                       "_title": [props(show=True, text=label, fontColor="#D5E2E8", fontSize=9.5)]},
            extra={"syncGroup": {"groupName": label, "fieldChanges": True, "filterChanges": True}})
    return items


def headline(text, sub):
    return {"headline": textbox((X0, 10, WIDTH, 70), [[(text, 19, TITLE, True)], [(sub, 10.5, MUTED, False)]], None, (3, 2))}


def strip(finding, second, label="What to do"):
    """Two-line note under the charts."""
    return {"so_what": textbox((X0, 650, WIDTH, 60), [[("What it shows  ", 11, HOT, True), (finding, 10.5, INK, False)], [(label + "  ", 11, CASUAL, True), (second, 10.5, INK, False)]], CARD, (6, 14))}


def kpi(items, i, box, label, measure, note, accent, size=21):
    x, y, w, h = box
    items[f"card_{i}"] = visual("card", box, {"Values": [mea(measure)]}, label,
                                {"labels": [props(fontSize=size, labelDisplayUnits=1, color=TITLE)], "categoryLabels": [props(show=False)]}, label,
                                container={"subTitle": [props(show=True, text=measure_text(note) if note in dict(TEXT_MEASURES) else note, fontColor=MUTED, fontSize=9)],
                                           "padding": [props(left=14, top=7, bottom=4, right=6)]})
    items[f"accent_{i}"] = bar((x, y + 12, 5, h - 24), accent)


def highlight(t, c, value, hot=HOT, rest=SOFT):
    return {"dataPoint": [props(defaultColor=rest), props(by_value(t, c, value), fill=hot)]}


def heat(rows, columns, measure, title, box, width, alt, padding=3, size=9):
    """Matrix with a one-colour gradient: brighter means more."""
    fill = {"solid": {"color": {"expr": {"FillRule": {"Input": mea(measure)["field"], "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": "'#102C3C'"}}}, "max": {"color": {"Literal": {"Value": "'#178088'"}}},
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}
    return visual("pivotTable", box, {"Rows": [rows], "Columns": [columns], "Values": [mea(measure)]}, title,
                  {"values": [props(fontSize=size), props({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"{MT}.{measure}"}, backColor=fill)],
                   "subTotals": [props(rowSubtotals=False, columnSubtotals=False)], "columnHeaders": [props(fontSize=size, alignment="Right", autoSizeColumnWidth=False)],
                   "rowHeaders": [props(fontSize=size)], "grid": [props(rowPadding=padding)], "columnWidth": [props(by_measure(measure), value=width)]}, alt)


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """The three enhanced files plus one row per day, built the same way as the Calendar table."""
    trips, stations, renters = (pd.read_csv(ROOT / f"data/enhanced/{x}.csv") for x in ("trips", "stations", "renters"))
    trips["date"] = pd.to_datetime(trips.dteday, format="%d/%m/%Y")
    trips["temp_c"], trips["year"] = trips.temp * 47 - 8, trips.yr + 2011
    g = trips.groupby("date")
    day = g.agg(cnt=("hr", "size"), temp_c=("temp_c", "mean"), year=("year", "first"), mnth=("mnth", "first"), season=("season", "first"), weekday=("weekday", "first"),
                workingday=("workingday", "first"), holiday=("holiday", "first"))
    day["weather"] = trips.groupby(["date", "weathersit"]).size().unstack(fill_value=0).idxmax(axis=1)  # ties go to the lower code
    day["season"], day["weekday"] = day.season.map(SEASON), day.weekday.map(WEEKDAY)
    day["day_type"] = np.where(day.holiday == 1, "Holiday", np.where(day.workingday == 1, "Working", "Weekend"))
    day["level"] = pd.cut(day.cnt, [0, *day.cnt.quantile([1 / 3, 2 / 3]), day.cnt.max()], labels=["Low", "Medium", "High"])
    trips["day_type"] = trips.date.map(day.day_type)
    return trips, stations, renters, day


def build_pages() -> dict:
    trips, stations, renters, day = load()
    zone, hour, month, season = col("Stations", "Zone"), col("Trips", "Hour"), col("Calendar", "Month"), col("Calendar", "Season")
    user, station, year = col("Trips", "User Type"), col("Stations", "Station"), col("Calendar", "Year")
    two = lambda t, c, x, y: {"dataPoint": [props(by_value(t, c, x), fill=REGISTERED), props(by_value(t, c, y), fill=CASUAL)]}
    users = two("Trips", "User Type", "Registered", "Casual")
    years = {"dataPoint": [props(by_value("Calendar", "Year", 2011), fill=GREY), props(by_value("Calendar", "Year", 2012), fill=HOT)]}
    flow = {"dataPoint": [props(by_measure("Total Rentals"), fill=WORKING), props(by_measure("Arrivals"), fill=NON_WORKING)]}
    one = {"dataPoint": [props(defaultColor=HOT)]}
    hour_axis = dict(axisType="Scalar", start=0, end=23)
    thick = {"lineStyles": [props(strokeWidth=3)]}
    zero = {"categoryAxis": [props(showAxisTitle=False)], "valueAxis": [props(showAxisTitle=False, start=0)]}
    third, half = (WIDTH - 20) / 3, (WIDTH - 10) / 2
    s3 = lambda i, y, h: (X0 + i * (third + 10), y, third, h)
    s2 = lambda i, y, h: (X0 + i * (half + 10), y, half, h)
    rentals, avg = mea("Total Rentals", "Rentals"), mea("Average Rentals per Day")

    def ordered(v, field, direction="Ascending"):
        v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": field["field"], "direction": direction}], "isDefaultSort": False}
        return v

    def columns(box, category, measure, title, alt, x_title=None, extra=None):
        return visual("clusteredColumnChart", box, {"Category": [category], "Y": [mea(measure)]}, title, {**axes(x_title), **LABELS, **NO_LEGEND, **one, **(extra or {})}, alt, sort=category)

    def bars(box, category, measure, title, alt, margin=40, by_category=False, extra=None):
        v = visual("clusteredBarChart", box, {"Category": [category], "Y": [mea(measure)]}, title, {**axes(maxMarginFactor=margin), **LABELS, **NO_LEGEND, **one, **(extra or {})}, alt)
        v["visual"]["objects"]["valueAxis"] = [props(show=False, showAxisTitle=False)]
        return ordered(v, category) if by_category else ordered(v, mea(measure), "Descending")

    def station_map(box, size, title, alt):
        ax = axes("Longitude", "Latitude")
        ax["categoryAxis"][0]["properties"] |= {"start": lit(-77.08), "end": lit(-76.98)}
        ax["valueAxis"][0]["properties"] |= {"start": lit(38.86), "end": lit(38.96)}
        return visual("scatterChart", box, {"Category": [station], "Series": [col("Stations", "Area Type")], "X": [mea("Longitude")], "Y": [mea("Latitude")], "Size": [mea(size)], "Tooltips": [mea("Docks")]}, title,
                      {**ax, **LEGEND, "dataPoint": [props(by_value("Stations", "Area Type", "Tourist area"), fill=CASUAL), props(by_value("Stations", "Area Type", "Other area"), fill=HOT)],
                       "bubbles": [props(bubbleSize=-45)], "fillPoint": [props(show=True)]}, alt)

    def cards(p, items, y=86, h=96):
        kw = (WIDTH - 10 * (len(items) - 1)) / len(items)
        for i, (label, m, sub, accent) in enumerate(items):
            kpi(p, i + 1, (X0 + i * (kw + 10), y, kw, h), label, m, sub, accent)

    # Figures quoted in the text, all calculated from the enhanced files.
    total = day.groupby("year").cnt.sum()
    added = total[2012] - total[2011]
    by_user = trips.groupby(["member_type", "year"]).size().unstack()
    reg_added = (by_user.loc["registered", 2012] - by_user.loc["registered", 2011]) / added
    quarter = day.assign(q=(day.mnth - 1) // 3 + 1).pivot_table(index="q", columns="year", values="cnt", aggfunc="sum")
    q_growth = quarter[2012] / quarter[2011] - 1
    monthly = day.pivot_table(index="mnth", columns="year", values="cnt", aggfunc="sum")
    top_months = [pd.Timestamp(2012, m, 1).strftime("%b") for m in (monthly[2012] / monthly[2011]).nlargest(3).index]
    kind_year = day.pivot_table(index="day_type", columns="year", values="cnt", aggfunc="sum")
    work_share = (kind_year[2012] - kind_year[2011])["Working"] / added
    by_season, by_weekday, by_kind = (day.groupby(c).cnt.mean() for c in ("season", "weekday", "day_type"))
    best, worst = by_season.idxmax(), by_season.idxmin()
    season12 = day[day.year == 2012].groupby("season").cnt.mean()
    winter = day[day.season == "Winter"].groupby("year").cnt.sum()
    wet = (day.cnt / day.groupby(["year", "mnth"]).cnt.transform("mean"))[day.weather == 3].mean()
    warm, cold = day[day.temp_c.between(20, 30, inclusive="right")].cnt.mean(), day[day.temp_c <= 5].cnt.mean()
    high = (day.level == "High").groupby(day.season).mean()
    work, off = trips[trips.workingday == 1], trips[trips.workingday == 0]
    work_hours = work.hr.value_counts() / (day.workingday == 1).sum()  # mean rentals per working day in each hour
    peak_share = work.hr.isin([8, 17, 18]).mean()
    midday, peak17 = work_hours.sort_index().loc[10:15].mean(), work_hours[17]
    casual = trips.member_type == "casual"
    casual_off = (casual & (trips.workingday == 0)).sum() / casual.sum()
    casual_window = (casual & (trips.workingday == 0) & trips.hr.between(10, 18)).sum() / casual.sum()
    off_days = (day.workingday == 0).mean()
    zones = stations.set_index("station_id")
    n = lambda s: zones.station_name[s]
    starts, ends = trips.start_station_id.value_counts(), trips.end_station_id.value_counts()
    net = (starts - ends).sort_values()
    zstart = trips.start_zone.value_counts()
    casual_zone = casual.groupby(trips.start_zone).mean().sort_values()
    median = trips.groupby("member_type").duration_min.median()
    per, bikes = trips.renter_id.value_counts(), trips.bike_id.value_counts()
    per_type = trips.groupby("member_type").renter_id.agg(lambda s: len(s) / s.nunique())
    tourist = trips.start_station_id.map(zones.is_tourist_area).mean()
    dock = (starts / zones.dock_capacity).sort_values()
    pages = {}

    # ---------------------------------------------------------------- executive overview
    p = rail("executive_overview") | headline(f"Rentals grew {added / total[2011]:.0%} in a year, and registered riders drove {reg_added:.0%} of it",
                                              "Where are we now?  Headlines and advice use all 2011–2012 data; charts and cards follow the filters.")
    cards(p, [("Total rentals", "Total Rentals", "Days Note", TITLE), ("Registered", "Registered Rentals", "Registered Note", REGISTERED), ("Casual", "Casual Rentals", "Casual Note", CASUAL),
              ("Rentals per day", "Average Rentals per Day", "average", HOT), ("Growth", "Year-over-Year Change", "2012 against 2011", NON_WORKING), ("Peak hour", "Peak Hour", "Peak Note", WORKING)], h=104)
    p["daily_trend"] = visual("lineChart", (X0, 200, WIDTH, 212), {"Category": [col("Calendar", "Date")], "Y": [mea("Total Rentals", "Daily rentals"), mea("7-Day Average", "7-day average")]},
                              "Daily rentals and 7-day average",
                              {**axes(), **LEGEND, "dataPoint": [props(by_measure("Total Rentals"), fill="#5F8193"), props(by_measure("7-Day Average"), fill=HOT)],
                               "lineStyles": [props(by_measure("Total Rentals"), strokeWidth=1), props(by_measure("7-Day Average"), strokeWidth=3)]}, "Line chart of daily rentals with a seven-day average")
    p["growth_month"] = visual("clusteredColumnChart", s3(0, 422, 218), {"Category": [month], "Y": [mea("Year-over-Year Change", "Growth")]}, "Growth by month, 2012 against 2011",
                               {**axes(), **NO_LEGEND, "dataPoint": [props(defaultColor=SOFT)] + [props(by_value("Calendar", "Month", m), fill=HOT) for m in top_months]},
                               "Percentage growth in rentals for each month", sort=month)
    p["growth_source"] = visual("columnChart", s3(1, 422, 218), {"Category": [col("Calendar", "Day Type")], "Series": [user], "Y": [mea("Added Rentals")]}, "Where the added rentals came from",
                                {**axes(), **LEGEND, **users}, "Rentals added from 2011 to 2012 by day type and user type", sort=col("Calendar", "Day Type"))
    p["user_split"] = visual("columnChart", s3(2, 422, 218), {"Category": [level(x) for x in ("Year", "Quarter", "Month")], "Series": [user], "Y": [rentals]}, "Rentals by user type (drill down)",
                             {**axes(None, None, axisType="Categorical"), **LEGEND, **users}, "Registered and casual rentals by year, with drill-down to quarter and month")
    p |= strip(f"{work_share:.0%} of added rentals came on working days. Growth cooled from {q_growth[1]:.0%} in the first quarter to {q_growth[4]:.0%} in the last.",
               "Protect the commuter base first, then open new sources of growth. See Growth Decisions.")
    pages["executive_overview"] = ("Executive Demand Overview", p)

    # ---------------------------------------------------------------- calendar and weather
    p = rail("calendar_weather") | headline(f"Demand follows the weather: {best.lower()} days carry {by_season[best] / by_season[worst]:.1f} times the rentals of {worst.lower()} days", "What moves demand?  Average rentals per day.")
    p["month_year"] = visual("lineChart", (X0, 86, WIDTH, 272), {"Category": [month], "Series": [year], "Y": [avg]}, "Average daily rentals by month and year", {**zero, **LEGEND, **thick, **years},
                             "Average daily rentals by month, one line per year", sort=month)
    p["season"] = columns(s3(0, 368, 272), season, "Average Rentals per Day", "By season", "Average daily rentals by season", extra=highlight("Calendar", "Season", best))
    p["weather"] = bars(s3(1, 368, 272), col("Calendar", "Day Weather"), "Average Rentals per Day", "By weather of the day", "Average daily rentals by the day's main weather", 45, True, highlight("Calendar", "Day Weather", WEATHER[3], CASUAL))
    p["temperature"] = visual("scatterChart", s3(2, 368, 272), {"Category": [col("Calendar", "Date")], "X": [mea("Average Temperature", "Temperature (°C)")], "Y": [rentals]}, "Temperature and daily rentals",
                              {**axes("Temperature (°C)"), **NO_LEGEND, "dataPoint": [props(defaultColor=HOT)], "bubbles": [props(bubbleSize=-25)], "fillPoint": [props(show=True)]},
                              "Scatter plot of daily temperature against daily rentals")
    p |= strip(f"Days of 20–30 °C average {warm:,.0f} rentals; days at or below 5 °C average {cold:,.0f}. Wet days run {1 - wet:.0%} below their month's average.",
               "Set staffing from the weather forecast, and move maintenance into winter and wet days.")
    pages["calendar_weather"] = ("Calendar, Weather & Seasonal Patterns", p)

    # ---------------------------------------------------------------- weekdays and demand levels
    top_day, low_day = by_weekday.idxmax(), by_weekday.idxmin()
    p = rail("weekday_demand") | headline(f"{high[best]:.0%} of {best.lower()} days are high demand, against {high[worst]:.0%} of {worst.lower()} days", "Which days are busy?  Average rentals per day on the left, share of days on the right.")
    p["weekday"] = columns(s2(0, 86, 272), col("Calendar", "Weekday"), "Average Rentals per Day", "By weekday", "Average daily rentals by weekday", extra=highlight("Calendar", "Weekday", top_day))
    p["day_type"] = columns(s2(0, 368, 272), col("Calendar", "Day Type"), "Average Rentals per Day", "By day type", "Average daily rentals by day type", extra=highlight("Calendar", "Day Type", by_kind.idxmax()))
    p["demand_level"] = visual("hundredPercentStackedColumnChart", s2(1, 86, 554), {"Category": [season], "Series": [col("Calendar", "Demand Level")], "Y": [mea("Number of Days")]}, "Demand level mix by season (share of days)",
                               {**axes(), **LEGEND, "dataPoint": [props(by_value("Calendar", "Demand Level", k), fill=c) for k, c in [("Low", "#2A6473"), ("Medium", "#2F9AA6"), ("High", "#8FE3E0")]]},
                               "Share of low, medium and high demand days in each season", sort=season)
    p |= strip(f"Weekdays differ little: {by_weekday[top_day]:,.0f} rentals on {top_day} against {by_weekday[low_day]:,.0f} on {low_day}. Holidays average {by_kind['Holiday']:,.0f}.",
               "Plan capacity by season first, then adjust for holidays.")
    pages["weekday_demand"] = ("Weekdays and Demand Levels", p)

    # ---------------------------------------------------------------- hours and user types
    p = rail("hourly_users") | headline(f"Commuters set the rhythm: three hours carry {peak_share:.0%} of working-day rentals", "Who rides, and when?  Average rentals per day in each hour.")
    p["schedule_profile"] = visual("lineChart", s3(0, 86, 292), {"Category": [hour], "Series": [col("Calendar", "Schedule")], "Y": [avg]}, "Hourly profile by schedule",
                                   {**axes("Hour of day", None, **hour_axis), **LEGEND, **thick,
                                    "dataPoint": [props(by_value("Calendar", "Schedule", "Working day"), fill=WORKING), props(by_value("Calendar", "Schedule", "Non-working day"), fill=NON_WORKING)]},
                                   "Average rentals by hour for working and non-working days", sort=hour)
    p["user_profile"] = visual("lineChart", s3(1, 86, 292), {"Category": [hour], "Series": [user], "Y": [avg]}, "Hourly profile by user type", {**axes("Hour of day", None, **hour_axis), **LEGEND, **thick, **users},
                               "Average rentals by hour for registered and casual users", sort=hour)
    p["user_mix"] = visual("hundredPercentStackedColumnChart", s3(2, 86, 292), {"Category": [season], "Series": [user], "Y": [rentals]}, "User mix by season",
                           {**axes(), **LEGEND, "labels": [props(show=True, fontSize=9, color="#FFFFFF", labelPrecision=1)], **users}, "Registered and casual share of rentals by season", sort=season)
    p["heatmap"] = heat(col("Calendar", "Weekday"), hour, "Average Rentals per Day", "Average rentals by weekday and hour of day", (X0, 388, WIDTH, 252), 39, "Heatmap of average rentals by weekday and hour")
    p |= strip(f"Working-day midday runs at {midday / peak17:.0%} of the 17:00 peak. Weekends and holidays are {off_days:.0%} of days but {casual_off:.0%} of casual rentals.",
               "Stage bikes before 08:00 and 17:00, offer midday deals, and promote membership at weekends.")
    pages["hourly_users"] = ("Hourly and User-Type Analysis", p)

    # ---------------------------------------------------------------- stations
    p = rail("stations") | headline(f"{n(starts.index[0]).split(' / ')[0]} starts the most rentals; {n(net.index[0]).split(' / ')[0]} gains the most bikes", "Departures use the start station. Arrivals use the end station. Scroll each chart to see all 36 stations.")
    p["top_stations"] = ordered(visual("clusteredBarChart", s2(0, 86, 554), {"Category": [station], "Y": [mea("Total Rentals", "Departures"), mea("Arrivals")]}, "Departures and arrivals by station (scroll)",
                                       {**axes(maxMarginFactor=45, fontSize=10), **LEGEND, **flow}, "Departures and arrivals for each station"), mea("Total Rentals"), "Descending")
    p["net_station"] = bars(s2(1, 86, 554), station, "Net Outflow", "Net outflow by station (scroll)", "Departures minus arrivals by station", 45)
    p |= strip(f"{n(net.index[-1]).split(' / ')[0]} has the largest net outflow ({net.iloc[-1]:+,}). Departures vary far more than arrivals.",
               "Net outflow is a two-year sum, not a live bike count, so it does not show a shortage.", "Keep in mind")
    pages["stations"] = ("Stations", p)

    # ---------------------------------------------------------------- map and docks
    p = rail("map_docks") | headline(f"Tourist-area stations start {tourist:.0%} of rentals", "Maps place stations by longitude and latitude. Bubble size shows the number of rentals.")
    p["station_map"] = station_map(s2(0, 86, 264), "Total Rentals", "Station map: departures", "Stations plotted by longitude and latitude, sized by departures")
    p["arrival_map"] = station_map(s2(1, 86, 264), "Arrivals", "Station map: arrivals", "Stations plotted by position, sized by arrivals")
    p["capacity"] = visual("scatterChart", (X0, 360, 280, 280), {"Category": [station], "X": [mea("Docks")], "Y": [mea("Total Rentals", "Departures")]}, "Dock capacity and departures",
                           {**axes("Docks at station", "Departures"), **NO_LEGEND, **one, "bubbles": [props(bubbleSize=-10)], "fillPoint": [props(show=True)]}, "Dock capacity against departures by station")
    p["per_dock"] = bars((X0 + 290, 360, 430, 280), station, "Rentals per Dock", "Departures per dock by station (scroll)", "Departures per dock by station", 50)
    p["zone_dock"] = bars((X0 + 730, 360, 318, 280), zone, "Rentals per Dock", "Departures per dock by zone", "Departures per dock by zone")
    p |= strip(f"{n(dock.index[-1])} has the most departures per dock ({dock.iloc[-1]:,.0f}); {n(dock.index[0])} has the fewest ({dock.iloc[0]:,.0f}).",
               "Check the busiest docks first when planning where to add capacity.")
    pages["map_docks"] = ("Map and Docks", p)

    # ---------------------------------------------------------------- station hours
    p = rail("station_hours") | headline("When each station is busy", "Departures by station and start hour. Brighter means more rentals.")
    p["station_hour"] = heat(station, hour, "Total Rentals", "Departures by station and hour (scroll for all 36)", (X0, 86, WIDTH, 554), 33, "Heatmap of departures by station and hour", 4, 9)
    zone_peak = trips.groupby(["start_zone", "hr"]).size().unstack().idxmax(axis=1)
    morning = list(zone_peak[zone_peak == 8].index)
    p |= strip(f"{', '.join(morning[:-1])} and {morning[-1]} are busiest at 08:00 overall. The other zones, and tourist stations, are busiest at 17:00.",
               "Stage bikes in the morning zones before 08:00 and in the other zones before 17:00.")
    pages["station_hours"] = ("Station Hours", p)

    # ---------------------------------------------------------------- zones
    p = rail("zones") | headline(f"{zstart.index[0]} starts the most rentals, just ahead of {zstart.index[1]}", "Flows between the nine zones.")
    p["od_matrix"] = heat(zone, col("Trips", "End Zone"), "Total Rentals", "Rentals from start zone (rows) to end zone (columns)", (X0, 86, WIDTH, 284), 98, "Origin-destination matrix by zone", 1, 10)
    p["zone_flow"] = visual("clusteredColumnChart", s3(0, 380, 260), {"Category": [zone], "Y": [mea("Total Rentals", "Departures"), mea("Arrivals")]}, "Departures and arrivals by zone",
                            {**axes(), **LEGEND, **flow}, "Departures and arrivals by zone", sort=zone)
    p["zone_net"] = bars(s3(1, 380, 260), zone, "Net Outflow", "Net outflow by zone", "Departures minus arrivals by zone")
    p["zone_mix"] = visual("hundredPercentStackedColumnChart", s3(2, 380, 260), {"Category": [zone], "Series": [user], "Y": [rentals]}, "User mix by start zone", {**axes(), **LEGEND, **users},
                           "Registered and casual share by start zone", sort=zone)
    p |= strip(f"Casual riders start {casual_zone.iloc[-1]:.0%} of rentals in {casual_zone.index[-1]} but only {casual_zone.iloc[0]:.0%} in {casual_zone.index[0]}.",
               "Arrivals mostly reflect how many stations a zone has.", "Keep in mind")
    pages["zones"] = ("Zone Flows", p)

    # ---------------------------------------------------------------- ride length
    p = rail("ride_length") | headline(f"Casual rides last longer: a median of {median['casual']:.0f} minutes against {median['registered']:.0f} for registered riders", "Ride length in minutes.")
    cards(p, [("Median ride", "Median Ride Length", "minutes", HOT), ("Average ride", "Average Ride Length", "minutes", WORKING), ("Round trips", "Round Trip Share", "same start and end station", NON_WORKING)])
    p["histogram"] = visual("columnChart", (X0, 192, 2 * third + 10, 219), {"Category": [col("Trips", "Duration Band")], "Series": [user], "Y": [rentals]}, "Rentals by ride length (minutes)", {**axes(), **LEGEND, **users},
                            "Distribution of ride length by user type", sort=col("Trips", "Duration Band"))
    p["length_user"] = columns(s3(2, 192, 219), user, "Median Ride Length", "Median ride length by user type", "Median ride length by user type", extra=users)
    p["length_hour"] = visual("lineChart", (X0, 421, WIDTH, 219), {"Category": [hour], "Series": [user], "Y": [mea("Average Ride Length")]}, "Average ride length by start hour",
                              {"categoryAxis": [props(showAxisTitle=True, titleText="Hour of day", **hour_axis)], "valueAxis": [props(showAxisTitle=False, start=0)], **LEGEND, **thick, **users},
                              "Average ride length by hour and user type", sort=hour)
    p |= strip("Most rides are short, and the gap between user types holds at every hour.", "Expect a bike rented by a casual rider to be away for longer, and plan weekend supply with that in mind.")
    pages["ride_length"] = ("Ride Length", p)

    # ---------------------------------------------------------------- ride length by group
    p = rail("ride_length_groups") | headline("Ride length changes little by zone, season or weather", "Average ride length in minutes.")
    p["length_zone"] = bars(s2(0, 86, 554), zone, "Average Ride Length", "By start zone", "Average ride length by start zone")
    p["length_season"] = columns(s2(1, 86, 272), season, "Average Ride Length", "By season", "Average ride length by season")
    p["length_weather"] = bars(s2(1, 368, 272), col("Trips", "Weather"), "Average Ride Length", "By weather at the time", "Average ride length by weather", by_category=True)
    p |= strip("Small differences come from the share of casual riders in each group.", f"Heavy rain has only {(trips.weathersit == 4).sum()} rentals, too few to compare.", "Keep in mind")
    pages["ride_length_groups"] = ("Ride Length by Group", p)

    # ---------------------------------------------------------------- renters
    p = rail("renters") | headline(f"{(per > 1).mean():.0%} of active renters ride more than once", f"Registered renters average {per_type['registered']:.1f} rentals and casual renters {per_type['casual']:.1f}.")
    rtype, renter_type = two("Renters", "Renter Type", "Registered", "Casual"), col("Renters", "Renter Type")
    cards(p, [("Active renters", "Active Renters", "with at least one rental", REGISTERED), ("Repeat renters", "Repeat Renter Share", "with two or more rentals", HOT), ("Rentals per renter", "Rentals per Renter", "average", WORKING)])
    p["renter_dist"] = visual("columnChart", s2(0, 192, 200), {"Category": [col("Renters", "Rental Band")], "Series": [renter_type], "Y": [mea("Renters")]}, "Renters by number of rentals in two years",
                              {**axes(), **LEGEND, **rtype}, "Number of renters by rentals made", sort=col("Renters", "Rental Band"))
    p["active_month"] = visual("lineChart", s2(1, 192, 200), {"Category": [month], "Series": [year], "Y": [mea("Active Renters")]}, "Active renters by month and year", {**zero, **LEGEND, **thick, **years},
                               "Active renters by month", sort=month)
    p["home_zone"] = visual("columnChart", s2(0, 402, 238), {"Category": [col("Renters", "Home Zone")], "Series": [renter_type], "Y": [mea("Renters")]}, "Renters by home zone", {**axes(), **LEGEND, **rtype},
                            "Renters by home zone and type", sort=col("Renters", "Home Zone"))
    p["signup"] = columns(s2(1, 402, 238), col("Renters", "Signup Year"), "Renters", "Renters by signup year", "Renters by signup year")
    p |= strip(f"{len(renters) - len(per):,} of {len(renters):,} renters have no rental in the two years.", "Reach renters who have only one rental, and invite frequent casual riders to register.")
    pages["renters"] = ("Renters", p)

    # ---------------------------------------------------------------- bikes
    p = rail("bikes") | headline(f"Bikes are used evenly: {bikes.min()} to {bikes.max()} rentals each, {bikes.mean():.0f} on average", "The left chart covers both years and does not follow the filters. The cards and the right chart do.")
    cards(p, [("Bikes used", "Bikes Used", "different bikes", NON_WORKING), ("Rentals per bike", "Rentals per Bike", "average", HOT), ("Hours ridden", "Bike Hours", "all bikes together", WORKING)])
    p["bike_dist"] = columns(s2(0, 192, 448), col("Bikes", "Use Band"), "Bikes", "Number of bikes by rentals made", "Number of bikes by rentals made", x_title="Rentals made in two years")
    p["bike_top"] = bars(s2(1, 192, 448), col("Bikes", "Bike ID"), "Bike Hours", "Hours ridden by bike (scroll)", "Hours ridden per bike")
    p |= strip("No bike stands out as overused.", "Use hours ridden to decide which bikes to service first.")
    pages["bikes"] = ("Bikes", p)

    # ---------------------------------------------------------------- weather conditions
    p = rail("weather_conditions") | headline("Most rentals fall in mild, clear weather", "Number of rentals in each group. Some conditions occur more often than others, so these are not demand rates.")
    for i, (c, title, box) in enumerate([("Temperature Band", "By temperature", s3(0, 86, 292)), ("Feels-Like Band", "By feels-like temperature", s3(1, 86, 292)), ("Humidity Band", "By humidity", s3(2, 86, 292)),
                                         ("Wind Band", "By wind speed (dataset scale)", s2(0, 388, 252)), ("Weather", "By weather at the time", s2(1, 388, 252))]):
        p[f"weather_{i + 1}"] = bars(box, col("Trips", c), "Total Rentals", title, f"Rentals {title.lower()}", by_category=True)
    p |= strip(f"{(trips.weathersit == 1).mean():.0%} of rentals are in clear or partly cloudy weather.", "To compare demand between conditions, use the daily averages on Calendar and Weather.", "Keep in mind")
    pages["weather_conditions"] = ("Weather Conditions", p)

    # ---------------------------------------------------------------- decisions
    note = [[("HOW TO USE THIS PAGE", 9, "#A9C3CE", True)], [("", 5, "#FFFFFF", False)],
            [("Pick a growth rate for each lever on the right. The added rentals update at once.", 10, "#FFFFFF", False)], [("", 6, "#FFFFFF", False)],
            [("The planner is arithmetic on 2012 rentals, not a forecast. The levers do not overlap.", 10, "#D5E2E8", False)]]
    p = rail("growth_decisions", note=note) | headline("Four decisions that can keep demand growing", "What should we do next?  Each idea starts from a pattern in the data and should be tested on a small scale first.")
    decisions = [
        (REGISTERED, "1  Protect the commuter peaks", f"{peak_share:.0%}", "of working-day rentals", f"They fall at 08:00, 17:00 and 18:00, and registered riders brought {reg_added:.0%} of growth.",
         "Stage bikes and staff before each peak.", "Bikes available at peak times"),
        (CASUAL, "2  Turn casuals into members", f"{casual_window:.0%}", "of casual rentals", "They start between 10:00 and 18:59 on weekends and holidays.",
         "Test a membership offer in those hours, March to October.", "New sign-ups per 1,000 casual rentals"),
        (HOT, "3  Fill the midday gap", f"{midday / peak17:.0%}", "of the 17:00 peak", f"On working days, 10:00 to 15:59 averages {midday:.1f} rentals an hour against {peak17:.1f} at 17:00.",
         "Test off-peak prices or employer lunch-hour deals.", "Midday rentals per working day"),
        (WORKING, "4  Plan for winter and wet days", f"{1 - wet:.0%}", "fewer rentals on wet days", f"Winter 2012 averaged {season12['Winter']:,.0f} rentals a day against {season12['Summer']:,.0f} in summer, yet winter grew {winter[2012] / winter[2011] - 1:.0%}.",
         "Do maintenance then, and test a winter commuter offer.", "Winter rentals per day, bikes in repair"),
    ]
    for i, (c, title, stat, unit, why, do, track) in enumerate(decisions):
        x, y = X0 + (i % 2) * 312, 86 + (i // 2) * 282
        p[f"decision_{i + 1}"] = textbox((x, y, 302, 272), [[(title, 12.5, TITLE, True)], [(stat, 24, c, True), ("  " + unit, 10.5, MUTED, False)], [("", 4, INK, False)], [("Why  ", 10.5, c, True), (why, 10.5, INK, False)], [("", 5, INK, False)],
                                                             [("Do  ", 10.5, c, True), (do, 10.5, INK, False)], [("", 5, INK, False)], [("Track  ", 10.5, c, True), (track, 10.5, INK, False)]], CARD, (14, 16))
        p[f"decision_bar_{i + 1}"] = bar((x + 12, y, 278, 5), c)
    px, pw = X0 + 634, WIDTH - 634
    p["planner_title"] = textbox((px, 86, pw, 40), [[("What if?  ", 13, "#FFFFFF", True), ("Growth on 2012 rentals", 10.5, "#D5E2E8", False)]], RAIL, (7, 14))
    for i, (label, t, c) in enumerate([("Commuter peak rentals (08, 17, 18, working days)", "Peak Lever", "Peak Growth"), ("Midday rentals (10:00–15:59, working days)", "Midday Lever", "Midday Growth"),
                                       ("Casual rentals on weekends and holidays", "Weekend Lever", "Weekend Growth")]):
        start = {"filter": {"Version": 2, "From": [{"Name": "l", "Entity": t, "Type": 0}], "Where": [{"Condition": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "l"}}, "Property": c}}], "Values": [[{"Literal": {"Value": "10L"}}]]}}}]}}
        p[f"lever_{i + 1}"] = visual("slicer", (px, 132 + i * 76, pw, 70), {"Values": [col(t, c)]}, label,
                                     {"data": [props(mode="Basic")], "general": [{"properties": {"orientation": lit(1), "filter": start}}], "header": [props(show=False)],
                                      "selection": [props(singleSelect=True)], "items": [props(textSize=10, fontColor="#FFFFFF", background=RAIL_LIGHT, outlineColor=LINE)]}, f"Growth rate for: {label}")
    cw = (pw - 10) / 2
    kpi(p, 1, (px, 362, cw, 92), "Added rentals a year", "Scenario Added Rentals", "on top of 2012", HOT)
    kpi(p, 2, (px + cw + 10, 362, cw, 92), "Total growth", "Scenario Growth", "against 2012", NON_WORKING)
    p["scenario_levers"] = visual("clusteredBarChart", (px, 464, pw, 176), {"Category": [col("Lever Names", "Lever")], "Y": [mea("Scenario by Lever", "Added rentals")]},
                                  "Added rentals by lever", {**axes(maxMarginFactor=40), **LABELS, **NO_LEGEND,
                                                           "dataPoint": [props(by_value("Lever Names", "Lever", k), fill=c) for k, c in [("Commuter peak", REGISTERED), ("Midday", HOT), ("Weekend casual", CASUAL)]]},
                                  "Added rentals from each lever at the chosen growth rates", sort=col("Lever Names", "Lever"))
    p["so_what"] = textbox((X0, 650, WIDTH, 60), [[("Before investing  ", 11, CASUAL, True), ("The data shows when demand happens, not why, and it has no prices, costs, bike availability or station shortages. "
                                                    "Collect those first, run each idea as a small pilot, and compare it with a similar period without the offer.", 10.5, INK, False)]], CARD, (8, 14))
    pages["growth_decisions"] = ("Growth Decisions", p)

    # ---------------------------------------------------------------- definitions
    p = rail("definitions", ()) | headline("How to read the numbers", "Metric definitions, data source and limits.")
    p["metric_table"] = visual("tableEx", (X0, 86, 660, 624), {"Values": [col("Metric Notes", "Metric"), col("Metric Notes", "Definition")]}, "Metric definitions",
                               {"values": [props(fontSize=9, wordWrap=True)], "columnHeaders": [props(fontSize=9.5)], "total": [props(totals=False)], "grid": [props(rowPadding=2)],
                                "columnWidth": [props({"metadata": "Metric Notes.Metric"}, value=170), props({"metadata": "Metric Notes.Definition"}, value=455)]},
                               "Table of metric definitions", sort=col("Metric Notes", "Metric"))
    low, top = day.cnt.quantile([1 / 3, 2 / 3])
    notes = [
        ("Data. ", f"The enhanced bike sharing dataset: {len(trips):,} rentals, {len(stations)} stations, {len(renters):,} renters and {len(bikes):,} bikes in Washington, D.C., 2011–2012."),
        ("How it was made. ", "Our group simulated the rentals from the UCI hourly file (dataset 275), as our supervisor advised. It is a sample of about 3% of the real volume and keeps the real pattern by date, hour, user type and weather."),
        ("Simulated details. ", "Stations, ride length and renters are not real trip records. End stations, bikes, home zones and signup years were assigned at random."),
        ("Weather. ", "Daily charts use the day's most common weather. Other charts use the weather at the time of the rental."),
        ("Demand levels. ", f"Low is up to {low:,.0f} rentals a day, high is above {top:,.0f}: three equal groups of days, not a prediction."),
        ("Missing values. ", "29 October 2012 has no rentals. A 0% humidity reading is treated as missing."),
        ("Association only. ", "Patterns with weather do not prove causes, and one year of growth is not a trend."),
        ("Not in the data. ", "Prices, costs and live bike counts, so it cannot show a shortage."),
    ]
    p["limitations"] = textbox((X0 + 670, 86, WIDTH - 670, 624), [[("Data and limits", 13, TITLE, True)]] + [x for a, b in notes for x in ([[("", 5, INK, False)]] + [[(a, 10, TITLE, True), (b, 10, INK, False)]])], CARD, (12, 16))
    pages["definitions"] = ("Definitions and Limitations", p)
    assert list(pages) == [key for key, _ in MENU]
    return pages


def build_report(base: Path, pages: dict) -> None:
    d = base / "definition"
    dump(base / "definition.pbir", {"$schema": SCHEMA + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                                    "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    dump(d / "version.json", {"$schema": SCHEMA + "item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    versions = {"visual": "1.8.99", "report": "2.0.99", "page": "1.3.99"}
    dump(d / "report.json", {
        "$schema": SCHEMA + "item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": versions, "type": "SharedResources"},
                            "customTheme": {"name": "BikeTheme.json", "reportVersionAtImport": versions, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "BikeTheme.json", "path": "BikeTheme.json", "type": "CustomTheme"}, {"name": "gradient.png", "path": "gradient.png", "type": "Image"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    solid = lambda h: {"solid": {"color": h}}
    dump(base / "StaticResources/RegisteredResources/BikeTheme.json", {
        "name": "Bike Sharing", "dataColors": [REGISTERED, CASUAL, HOT, WORKING, NON_WORKING, TITLE, GREY, "#5E9FE3"],
        "background": CARD, "foreground": INK, "backgroundLight": RAIL_LIGHT, "backgroundNeutral": LINE, "foregroundNeutralSecondary": MUTED, "foregroundNeutralTertiary": MUTED, "tableAccent": HOT,
        "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 9, "color": MUTED}, "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": TITLE},
                        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 21, "color": TITLE}},
        "visualStyles": {"*": {"*": {
            "background": [{"show": True, "color": solid(CARD), "transparency": CARD_CLEAR}],
            "border": [{"show": True, "color": solid(LINE), "radius": 10}],
            "padding": [{"top": 8, "bottom": 6, "left": 10, "right": 10}],
            "categoryAxis": [{"gridlineShow": False}],
            "valueAxis": [{"gridlineShow": True, "gridlineColor": solid(GRID), "gridlineStyle": "solid"}],
            "legend": [{"labelColor": solid(INK)}],
        }}, **{t: {"*": {
            "values": [{"fontColorPrimary": solid(INK), "backColorPrimary": solid("#102C3C"), "fontColorSecondary": solid(INK), "backColorSecondary": solid("#15384A")}],
            "columnHeaders": [{"fontColor": solid("#FFFFFF"), "backColor": solid("#0C2433")}],
            "rowHeaders": [{"fontColor": solid("#FFFFFF"), "backColor": solid("#0C2433")}],
            "grid": [{"outlineColor": solid(HOT), "gridHorizontal": True, "gridHorizontalColor": solid(GRID), "gridVertical": False}],
        }} for t in ("tableEx", "pivotTable")}},
    })

    dump(d / "pages/pages.json", {"$schema": SCHEMA + "item/report/definition/pagesMetadata/1.1.0/schema.json", "pageOrder": list(pages), "activePageName": next(iter(pages))})
    draw_gradient(base / "StaticResources/RegisteredResources/gradient.png")
    image = {"image": {"name": lit("gradient.png"), "scaling": lit("Fill"),
                       "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "gradient.png"}}}}}
    page_look = {"background": [props(color=GRADIENT[1][1], image=image, transparency=0)], "outspace": [props(color="#0A1626", transparency=0)]}
    for key, (label, visuals) in pages.items():
        dump(d / f"pages/{key}/page.json", {"$schema": SCHEMA + "item/report/definition/page/2.1.0/schema.json", "name": key, "displayName": label, "displayOption": "FitToPage",
                                             "height": 720, "width": 1280, "objects": page_look})
        for i, (name, v) in enumerate(visuals.items()):
            v["position"] |= {"z": i * 1000, "tabOrder": i * 1000}
            dump(d / f"pages/{key}/visuals/{name}/visual.json", {"$schema": SCHEMA + "item/report/definition/visualContainer/2.13.0/schema.json", "name": name, **v})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace an existing generated project")
    force = parser.parse_args().force
    folders = [OUT / f"{NAME}.SemanticModel", OUT / f"{NAME}.Report"]
    if any(f.exists() for f in folders):
        if not force:
            raise SystemExit("The project already exists. Use --force to replace it (edits made in Power BI Desktop will be lost).")
        for f in folders:
            shutil.rmtree(f, ignore_errors=False) if f.exists() else None
    build_model(folders[0])
    build_report(folders[1], build_pages())
    dump(OUT / f"{NAME}.pbip", {"$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                                "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    print("Built", OUT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
