"""Build the Part D Power BI project (powerbi/Project_Dashboard.pbip).

Writes the semantic model (TMDL), the report pages (PBIR) and the theme. Insight
text is calculated from the Part B CSVs. Rebuilding replaces the generated
folders, including anything edited in Power BI Desktop, so it needs --force.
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
REGISTERED, CASUAL, TEAL, GREY = "#338CED", "#E76624", "#2A6F7F", "#8CA6B3"
WORKING, NON_WORKING = "#9887EF", "#00A888"

# name, DAX, format, meaning (used for model descriptions, the notes page and README)
MEASURES = [
    ("Total Rentals", "SUM(Daily[Rentals])", "#,0", "All rides, casual plus registered. Daily table only, so hourly rows are never double-counted."),
    ("Registered Rentals", "SUM(Daily[Registered])", "#,0", "Rides by registered users. Counts rides, not people."),
    ("Casual Rentals", "SUM(Daily[Casual])", "#,0", "Rides by casual users. Counts rides, not people."),
    ("Registered Share", "DIVIDE([Registered Rentals], [Total Rentals])", "0.0%", "Registered rides as a share of all rides."),
    ("Casual Share", "DIVIDE([Casual Rentals], [Total Rentals])", "0.0%", "Casual rides as a share of all rides."),
    ("Average Rentals per Day", "AVERAGE(Daily[Rentals])", "#,0", "Mean rides per day. Compares groups that contain different numbers of days."),
    ("Average Rentals per Hour", "AVERAGE(Hourly[Rentals])", "#,0", "Mean rides per recorded hour. The 165 missing hours are left out, not counted as zero."),
    ("Average Registered per Hour", "AVERAGE(Hourly[Registered])", "#,0", "Mean registered rides per recorded hour."),
    ("Average Casual per Hour", "AVERAGE(Hourly[Casual])", "#,0", "Mean casual rides per recorded hour."),
    ("Year-over-Year Change", """
VAR Rentals2011 = CALCULATE([Total Rentals], Calendar[Year] = 2011)
VAR Rentals2012 = CALCULATE([Total Rentals], Calendar[Year] = 2012)
RETURN DIVIDE(Rentals2012 - Rentals2011, Rentals2011)""", "+0.0%;-0.0%;0.0%", "Growth in total rides from 2011 to 2012. Ignores the Year slicer; follows the other slicers."),
    ("Peak Hour", """
VAR HourlyMeans = ADDCOLUMNS(VALUES(Hourly[Hour]), "@Mean", [Average Rentals per Hour])
VAR TopHour = MAXX(TOPN(1, HourlyMeans, [@Mean], DESC, Hourly[Hour], ASC), Hourly[Hour])
RETURN IF(NOT ISBLANK([Average Rentals per Hour]), FORMAT(TopHour, "00") & ":00")""", None, "Hour of day with the highest mean rides. Shows when to have most bikes and staff ready."),
    ("7-Day Average", """
IF(
    NOT ISBLANK([Total Rentals]),
    CALCULATE([Average Rentals per Day], DATESINPERIOD(Calendar[Date], MAX(Calendar[Date]), -7, DAY))
)""", "#,0", "Mean rides over the current day and the six before it. Smooths out weekday effects."),
    ("Average Temperature", "AVERAGE(Daily[Temperature C])", "0.0", "Mean daily temperature in Celsius, converted from the normalised source value."),
    ("Number of Days", "COUNTROWS(Daily)", "#,0", "Days included in the current selection."),
    ("High-Demand Days", """
VAR Threshold = CALCULATE(PERCENTILE.INC(Daily[Rentals], 0.9), REMOVEFILTERS(Daily))
RETURN COUNTROWS(FILTER(Daily, Daily[Rentals] >= Threshold)) + 0""", "#,0", "Days at or above the 90th percentile of all 731 days (7,290 rides)."),
    ("Added Registered Rentals", "CALCULATE([Registered Rentals], Calendar[Year] = 2012) - CALCULATE([Registered Rentals], Calendar[Year] = 2011)", "#,0", "Registered rides gained from 2011 to 2012. Ignores the Year filter."),
    ("Added Casual Rentals", "CALCULATE([Casual Rentals], Calendar[Year] = 2012) - CALCULATE([Casual Rentals], Calendar[Year] = 2011)", "#,0", "Casual rides gained from 2011 to 2012. Ignores the Year filter."),
    ("Scenario Peak Rides", """
CALCULATE(SUM(Hourly[Rentals]), Calendar[Year] = 2012, Calendar[Schedule] = "Working day", Hourly[Hour] IN {8, 17, 18})
    * SELECTEDVALUE('Peak Lever'[Peak Growth], 10) / 100""", "#,0", "2012 rides at 08:00, 17:00 and 18:00 on working days, times the chosen rate."),
    ("Scenario Midday Rides", """
CALCULATE(SUM(Hourly[Rentals]), Calendar[Year] = 2012, Calendar[Schedule] = "Working day", Hourly[Hour] >= 10 && Hourly[Hour] <= 15)
    * SELECTEDVALUE('Midday Lever'[Midday Growth], 10) / 100""", "#,0", "2012 rides from 10:00 to 15:59 on working days, times the chosen rate."),
    ("Scenario Weekend Rides", """
CALCULATE(SUM(Hourly[Casual]), Calendar[Year] = 2012, Calendar[Schedule] = "Non-working day")
    * SELECTEDVALUE('Weekend Lever'[Weekend Growth], 10) / 100""", "#,0", "2012 casual rides on weekends and holidays, times the chosen rate."),
    ("Scenario Added Rides", "[Scenario Peak Rides] + [Scenario Midday Rides] + [Scenario Weekend Rides]", "#,0", "Sum of the three levers. Arithmetic on 2012 rides, not a forecast."),
    ("Scenario Rides by Lever", """
SUMX(
    VALUES('Lever Names'[Lever]),
    SWITCH('Lever Names'[Lever], "Commuter peak", [Scenario Peak Rides], "Midday", [Scenario Midday Rides], "Weekend casual", [Scenario Weekend Rides])
)""", "#,0", "Added rides split by lever, for the planner chart."),
    ("Scenario Growth", "DIVIDE([Scenario Added Rides], CALCULATE([Total Rentals], Calendar[Year] = 2012))", "+0.0%;-0.0%;0.0%", "Added rides as a share of all 2012 rides."),
]
# Short captions under the KPI cards; they follow the filters.
TEXT_MEASURES = [
    ("Days Note", 'FORMAT([Number of Days], "#,0") & " days"'),
    ("Registered Note", 'FORMAT([Registered Share], "0.0%") & " of rides"'),
    ("Casual Note", 'FORMAT([Casual Share], "0.0%") & " of rides"'),
    ("Peak Note", 'FORMAT(MAXX(VALUES(Hourly[Hour]), [Average Rentals per Hour]), "#,0") & " rides an hour"'),
]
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
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\processed\\{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {{{keep}}}),
    Typed = Table.TransformColumnTypes(Selected, {{{typed}}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{{ren}}}){extra_steps}
in
    {last}"""


def m_text(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def build_model(base: Path) -> None:
    d = base / "definition"
    (d / "tables").mkdir(parents=True)
    write = lambda p, s: (d / p).write_text(s, encoding="utf-8", newline="\n")
    dump(base / "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    write("database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    names = ["Calendar", "Weather", "Daily", "Hourly", MT, "Metric Notes"] + [t for t, _ in LEVERS] + ["Lever Names"]
    refs = "\n".join("ref table " + (f"'{n}'" if " " in n else n) for n in names)
    write("model.tmdl", (
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\n"
        "\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = " + json.dumps(["ProjectFolder"] + names) + "\n\n" + refs + "\n"))
    write("expressions.tmdl", (
        "/// Folder that contains data, sql and powerbi. Change this on another computer.\n"
        f'expression ProjectFolder = "{ROOT}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'))
    rels = [("daily_calendar", "Daily.Date", "Calendar.Date"), ("hourly_calendar", "Hourly.Date", "Calendar.Date"),
            ("daily_weather", "Daily.'Weather Code'", "Weather.'Weather Code'"), ("hourly_weather", "Hourly.'Weather Code'", "Weather.'Weather Code'")]
    write("relationships.tmdl", "\n".join(f"relationship {n}\n\tfromColumn: {a}\n\ttoColumn: {b}\n" for n, a, b in rels))

    cal_types = {"dteday": "type date", "year": "Int64.Type", "mnth": "Int64.Type", "weekday": "Int64.Type", "weekday_label": "type text",
                 "season": "Int64.Type", "season_label": "type text", "day_type": "type text", "workingday": "Int64.Type"}
    cal_names = {"dteday": "Date", "year": "Year", "mnth": "Month No", "weekday": "Source Weekday", "weekday_label": "Weekday",
                 "season": "Season No", "season_label": "Season", "day_type": "Day Type", "workingday": "Working Day"}
    cal_steps = """,
    Month = Table.AddColumn(Renamed, "Month", each Date.ToText([Date], "MMM", "en-US"), type text),
    Quarter = Table.AddColumn(Month, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    WeekdayNo = Table.AddColumn(Quarter, "Weekday No", each if [Source Weekday] = 0 then 7 else [Source Weekday], Int64.Type),
    DayTypeNo = Table.AddColumn(WeekdayNo, "Day Type No", each if [Day Type] = "Working" then 1 else if [Day Type] = "Weekend" then 2 else 3, Int64.Type),
    Schedule = Table.AddColumn(DayTypeNo, "Schedule", each if [Working Day] = 1 then "Working day" else "Non-working day", type text),
    Final = Table.RemoveColumns(Schedule, {"Source Weekday", "Working Day"})"""
    hierarchy = "\n\thierarchy 'Calendar Hierarchy'\n" + "".join(f"\n\t\tlevel {x}\n\t\t\tcolumn: {x}\n" for x in ["Year", "Quarter", "Month"])
    write("tables/Calendar.tmdl", table("Calendar", [
        column("Date", "dateTime", "dd mmm yyyy", key=True), column("Year", "int64", "0"), column("Quarter", "string"),
        column("Month No", "int64", "0", hidden=True), column("Month", "string", sort="Month No"),
        column("Weekday No", "int64", "0", hidden=True), column("Weekday", "string", sort="Weekday No"),
        column("Season No", "int64", "0", hidden=True), column("Season", "string", sort="Season No"),
        column("Day Type No", "int64", "0", hidden=True), column("Day Type", "string", sort="Day Type No"),
        column("Schedule", "string"),
    ], csv_query("day_clean.csv", cal_types, cal_names, cal_steps, "Final"), hierarchy,
        "One row per date. Filters both the daily and the hourly table.", "\tdataCategory: Time\n"))

    write("tables/Weather.tmdl", table("Weather", [
        column("Weather Code", "int64", "0", hidden=True, key=True), column("Weather", "string", sort="Weather Code"),
    ], """
let
    Source = #table(type table [Weather Code = Int64.Type, Weather = text], {
        {1, "Clear / Partly cloudy"}, {2, "Mist / Cloudy"}, {3, "Light rain / snow"}, {4, "Heavy rain / snow / fog"}
    })
in
    Source""".replace("[Weather Code =", '[#"Weather Code" ='), desc="Weather categories. Code 4 occurs only in the hourly data."))

    measures_m = {"dteday": "type date", "weathersit": "Int64.Type", "casual": "Int64.Type", "registered": "Int64.Type", "cnt": "Int64.Type"}
    base_names = {"dteday": "Date", "weathersit": "Weather Code", "casual": "Casual", "registered": "Registered", "cnt": "Rentals"}
    level = lambda a, b, c: f"""
VAR LowCut = PERCENTILE.INC(Daily[Rentals], 1 / 3)
VAR HighCut = PERCENTILE.INC(Daily[Rentals], 2 / 3)
RETURN SWITCH(TRUE(), Daily[Rentals] <= LowCut, {a}, Daily[Rentals] <= HighCut, {b}, {c})"""
    write("tables/Daily.tmdl", table("Daily", [
        column("Date", "dateTime", "dd mmm yyyy", hidden=True), column("Weather Code", "int64", "0", hidden=True),
        *[column(c, "int64", "#,0", hidden=True, summarize="sum") for c in ["Casual", "Registered", "Rentals"]],
        column("Temperature C", "double", "0.0"), column("Feeling Temperature C", "double", "0.0"),
        column("Humidity Pct", "double", "0.0"), column("Wind Speed", "double", "0.0"),
        column("Demand Level No", "int64", "0", hidden=True, dax=level(1, 2, 3)),
        column("Demand Level", "string", sort="Demand Level No", dax=level('"Low"', '"Medium"', '"High"'),
               desc="Days split into three equal groups by rentals. A descriptive rule, not a prediction."),
    ], csv_query("day_clean.csv", measures_m | {"temp_c": "type number", "atemp_c": "type number", "hum_pct": "type number", "windspeed_raw": "type number"},
                 base_names | {"temp_c": "Temperature C", "atemp_c": "Feeling Temperature C", "hum_pct": "Humidity Pct", "windspeed_raw": "Wind Speed"},
                 """,
    // 0% humidity (10 Mar 2011) is not plausible, so it is treated as missing.
    Final = Table.ReplaceValue(Renamed, 0, null, Replacer.ReplaceValue, {"Humidity Pct"})""", "Final"),
        desc="One row per day. Source of all rental totals."))
    write("tables/Hourly.tmdl", table("Hourly", [
        column("Date", "dateTime", "dd mmm yyyy", hidden=True), column("Hour", "int64", "0"), column("Weather Code", "int64", "0", hidden=True),
        *[column(c, "int64", "#,0", hidden=True, summarize="sum") for c in ["Casual", "Registered", "Rentals"]],
    ], csv_query("hour_clean.csv", measures_m | {"hr": "Int64.Type"}, base_names | {"hr": "Hour"}),
        desc="One row per recorded hour. Same rides as Daily, so use it for averages by hour only."))

    out = f"/// All report measures.\ntable '{MT}'\n\n"
    for name, dax, fmt, meaning in MEASURES:
        body = f" =\n{block(dax, 3)}" if "\n" in dax else f" = {dax}"
        out += f"\t/// {meaning}\n\tmeasure '{name}'{body}\n" + (f"\t\tformatString: {fmt}\n" if fmt else "") + "\n"
    for name, dax in TEXT_MEASURES:
        out += f"\tmeasure '{name}' = {dax}\n\t\tisHidden\n\n"
    out += "\tcolumn Placeholder\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Placeholder\n"
    out += f"\n\tpartition '{MT}' = m\n\t\tmode: import\n\t\tsource = #table(type table [Placeholder = text], {{}})\n"
    write(f"tables/{MT}.tmdl", out)

    write("tables/Lever Names.tmdl", table("Lever Names", [column("Order", "int64", "0", hidden=True), column("Lever", "string", sort="Order")], """
let
    Source = #table(type table [Order = Int64.Type, Lever = text], {{1, "Commuter peak"}, {2, "Midday"}, {3, "Weekend casual"}})
in
    Source""", desc="Lever names for the planner chart."))
    for t, c in LEVERS:
        write(f"tables/{t}.tmdl", table(t, [column(c, "int64", '0"%"')],
                                        f'let\n    Source = #table(type table [#"{c}" = Int64.Type], {{{{0}}, {{5}}, {{10}}, {{15}}, {{20}}}})\nin\n    Source',
                                        desc="Growth rates for the what-if planner. Not linked to other tables."))

    rows = ",\n        ".join(f"{{{i}, {m_text(n)}, {m_text(t)}}}" for i, (n, _, _, t) in enumerate(MEASURES, 1))
    write("tables/Metric Notes.tmdl", table("Metric Notes", [
        column("Order", "int64", "0", hidden=True), column("Metric", "string", sort="Order"), column("Definition", "string"),
    ], f"let\n    Source = #table(type table [Order = Int64.Type, Metric = text, Definition = text], {{\n        {rows}\n    }})\nin\n    Source",
        desc="Metric definitions shown on the notes page."))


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
SLICERS = [("Year", "Calendar", "Year"), ("Season", "Calendar", "Season"), ("Day type", "Calendar", "Day Type"), ("Weather", "Weather", "Weather")]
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


def rail(with_slicers=True, note=None):
    """Dark side panel: report name, page menu and the synced slicers."""
    items = {
        "rail": textbox((0, 0, 200, 720), [[("", 8, "#FFFFFF", False)]], RAIL),
        "brand": textbox((8, 12, 188, 58), [[("Bike Sharing", 16, "#FFFFFF", True)], [("Demand & growth story", 9.5, "#A9C3CE", False)]], None, (2, 10)),
        "menu": visual("pageNavigator", (12, 76, 176, 232), objects={
            "layout": [props(orientation=1, cellPadding=4)],
            "shape": [state("default", tileShape="rectangleRounded", rectangleRoundedCurve=8)],
            "fill": [props(show=True), state("default", fillColor=RAIL, transparency=100), state("hover", fillColor=RAIL_LIGHT, transparency=0), state("selected", fillColor=MENU_ON, transparency=0)],
            "text": [state(s, show=True, fontColor=c, fontSize=9.5, fontFamily="Segoe UI", horizontalAlignment="left", leftMargin=8, bold=b)
                     for s, c, b in [("default", "#D5E2E8", False), ("hover", "#FFFFFF", False), ("selected", "#FFFFFF", True)]],
            "outline": [props(show=False)],
        }, alt="Page menu", container={"background": [props(show=False)], "border": [props(show=False)]}),
    }
    if with_slicers:
        items["filter_label"] = textbox((8, 318, 184, 28), [[("FILTERS", 9, "#A9C3CE", True)]], None, (3, 10))
        for i, (label, t, c) in enumerate(SLICERS):
            items[f"slicer_{c.lower().replace(' ', '_')}"] = visual(
                "slicer", (12, 346 + i * 80, 176, 74), {"Values": [col(t, c)]}, None,
                {"data": [props(mode="Dropdown")], "header": [props(show=False)], "items": [props(fontColor="#FFFFFF", background=RAIL_LIGHT, textSize=10)]},
                f"{label} filter, applied to the three analysis pages",
                container={"background": [props(show=True, color=RAIL_LIGHT, transparency=0)], "border": [props(show=False)], "visualHeader": [props(show=False)],
                           "_title": [props(show=True, text=label, fontColor="#D5E2E8", fontSize=9.5)]},
                extra={"syncGroup": {"groupName": label, "fieldChanges": True, "filterChanges": True}})
    if note:
        items["rail_note"] = textbox((8, 330, 184, 360), note, None, (6, 10))
    return items


def headline(text, sub):
    return {"headline": textbox((X0, 10, WIDTH, 70), [[(text, 19, TITLE, True)], [(sub, 10.5, MUTED, False)]], None, (3, 2))}


def so_what(finding, action, y=650):
    return {"so_what": textbox((X0, y, WIDTH, 60), [[("What it means  ", 11, HOT, True), (finding, 10.5, INK, False)], [("What to do  ", 11, CASUAL, True), (action, 10.5, INK, False)]], CARD, (6, 14))}


def kpi(items, i, box, label, measure, note, accent, size=21):
    x, y, w, h = box
    items[f"card_{i}"] = visual("card", box, {"Values": [mea(measure)]}, label,
                                {"labels": [props(fontSize=size, labelDisplayUnits=1, color=TITLE)], "categoryLabels": [props(show=False)]}, label,
                                container={"subTitle": [props(show=True, text=measure_text(note) if note in dict(TEXT_MEASURES) else note, fontColor=MUTED, fontSize=9)],
                                           "padding": [props(left=14, top=7, bottom=4, right=6)]})
    items[f"accent_{i}"] = bar((x, y + 12, 5, h - 24), accent)


def highlight(t, c, value, hot=HOT, rest=SOFT):
    return {"dataPoint": [props(defaultColor=rest), props(by_value(t, c, value), fill=hot)]}


def build_report(base: Path, day: pd.DataFrame, hour: pd.DataFrame) -> None:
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

    # Figures quoted in the text, all calculated from the cleaned files.
    yearly = day.groupby("year")[["casual", "registered", "cnt"]].sum()
    added = yearly.loc[2012] - yearly.loc[2011]
    quarter = day.assign(q=(day.mnth - 1) // 3 + 1).pivot_table(index="q", columns="year", values="cnt", aggfunc="sum")
    q_growth = quarter[2012] / quarter[2011] - 1
    by_type = day.pivot_table(index="day_type", columns="year", values="cnt", aggfunc="sum")
    work_share = (by_type[2012] - by_type[2011])["Working"] / added.cnt
    season = day.groupby("season_label").cnt.mean()
    season12 = day[day.year == 2012].groupby("season_label").cnt.mean()
    winter = day[day.season_label == "Winter"].groupby("year").cnt.sum()
    wet = (day.cnt / day.groupby(["year", "mnth"]).cnt.transform("mean"))[day.weathersit == 3].mean()
    warm = day[day.temp_c.between(20, 30, inclusive="right")].cnt.mean()
    cold = day[day.temp_c <= 5].cnt.mean()
    work, off = hour[hour.workingday == 1], hour[hour.workingday == 0]
    peak_share = work[work.hr.isin([8, 17, 18])].cnt.sum() / work.cnt.sum()
    midday = work[work.hr.between(10, 15)].cnt.mean()
    peak17 = work[work.hr == 17].cnt.mean()
    casual_window = off[off.hr.between(10, 18)].casual.sum() / hour.casual.sum()
    off_days = off.dteday.nunique() / day.dteday.nunique()
    casual_off = off.casual.sum() / hour.casual.sum()

    pages = {}
    # 1 ---------------------------------------------------------------- growth
    p = rail() | headline(f"Rides grew {added.cnt / yearly.cnt[2011]:.0%} in a year, and registered riders drove {added.registered / added.cnt:.0%} of it",
                          "Chapter 1: Where are we now?  Headlines and advice use all 2011–2012 data; charts follow the filters.")
    kw = (WIDTH - 5 * 10) / 6
    for i, (label, m, note, accent) in enumerate([
        ("Total rentals", "Total Rentals", "Days Note", TITLE), ("Registered", "Registered Rentals", "Registered Note", REGISTERED), ("Casual", "Casual Rentals", "Casual Note", CASUAL),
        ("Rentals per day", "Average Rentals per Day", "average", HOT), ("Growth", "Year-over-Year Change", "2012 against 2011", NON_WORKING), ("Peak hour", "Peak Hour", "Peak Note", WORKING)]):
        kpi(p, i + 1, (X0 + i * (kw + 10), 86, kw, 104), label, m, note, accent)
    p["daily_trend"] = visual("lineChart", (X0, 200, WIDTH, 212), {"Category": [col("Calendar", "Date")], "Y": [mea("Total Rentals", "Daily rentals"), mea("7-Day Average", "7-day average")]},
                              "Daily rentals and 7-day average",
                              {**axes(), **LEGEND,
                               "dataPoint": [props(by_measure("Total Rentals"), fill="#5F8193"), props(by_measure("7-Day Average"), fill=HOT)],
                               "lineStyles": [props(by_measure("Total Rentals"), strokeWidth=1), props(by_measure("7-Day Average"), strokeWidth=3)]},
                              "Line chart of daily rentals with a seven-day average")
    third = (WIDTH - 20) / 3
    slot = lambda i, y, h: (X0 + i * (third + 10), y, third, h)
    users = lambda a, b: {"dataPoint": [props(by_measure(a), fill=REGISTERED), props(by_measure(b), fill=CASUAL)]}
    p["growth_month"] = visual("clusteredColumnChart", slot(0, 422, 218), {"Category": [col("Calendar", "Month")], "Y": [mea("Year-over-Year Change", "Growth")]}, "Growth by month, 2012 against 2011",
                               {**axes(), **NO_LEGEND, "dataPoint": [props(defaultColor=SOFT)] + [props(by_value("Calendar", "Month", m), fill=HOT) for m in ("Jan", "Feb", "Mar")]},
                               "Percentage growth in rentals for each month", sort=col("Calendar", "Month"))
    p["growth_source"] = visual("columnChart", slot(1, 422, 218), {"Category": [col("Calendar", "Day Type")], "Y": [mea("Added Registered Rentals", "Registered"), mea("Added Casual Rentals", "Casual")]},
                                "Where the added rides came from", {**axes(), **LEGEND, **users("Added Registered Rentals", "Added Casual Rentals")},
                                "Rides added from 2011 to 2012 by day type and user type", sort=col("Calendar", "Day Type"))
    p["user_split"] = visual("columnChart", slot(2, 422, 218), {"Category": [level(x) for x in ("Year", "Quarter", "Month")], "Y": [mea("Registered Rentals", "Registered"), mea("Casual Rentals", "Casual")]},
                             "Rentals by user type (drill down)", {**axes(None, None, axisType="Categorical"), **LEGEND, **users("Registered Rentals", "Casual Rentals")},
                             "Registered and casual rentals by year, with drill-down to quarter and month")
    p |= so_what(f"{work_share:.0%} of added rides came on working days. Growth cooled from {q_growth[1]:.0%} in the first quarter to {q_growth[4]:.0%} in the last.",
                 "Protect the commuter base first, then open new sources of growth. See Growth Decisions.")
    pages["executive_overview"] = ("Executive Demand Overview", p)

    # 2 ---------------------------------------------------------------- timing
    p = rail() | headline(f"Demand follows the weather: summer days carry {season['Summer'] / season['Winter']:.1f} times the rides of winter days",
                          "Chapter 2: What moves demand?  Average rentals per day unless stated. Demand level mix shows the share of days.")
    avg = [mea("Average Rentals per Day")]
    p["month_year"] = visual("lineChart", (X0, 86, 519, 272), {"Category": [col("Calendar", "Month")], "Series": [col("Calendar", "Year")], "Y": avg}, "Average daily rentals by month and year",
                             {"categoryAxis": [props(showAxisTitle=False)], "valueAxis": [props(showAxisTitle=False, start=0)], **LEGEND, "lineStyles": [props(strokeWidth=3)],
                              "dataPoint": [props(by_value("Calendar", "Year", 2011), fill=GREY), props(by_value("Calendar", "Year", 2012), fill=HOT)]},
                             "Average daily rentals by month, one line per year", sort=col("Calendar", "Month"))
    half = (519 - 10) / 2
    p["season"] = visual("clusteredColumnChart", (X0 + 529, 86, half, 272), {"Category": [col("Calendar", "Season")], "Y": avg}, "By season",
                         {**axes(), **LABELS, **NO_LEGEND, **highlight("Calendar", "Season", "Summer")}, "Average daily rentals by season", sort=col("Calendar", "Season"))
    p["demand_level"] = visual("hundredPercentStackedColumnChart", (X0 + 529 + half + 10, 86, half, 272), {"Category": [col("Calendar", "Season")], "Series": [col("Daily", "Demand Level")], "Y": [mea("Number of Days")]},
                               "Demand level mix",
                               {**axes(), **LEGEND, "dataPoint": [props(by_value("Daily", "Demand Level", k), fill=c) for k, c in [("Low", "#2A6473"), ("Medium", "#2F9AA6"), ("High", "#8FE3E0")]]},
                               "Share of low, medium and high demand days in each season", sort=col("Calendar", "Season"))
    q = (WIDTH - 30) / 4
    quart = lambda i: (X0 + i * (q + 10), 368, q, 272)
    p["weekday"] = visual("clusteredColumnChart", quart(0), {"Category": [col("Calendar", "Weekday")], "Y": avg}, "By weekday",
                          {**axes(), **NO_LEGEND, **highlight("Calendar", "Weekday", "Fri")}, "Average daily rentals by weekday", sort=col("Calendar", "Weekday"))
    p["day_type"] = visual("clusteredColumnChart", quart(1), {"Category": [col("Calendar", "Day Type")], "Y": avg, "Tooltips": [mea("Number of Days")]}, "By day type",
                           {**axes(), **LABELS, **NO_LEGEND, **highlight("Calendar", "Day Type", "Working")}, "Average daily rentals by day type", sort=col("Calendar", "Day Type"))
    p["weather"] = visual("clusteredBarChart", quart(2), {"Category": [col("Weather", "Weather")], "Y": avg, "Tooltips": [mea("Number of Days")]}, "By weather",
                          {**axes(maxMarginFactor=45), **LABELS, **NO_LEGEND, **highlight("Weather", "Weather", "Light rain / snow", CASUAL)}, "Average daily rentals by weather situation", sort=col("Weather", "Weather"))
    p["temperature"] = visual("scatterChart", quart(3), {"Category": [col("Calendar", "Date")], "X": [mea("Average Temperature", "Temperature (°C)")], "Y": [mea("Total Rentals", "Rentals")]},
                              "Temperature and daily rentals", {**axes("Temperature (°C)"), **NO_LEGEND, "dataPoint": [props(defaultColor=HOT)], "bubbles": [props(bubbleSize=-25)], "fillPoint": [props(show=True)]},
                              "Scatter plot of daily temperature against daily rentals")
    p |= so_what(f"Days of 20–30 °C average {warm:,.0f} rides; days at or below 5 °C average {cold:,.0f}. Wet days run {1 - wet:.0%} below their month's average.",
                 "Set staffing from the weather forecast, and move maintenance into winter and wet days.")
    pages["calendar_weather"] = ("Calendar, Weather & Seasonal Patterns", p)

    # 3 ---------------------------------------------------------------- riders
    p = rail() | headline(f"Commuters set the rhythm: three hours carry {peak_share:.0%} of working-day rides",
                          "Chapter 3: Who rides, and when?  Average rentals per recorded hour.")
    hour_axis = dict(axisType="Scalar", start=0, end=23)
    thick = {"lineStyles": [props(strokeWidth=3)]}
    p["schedule_profile"] = visual("lineChart", slot(0, 86, 292), {"Category": [col("Hourly", "Hour")], "Series": [col("Calendar", "Schedule")], "Y": [mea("Average Rentals per Hour")]}, "Hourly profile by schedule",
                                   {**axes("Hour of day", None, **hour_axis), **LEGEND, **thick,
                                    "dataPoint": [props(by_value("Calendar", "Schedule", "Working day"), fill=WORKING), props(by_value("Calendar", "Schedule", "Non-working day"), fill=NON_WORKING)]},
                                   "Average rentals by hour for working and non-working days", sort=col("Hourly", "Hour"))
    p["user_profile"] = visual("lineChart", slot(1, 86, 292), {"Category": [col("Hourly", "Hour")], "Y": [mea("Average Registered per Hour", "Registered"), mea("Average Casual per Hour", "Casual")]}, "Hourly profile by user type",
                               {**axes("Hour of day", None, **hour_axis), **LEGEND, **thick, **users("Average Registered per Hour", "Average Casual per Hour")},
                               "Average rentals by hour for registered and casual users", sort=col("Hourly", "Hour"))
    p["user_mix"] = visual("hundredPercentStackedColumnChart", slot(2, 86, 292), {"Category": [col("Calendar", "Season")], "Y": [mea("Registered Rentals", "Registered"), mea("Casual Rentals", "Casual")]}, "User mix by season",
                           {**axes(), **LEGEND, "labels": [props(show=True, fontSize=9, color="#FFFFFF", labelPrecision=1)], **users("Registered Rentals", "Casual Rentals")},
                           "Registered and casual share of rentals by season", sort=col("Calendar", "Season"))
    gradient = {"solid": {"color": {"expr": {"FillRule": {"Input": mea("Average Rentals per Hour")["field"], "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": "'#102C3C'"}}}, "max": {"color": {"Literal": {"Value": "'#178088'"}}},
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}
    p["heatmap"] = visual("pivotTable", (X0, 388, WIDTH, 252), {"Rows": [col("Calendar", "Weekday")], "Columns": [col("Hourly", "Hour")], "Values": [mea("Average Rentals per Hour")]},
                          "Average rentals by weekday and hour of day",
                          {"values": [props(fontSize=9), props({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"{MT}.Average Rentals per Hour"}, backColor=gradient)],
                           "subTotals": [props(rowSubtotals=False, columnSubtotals=False)], "columnHeaders": [props(fontSize=9, alignment="Right", autoSizeColumnWidth=False)], "rowHeaders": [props(fontSize=9)],
                           "grid": [props(rowPadding=3)], "columnWidth": [props(by_measure("Average Rentals per Hour"), value=39)]},
                          "Heatmap table of average rentals by weekday and hour")
    p |= so_what(f"Working-day midday runs at {midday / peak17:.0%} of the 17:00 peak. Weekends and holidays are {off_days:.0%} of days but {casual_off:.0%} of casual rides.",
                 "Stage bikes before 08:00 and 17:00, offer midday deals, and promote membership at weekends.")
    pages["hourly_users"] = ("Hourly and User-Type Analysis", p)

    # 4 ---------------------------------------------------------------- decisions
    note = [[("HOW TO USE THIS PAGE", 9, "#A9C3CE", True)], [("", 5, "#FFFFFF", False)],
            [("Pick a growth rate for each lever on the right. The added rides update at once.", 10, "#FFFFFF", False)], [("", 6, "#FFFFFF", False)],
            [("The planner is simple arithmetic on 2012 rides. It is not a forecast, and it does not say an offer will reach that rate.", 10, "#D5E2E8", False)], [("", 6, "#FFFFFF", False)],
            [("The levers cover different rides, so nothing is counted twice.", 10, "#D5E2E8", False)]]
    p = rail(False, note) | headline("Four decisions that can keep demand growing", "Chapter 4: What should we do next?  Each idea starts from a pattern in the data and should be tested on a small scale first.")
    decisions = [
        (REGISTERED, "1  Protect the commuter peaks", f"{peak_share:.0%}", "of working-day rides", f"They fall at 08:00, 17:00 and 18:00, and registered riders brought {added.registered / added.cnt:.0%} of growth.",
         "Stage bikes and staff before each peak.", "Bikes available at peak times"),
        (CASUAL, "2  Turn casuals into members", f"{casual_window:.0%}", "of casual rides", "They start between 10:00 and 18:59 on weekends and holidays.",
         "Test a membership offer in those hours, March to October.", "New sign-ups per 1,000 casual rides"),
        (HOT, "3  Fill the midday gap", f"{midday / peak17:.0%}", "of the 17:00 peak", f"On working days, 10:00 to 15:59 averages {midday:,.0f} rides an hour against {peak17:,.0f} at 17:00.",
         "Test off-peak prices or employer lunch-hour deals.", "Midday rides per working day"),
        (WORKING, "4  Plan for winter and wet days", f"{1 - wet:.0%}", "fewer rides on wet days", f"Winter 2012 averaged {season12['Winter']:,.0f} rides a day against {season12['Summer']:,.0f} in summer, yet winter grew {winter[2012] / winter[2011] - 1:.0%}.",
         "Do maintenance then, and test a winter commuter offer.", "Winter rides per day, bikes in repair"),
    ]
    for i, (c, title, stat, unit, why, do, track) in enumerate(decisions):
        x, y = X0 + (i % 2) * 312, 86 + (i // 2) * 282
        p[f"decision_{i + 1}"] = textbox((x, y, 302, 272), [[(title, 12.5, TITLE, True)], [(stat, 24, c, True), ("  " + unit, 10.5, MUTED, False)], [("", 4, INK, False)], [("Why  ", 10.5, c, True), (why, 10.5, INK, False)], [("", 5, INK, False)],
                                                             [("Do  ", 10.5, c, True), (do, 10.5, INK, False)], [("", 5, INK, False)], [("Track  ", 10.5, c, True), (track, 10.5, INK, False)]], CARD, (14, 16))
        p[f"decision_bar_{i + 1}"] = bar((x + 12, y, 278, 5), c)
    px, pw = X0 + 634, WIDTH - 634
    p["planner_title"] = textbox((px, 86, pw, 40), [[("What if?  ", 13, "#FFFFFF", True), ("Growth on 2012 rides", 10.5, "#D5E2E8", False)]], RAIL, (7, 14))
    for i, (label, t, c) in enumerate([("Commuter peak rides (08, 17, 18, working days)", "Peak Lever", "Peak Growth"), ("Midday rides (10:00–15:59, working days)", "Midday Lever", "Midday Growth"),
                                       ("Casual rides on weekends and holidays", "Weekend Lever", "Weekend Growth")]):
        start = {"filter": {"Version": 2, "From": [{"Name": "l", "Entity": t, "Type": 0}], "Where": [{"Condition": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "l"}}, "Property": c}}], "Values": [[{"Literal": {"Value": "10L"}}]]}}}]}}
        p[f"lever_{i + 1}"] = visual("slicer", (px, 132 + i * 76, pw, 70), {"Values": [col(t, c)]}, label,
                                     {"data": [props(mode="Basic")], "general": [{"properties": {"orientation": lit(1), "filter": start}}], "header": [props(show=False)],
                                      "selection": [props(singleSelect=True)], "items": [props(textSize=10, fontColor="#FFFFFF", background=RAIL_LIGHT, outlineColor=LINE)]}, f"Growth rate for: {label}")
    cw = (pw - 10) / 2
    kpi(p, 1, (px, 362, cw, 92), "Added rides a year", "Scenario Added Rides", "on top of 2012", HOT)
    kpi(p, 2, (px + cw + 10, 362, cw, 92), "Total growth", "Scenario Growth", "against 2012", NON_WORKING)
    p["scenario_levers"] = visual("clusteredBarChart", (px, 464, pw, 176), {"Category": [col("Lever Names", "Lever")], "Y": [mea("Scenario Rides by Lever", "Added rides")]},
                                  "Added rides by lever", {**axes(maxMarginFactor=40), **LABELS, **NO_LEGEND,
                                                           "dataPoint": [props(by_value("Lever Names", "Lever", k), fill=c) for k, c in [("Commuter peak", REGISTERED), ("Midday", HOT), ("Weekend casual", CASUAL)]]},
                                  "Added rides from each lever at the chosen growth rates", sort=col("Lever Names", "Lever"))
    p["so_what"] = textbox((X0, 650, WIDTH, 60), [[("Before investing  ", 11, CASUAL, True), ("The data shows when demand happens, not why, and it has no prices, costs, bike availability or station shortages. "
                                                    "Collect those first, run each idea as a small pilot, and compare it with a similar period without the offer.", 10.5, INK, False)]], CARD, (8, 14))
    pages["growth_decisions"] = ("Growth Decisions", p)

    # 5 ---------------------------------------------------------------- notes
    p = rail(False) | headline("How to read the numbers", "Metric definitions, data source and limits.")
    p["metric_table"] = visual("tableEx", (X0, 86, 660, 624), {"Values": [col("Metric Notes", "Metric"), col("Metric Notes", "Definition")]}, "Metric definitions",
                               {"values": [props(fontSize=9, wordWrap=True)], "columnHeaders": [props(fontSize=9.5)], "total": [props(totals=False)], "grid": [props(rowPadding=2)],
                                "columnWidth": [props({"metadata": "Metric Notes.Metric"}, value=170), props({"metadata": "Metric Notes.Definition"}, value=455)]},
                               "Table of metric definitions", sort=col("Metric Notes", "Metric"))
    low, high = day.cnt.quantile([1 / 3, 2 / 3])
    notes = [
        ("Source. ", "UCI Bike Sharing Dataset (dataset 275): 731 days and 17,379 hourly records, Washington, D.C., 2011–2012."),
        ("Two tables, one set of rides. ", "Totals use the daily file; hourly averages and the planner use the hourly file. They are never added together."),
        ("Missing hours. ", f"{731 * 24 - len(hour)} hours have no record. They are left out of hourly averages."),
        ("Weather filter. ", "Daily charts use the day's weather; hourly charts use that hour's weather."),
        ("Demand levels. ", f"Low is up to {low:,.0f} rentals, high is above {high:,.0f}: three equal groups of days, not a prediction."),
        ("Association only. ", "Patterns with weather and temperature do not prove causes."),
        ("Two years only. ", "One year-on-year change is not a trend. Check recent data before acting."),
        ("Not in the data. ", "Prices, costs, bike availability, stations and shortages. The project's synthetic trips are not used."),
    ]
    p["limitations"] = textbox((X0 + 670, 86, WIDTH - 670, 624), [[("Data and limits", 13, TITLE, True)]] + [x for a, b in notes for x in ([[("", 5, INK, False)]] + [[(a, 10, TITLE, True), (b, 10, INK, False)]])], CARD, (12, 16))
    pages["definitions"] = ("Definitions and Limitations", p)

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
    day = pd.read_csv(ROOT / "data/processed/day_clean.csv")
    hour = pd.read_csv(ROOT / "data/processed/hour_clean.csv")
    build_model(folders[0])
    build_report(folders[1], day, hour)
    dump(OUT / f"{NAME}.pbip", {"$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                                "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    print("Built", OUT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
