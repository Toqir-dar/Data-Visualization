"""Build detailed progress PDF: work so far, data explanation, supervisor improvements."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor, black
from reportlab.lib.units import inch, mm
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY

report_dir = Path(__file__).resolve().parents[1] / "report"
out = report_dir / "pdf" / "Project_Progress_Part_A_Detailed.pdf"

PAGE_W, _ = A4
MARGIN = 0.65 * inch

NAVY = HexColor("#1B3A4B")
TEAL = HexColor("#2A6F7F")
LIGHT = HexColor("#E8F1F4")
SOFT = HexColor("#F7FAFB")
GRAY = HexColor("#44555C")
LINE = HexColor("#C5D4DA")
ACCENT = HexColor("#8B4513")

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=26,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverSub",
        fontName="Helvetica",
        fontSize=11,
        leading=14,
        textColor=TEAL,
        alignment=TA_CENTER,
        spaceAfter=4,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverMeta",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=GRAY,
        alignment=TA_CENTER,
        spaceAfter=2,
    )
)
styles.add(
    ParagraphStyle(
        name="H1",
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=NAVY,
        spaceBefore=4,
        spaceAfter=8,
    )
)
styles.add(
    ParagraphStyle(
        name="H2",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=TEAL,
        spaceBefore=10,
        spaceAfter=5,
    )
)
styles.add(
    ParagraphStyle(
        name="H3",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=NAVY,
        spaceBefore=7,
        spaceAfter=3,
    )
)
styles.add(
    ParagraphStyle(
        name="Body",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=black,
        alignment=TA_JUSTIFY,
        spaceAfter=5,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyTight",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=black,
        alignment=TA_JUSTIFY,
        spaceAfter=3,
    )
)
styles.add(
    ParagraphStyle(
        name="BulletBody",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=black,
        leftIndent=10,
        spaceAfter=2,
    )
)
styles.add(
    ParagraphStyle(
        name="Callout",
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=11,
        textColor=NAVY,
        leftIndent=6,
        rightIndent=6,
        spaceBefore=3,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="Warn",
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=11,
        textColor=ACCENT,
        leftIndent=6,
        rightIndent=6,
        spaceBefore=3,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="TableCell",
        fontName="Helvetica",
        fontSize=7.5,
        leading=9.5,
        textColor=black,
    )
)
styles.add(
    ParagraphStyle(
        name="TableHead",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        textColor=HexColor("#FFFFFF"),
    )
)


def table_style(header_color=NAVY):
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), header_color),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
    )


story = []

# ========== COVER ==========
story.append(Spacer(1, 28))
story.append(Paragraph("Bike Sharing Demand &amp; Mobility Analytics", styles["CoverTitle"]))
story.append(Paragraph("Detailed Progress Report — Part A Complete", styles["CoverSub"]))
story.append(Spacer(1, 6))
story.append(
    HRFlowable(width="80%", thickness=1.5, color=TEAL, spaceBefore=2, spaceAfter=8, hAlign="CENTER")
)
story.append(
    Paragraph("Group 02 | Data Visualization | Capital Bikeshare (UCI) 2011–2012", styles["CoverMeta"])
)
story.append(Spacer(1, 10))

members = [
    [Paragraph("<b>Name</b>", styles["TableHead"]), Paragraph("<b>Roll number</b>", styles["TableHead"])],
    [Paragraph("Toqir Dar", styles["TableCell"]), Paragraph("2024-DS-34", styles["TableCell"])],
    [Paragraph("Abdullah Amjad", styles["TableCell"]), Paragraph("2024-DS-55", styles["TableCell"])],
    [Paragraph("Essam Bhatti", styles["TableCell"]), Paragraph("2024-DS-10", styles["TableCell"])],
    [Paragraph("Huzaifa Muzammil", styles["TableCell"]), Paragraph("2024-DS-47", styles["TableCell"])],
]
mt = Table(members, colWidths=[3.0 * inch, 2.2 * inch])
mt.setStyle(table_style())
story.append(mt)
story.append(Spacer(1, 12))

story.append(
    Paragraph(
        "This report documents <b>what the team has completed so far</b> (Part A), "
        "explains the <b>dataset and every column</b> in plain language, summarises "
        "analytical questions / risks / problem definition, and records "
        "<b>supervisor-recommended improvements</b> to enhance the dataset "
        "(for example ride IDs and station-level fields).",
        styles["Body"],
    )
)

toc = [
    [Paragraph("<b>Section</b>", styles["TableHead"]), Paragraph("<b>Content</b>", styles["TableHead"])],
    [Paragraph("1", styles["TableCell"]), Paragraph("Project status — what we have done so far", styles["TableCell"])],
    [Paragraph("2", styles["TableCell"]), Paragraph("Dataset explanation (context, grain, files)", styles["TableCell"])],
    [Paragraph("3", styles["TableCell"]), Paragraph("Full column dictionary (every field)", styles["TableCell"])],
    [Paragraph("4", styles["TableCell"]), Paragraph("Part A deliverables (A1–A6 summary)", styles["TableCell"])],
    [Paragraph("5", styles["TableCell"]), Paragraph("Supervisor improvements — enhance the dataset", styles["TableCell"])],
    [Paragraph("6", styles["TableCell"]), Paragraph("Next steps (Parts B–E)", styles["TableCell"])],
]
toc_t = Table(toc, colWidths=[0.6 * inch, 5.4 * inch])
toc_t.setStyle(table_style(TEAL))
story.append(Spacer(1, 8))
story.append(toc_t)
story.append(PageBreak())

# ========== 1. STATUS ==========
story.append(Paragraph("1. Project status — what we have done so far", styles["H1"]))
story.append(
    Paragraph(
        "The assignment is an end-to-end analytics system (Python, SQL, Power BI, Streamlit). "
        "To date the team has finished <b>Part A – Dataset Understanding and Problem Definition</b> "
        "and set up the project repository.",
        styles["Body"],
    )
)

status = [
    [Paragraph("<b>Item</b>", styles["TableHead"]), Paragraph("<b>Status</b>", styles["TableHead"]), Paragraph("<b>Where</b>", styles["TableHead"])],
    [Paragraph("Group setup &amp; roles", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("README, notebook title", styles["TableCell"])],
    [Paragraph("Dataset obtained (day + hour)", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("data/raw/", styles["TableCell"])],
    [Paragraph("A1 Real-world context", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("A2 Observation unit &amp; coverage", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("A3 Data dictionary / field classes", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("A4 Analytical questions (12)", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("A5 Quality &amp; interpretation risks (8)", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("A6 Problem definition", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Notebook + Part A report", styles["TableCell"])],
    [Paragraph("GitHub repository", styles["TableCell"]), Paragraph("Done", styles["TableCell"]), Paragraph("Data-Visualization remote", styles["TableCell"])],
    [Paragraph("Part B — cleaning &amp; EDA", styles["TableCell"]), Paragraph("Not started", styles["TableCell"]), Paragraph("Next", styles["TableCell"])],
    [Paragraph("Part C — SQL", styles["TableCell"]), Paragraph("Not started", styles["TableCell"]), Paragraph("Later", styles["TableCell"])],
    [Paragraph("Part D — Power BI", styles["TableCell"]), Paragraph("Not started", styles["TableCell"]), Paragraph("Later", styles["TableCell"])],
    [Paragraph("Part E — Streamlit", styles["TableCell"]), Paragraph("Not started", styles["TableCell"]), Paragraph("Later", styles["TableCell"])],
]
st = Table(status, colWidths=[2.4 * inch, 1.1 * inch, 2.5 * inch])
st.setStyle(table_style())
story.append(st)

story.append(Paragraph("Key verified facts from local files", styles["H2"]))
story.append(Paragraph("• day.csv: <b>731</b> rows × 16 columns (1 Jan 2011 – 31 Dec 2012).", styles["BulletBody"]))
story.append(Paragraph("• hour.csv: <b>17,379</b> rows × 17 columns (includes <b>hr</b>).", styles["BulletBody"]))
story.append(Paragraph("• Total rentals (cnt): <b>3,292,679</b> — same sum in both files (do not add both).", styles["BulletBody"]))
story.append(Paragraph("• Expected full hours = 731×24 = 17,544; actual hourly rows = 17,379 (~165 hours missing).", styles["BulletBody"]))
story.append(Paragraph("• workingday=1: 500 days; workingday=0: 231 days (~21 holidays + ~210 weekend-like).", styles["BulletBody"]))

story.append(PageBreak())

# ========== 2. DATASET ==========
story.append(Paragraph("2. Dataset explanation", styles["H1"]))
story.append(Paragraph("2.1 Real-world context", styles["H2"]))
story.append(
    Paragraph(
        "Bike-sharing systems let people rent a bicycle from one location and return it at another. "
        "The UCI Bike Sharing Dataset records <b>Capital Bikeshare</b> activity in Washington, D.C. "
        "for <b>2011–2012</b>, with calendar attributes and weather. "
        "We act as junior analysts for a city mobility operator: explain <b>when</b> demand peaks, "
        "<b>how</b> weather/calendar relate to usage, and what that means for staffing and bike availability. "
        "Analysis is descriptive/associative — not causal, and not station-level.",
        styles["Body"],
    )
)

story.append(Paragraph("2.2 Files and grain", styles["H2"]))
files = [
    [Paragraph("<b>Aspect</b>", styles["TableHead"]), Paragraph("<b>Detail</b>", styles["TableHead"])],
    [Paragraph("System", styles["TableCell"]), Paragraph("Capital Bikeshare (Washington, D.C. area)", styles["TableCell"])],
    [Paragraph("Time", styles["TableCell"]), Paragraph("2011-01-01 to 2012-12-31 (two full years)", styles["TableCell"])],
    [Paragraph("Geography", styles["TableCell"]), Paragraph("City-system aggregate — no stations, routes, or inventory", styles["TableCell"])],
    [Paragraph("day.csv", styles["TableCell"]), Paragraph("1 row = 1 calendar day (731 × 16)", styles["TableCell"])],
    [Paragraph("hour.csv", styles["TableCell"]), Paragraph("1 row = 1 hour (17,379 × 17; includes hr)", styles["TableCell"])],
    [Paragraph("Outcomes", styles["TableCell"]), Paragraph("casual, registered, cnt (= casual + registered)", styles["TableCell"])],
]
ft = Table(files, colWidths=[1.3 * inch, 4.7 * inch])
ft.setStyle(table_style())
story.append(ft)
story.append(
    Paragraph(
        "<b>Grain rule:</b> use day.csv for calendar/weather/season questions; hour.csv for time-of-day. "
        "Never sum both files for the same period (double-counting).",
        styles["Callout"],
    )
)

story.append(Paragraph("2.3 User types and weather codes (quick reference)", styles["H2"]))
story.append(Paragraph("• <b>casual</b> — non-member / occasional riders (often leisure).", styles["BulletBody"]))
story.append(Paragraph("• <b>registered</b> — members (often commute-oriented).", styles["BulletBody"]))
story.append(Paragraph("• <b>cnt</b> — total rentals = casual + registered.", styles["BulletBody"]))
story.append(Paragraph("• <b>weathersit 1</b> Clear / Partly cloudy · <b>2</b> Mist / Cloudy · <b>3</b> Light rain/snow · <b>4</b> Heavy rain/snow/fog.", styles["BulletBody"]))
story.append(Paragraph("• <b>season</b> 1=winter, 2=spring, 3=summer, 4=fall · <b>yr</b> 0=2011, 1=2012.", styles["BulletBody"]))
story.append(
    Paragraph(
        "Weather numeric fields (temp, atemp, hum, windspeed) are <b>normalized</b>, not raw °C / % / mph. "
        "Label them clearly or denormalize for stakeholders.",
        styles["Warn"],
    )
)

story.append(PageBreak())

# ========== 3. COLUMNS ==========
story.append(Paragraph("3. Full column dictionary", styles["H1"]))
story.append(
    Paragraph(
        "Every field used in the project. Analytical type matters: codes that look numeric "
        "must still be treated as categories.",
        styles["Body"],
    )
)

story.append(Paragraph("3.1 Fields in both day.csv and hour.csv", styles["H2"]))
cols = [
    [
        Paragraph("<b>Column</b>", styles["TableHead"]),
        Paragraph("<b>Type</b>", styles["TableHead"]),
        Paragraph("<b>Meaning</b>", styles["TableHead"]),
    ],
    [Paragraph("instant", styles["TableCell"]), Paragraph("Identifier", styles["TableCell"]), Paragraph("Row ID / record index", styles["TableCell"])],
    [Paragraph("dteday", styles["TableCell"]), Paragraph("Date", styles["TableCell"]), Paragraph("Calendar date of the observation", styles["TableCell"])],
    [Paragraph("season", styles["TableCell"]), Paragraph("Categorical", styles["TableCell"]), Paragraph("1 winter, 2 spring, 3 summer, 4 fall", styles["TableCell"])],
    [Paragraph("yr", styles["TableCell"]), Paragraph("Categorical", styles["TableCell"]), Paragraph("0 = 2011, 1 = 2012", styles["TableCell"])],
    [Paragraph("mnth", styles["TableCell"]), Paragraph("Categorical", styles["TableCell"]), Paragraph("Month number 1–12", styles["TableCell"])],
    [Paragraph("holiday", styles["TableCell"]), Paragraph("Binary", styles["TableCell"]), Paragraph("1 = holiday (D.C. schedule), else 0", styles["TableCell"])],
    [Paragraph("weekday", styles["TableCell"]), Paragraph("Categorical", styles["TableCell"]), Paragraph("Day of week 0–6 (Sun–Sat here)", styles["TableCell"])],
    [Paragraph("workingday", styles["TableCell"]), Paragraph("Binary", styles["TableCell"]), Paragraph("1 if not weekend/holiday; else 0", styles["TableCell"])],
    [Paragraph("weathersit", styles["TableCell"]), Paragraph("Categorical", styles["TableCell"]), Paragraph("1–4 weather severity (see §2.3)", styles["TableCell"])],
    [Paragraph("temp", styles["TableCell"]), Paragraph("Normalized", styles["TableCell"]), Paragraph("Scaled temperature (not raw °C)", styles["TableCell"])],
    [Paragraph("atemp", styles["TableCell"]), Paragraph("Normalized", styles["TableCell"]), Paragraph("Scaled feeling temperature", styles["TableCell"])],
    [Paragraph("hum", styles["TableCell"]), Paragraph("Normalized", styles["TableCell"]), Paragraph("Humidity ÷ 100", styles["TableCell"])],
    [Paragraph("windspeed", styles["TableCell"]), Paragraph("Normalized", styles["TableCell"]), Paragraph("Wind speed ÷ 67", styles["TableCell"])],
    [Paragraph("casual", styles["TableCell"]), Paragraph("Count", styles["TableCell"]), Paragraph("Non-member rental count", styles["TableCell"])],
    [Paragraph("registered", styles["TableCell"]), Paragraph("Count", styles["TableCell"]), Paragraph("Member rental count", styles["TableCell"])],
    [Paragraph("cnt", styles["TableCell"]), Paragraph("Count", styles["TableCell"]), Paragraph("Total rentals = casual + registered", styles["TableCell"])],
]
ct = Table(cols, colWidths=[1.1 * inch, 1.1 * inch, 3.8 * inch])
ct.setStyle(table_style())
story.append(ct)

story.append(Paragraph("3.2 Field only in hour.csv", styles["H2"]))
hr = [
    [
        Paragraph("<b>Column</b>", styles["TableHead"]),
        Paragraph("<b>Type</b>", styles["TableHead"]),
        Paragraph("<b>Meaning</b>", styles["TableHead"]),
    ],
    [
        Paragraph("hr", styles["TableCell"]),
        Paragraph("Categorical / time part", styles["TableCell"]),
        Paragraph("Hour of day 0–23 — used for peak-hour and working vs non-working profiles", styles["TableCell"]),
    ],
]
ht = Table(hr, colWidths=[1.1 * inch, 1.5 * inch, 3.4 * inch])
ht.setStyle(table_style(TEAL))
story.append(ht)

story.append(Paragraph("3.3 Field class summary", styles["H2"]))
story.append(Paragraph("• <b>Identifier:</b> instant", styles["BulletBody"]))
story.append(Paragraph("• <b>Date/time:</b> dteday; hr (hourly only); also yr, mnth, weekday as time attributes", styles["BulletBody"]))
story.append(Paragraph("• <b>Categorical/binary:</b> season, yr, mnth, hr, holiday, weekday, workingday, weathersit", styles["BulletBody"]))
story.append(Paragraph("• <b>Numerical continuous (normalized):</b> temp, atemp, hum, windspeed", styles["BulletBody"]))
story.append(Paragraph("• <b>Numerical counts:</b> casual, registered, cnt", styles["BulletBody"]))

story.append(PageBreak())

# ========== 4. PART A ==========
story.append(Paragraph("4. Part A deliverables summary (A1–A6)", styles["H1"]))

story.append(Paragraph("A1 — Real-world context", styles["H2"]))
story.append(
    Paragraph(
        "Defined Capital Bikeshare setting, analyst role, and business goal: explain demand over time "
        "and weather/calendar conditions for staffing and availability planning.",
        styles["BodyTight"],
    )
)

story.append(Paragraph("A2 — Observation unit and coverage", styles["H2"]))
story.append(
    Paragraph(
        "Documented city-wide aggregate grain, two-year window, day vs hour files, and the double-counting rule.",
        styles["BodyTight"],
    )
)

story.append(Paragraph("A3 — Data dictionary", styles["H2"]))
story.append(
    Paragraph(
        "Documented every field with type, meaning, and analytical role (see Section 3 of this PDF).",
        styles["BodyTight"],
    )
)

story.append(Paragraph("A4 — Twelve analytical questions", styles["H2"]))
qs = [
    "Q1 Total rentals and casual vs registered distribution",
    "Q2 Demand by month and season",
    "Q3 Highest/lowest average weekdays",
    "Q4 Working days vs weekends vs holidays",
    "Q5 Weather situations vs average rentals",
    "Q6 Temperature / feeling temperature vs volume",
    "Q7 Peak and lowest hours (hourly file)",
    "Q8 Hourly profile: working vs non-working days",
    "Q9 2011 vs 2012 change",
    "Q10 Conditions linked to unusually high demand",
    "Q11 Registered vs casual contribution by season",
    "Q12 Operational recommendations from patterns",
]
for q in qs:
    story.append(Paragraph(f"• {q}", styles["BulletBody"]))
story.append(
    Paragraph(
        "Grain map: Q1–Q6, Q9, Q11 mainly day.csv · Q7–Q8 hour.csv · Q10/Q12 may use both (state grain).",
        styles["Callout"],
    )
)

story.append(Paragraph("A5 — Eight data-quality / interpretation risks", styles["H2"]))
risks = [
    "Normalized weather scales — mislabeling misleads stakeholders",
    "No station inventory — cannot claim dock-level shortages",
    "Association ≠ causation for weather",
    "Missing hours in hour.csv can bias peak-hour stats",
    "Double-counting if day.csv and hour.csv totals are added",
    "Integer-coded categories must not be treated as continuous",
    "workingday=0 mixes weekends and holidays",
    "Only 2011–2012 — limited generalization",
]
for i, r in enumerate(risks, 1):
    story.append(Paragraph(f"• <b>R{i}.</b> {r}", styles["BulletBody"]))

story.append(Paragraph("A6 — Problem definition", styles["H2"]))
story.append(
    Paragraph(
        "<b>Business problem:</b> Explain rental demand over time and across weather, season, and calendar "
        "conditions to support staffing and bicycle availability planning.",
        styles["BodyTight"],
    )
)
story.append(
    Paragraph(
        "<b>Approach:</b> Reproducible descriptive analysis with consistent definitions in Python, SQL, "
        "Power BI, and Streamlit. Next: Part B — load, validate, clean, explore; keep originals in data/raw.",
        styles["BodyTight"],
    )
)

story.append(PageBreak())

# ========== 5. SUPERVISOR IMPROVEMENTS ==========
story.append(Paragraph("5. Supervisor improvements — enhance the dataset", styles["H1"]))
story.append(
    Paragraph(
        "Feedback from the supervisor: the current UCI files are useful for city-wide demand patterns, "
        "but they are <b>aggregates</b>. To make the analytics system richer and closer to real operations, "
        "the dataset should be enhanced with trip-level and station-level fields (for example "
        "<b>ride IDs</b>). This section records those recommendations and how they would change analysis.",
        styles["Body"],
    )
)

story.append(Paragraph("5.1 What is missing today", styles["H2"]))
story.append(
    Paragraph(
        "Each row is a daily or hourly <b>count</b> for the whole city. We cannot see individual trips, "
        "which bike was used, where it started/ended, how long the ride lasted, or whether a dock was empty. "
        "That blocks station rebalancing advice, route maps, and true utilization metrics.",
        styles["Body"],
    )
)

story.append(Paragraph("5.2 Recommended new columns / entities", styles["H2"]))
story.append(
    Paragraph(
        "If the operator (or a richer open feed such as trip-history exports) can provide trip-level data, "
        "add fields along these lines:",
        styles["BodyTight"],
    )
)

enh = [
    [
        Paragraph("<b>Proposed field</b>", styles["TableHead"]),
        Paragraph("<b>Example</b>", styles["TableHead"]),
        Paragraph("<b>Why it helps</b>", styles["TableHead"]),
    ],
    [
        Paragraph("ride_id / trip_id", styles["TableCell"]),
        Paragraph("Unique ID per rental", styles["TableCell"]),
        Paragraph("True trip grain; join events; audit duplicates", styles["TableCell"]),
    ],
    [
        Paragraph("bike_id", styles["TableCell"]),
        Paragraph("Asset identifier", styles["TableCell"]),
        Paragraph("Utilization, maintenance, fleet sizing", styles["TableCell"]),
    ],
    [
        Paragraph("start_station_id / name", styles["TableCell"]),
        Paragraph("Origin dock", styles["TableCell"]),
        Paragraph("Hotspots, empty-dock risk, local demand", styles["TableCell"]),
    ],
    [
        Paragraph("end_station_id / name", styles["TableCell"]),
        Paragraph("Destination dock", styles["TableCell"]),
        Paragraph("Flows, imbalance, rebalancing routes", styles["TableCell"]),
    ],
    [
        Paragraph("start_time / end_time", styles["TableCell"]),
        Paragraph("Trip timestamps", styles["TableCell"]),
        Paragraph("Duration, exact peaks, late-night patterns", styles["TableCell"]),
    ],
    [
        Paragraph("trip_duration_sec", styles["TableCell"]),
        Paragraph("Ride length", styles["TableCell"]),
        Paragraph("Short hops vs long leisure trips", styles["TableCell"]),
    ],
    [
        Paragraph("member_type", styles["TableCell"]),
        Paragraph("casual / registered (per trip)", styles["TableCell"]),
        Paragraph("User mix at trip level (today only in aggregates)", styles["TableCell"]),
    ],
    [
        Paragraph("start_lat / start_lng", styles["TableCell"]),
        Paragraph("Coordinates", styles["TableCell"]),
        Paragraph("Maps, spatial clusters, catchment areas", styles["TableCell"]),
    ],
    [
        Paragraph("end_lat / end_lng", styles["TableCell"]),
        Paragraph("Coordinates", styles["TableCell"]),
        Paragraph("OD maps and corridor analysis", styles["TableCell"]),
    ],
    [
        Paragraph("dock_capacity / bikes_available", styles["TableCell"]),
        Paragraph("Inventory snapshot", styles["TableCell"]),
        Paragraph("Prove shortages; SLA / availability KPIs", styles["TableCell"]),
    ],
]
et = Table(enh, colWidths=[1.55 * inch, 1.45 * inch, 3.0 * inch])
et.setStyle(table_style())
story.append(et)

story.append(Paragraph("5.3 How this would improve the project", styles["H2"]))
story.append(
    Paragraph(
        "• <b>Stronger operational advice</b> — move from “city demand is high at 8 a.m.” to "
        "“stations A/B need more bikes before the morning peak.”",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>New visuals</b> — origin–destination maps, station heatmaps, duration distributions, bike utilization.",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>Better SQL model</b> — trips, stations, bikes as related tables with real keys (ride_id, station_id).",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>Richer Power BI / Streamlit</b> — slicers by station, corridor, duration band; availability KPIs.",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>Clearer user-mix stories</b> — casual vs registered behaviour per trip, not only daily totals.",
        styles["BulletBody"],
    )
)

story.append(Paragraph("5.4 Important honesty for the current submission", styles["H2"]))
story.append(
    Paragraph(
        "The official assignment dataset does <b>not</b> include ride IDs or stations. "
        "We will <b>not invent</b> fake trip IDs. For Parts B–E we continue with day.csv / hour.csv "
        "and state limitations (A5). Supervisor enhancements are recorded as a "
        "<b>recommended future upgrade path</b>: if trip-level data becomes available, "
        "the schema and dashboards should adopt the fields above.",
        styles["Warn"],
    )
)

story.append(Paragraph("5.5 Practical upgrade path (if richer data is approved)", styles["H2"]))
story.append(Paragraph("1. Obtain trip-history / GBFS-style feeds with ride_id and stations.", styles["BulletBody"]))
story.append(Paragraph("2. Keep current aggregates as a validated summary layer (for trend checks).", styles["BulletBody"]))
story.append(Paragraph("3. Design SQL: stations, bikes, trips (+ optional weather join by timestamp).", styles["BulletBody"]))
story.append(Paragraph("4. Rebuild dashboards with station and trip-duration pages.", styles["BulletBody"]))
story.append(Paragraph("5. Revisit Q12 recommendations with dock-level evidence.", styles["BulletBody"]))

story.append(PageBreak())

# ========== 6. NEXT ==========
story.append(Paragraph("6. Next steps (Parts B–E)", styles["H1"]))
next_rows = [
    [
        Paragraph("<b>Part</b>", styles["TableHead"]),
        Paragraph("<b>Focus</b>", styles["TableHead"]),
        Paragraph("<b>Link to Part A</b>", styles["TableHead"]),
    ],
    [
        Paragraph("B — Python / Pandas", styles["TableCell"]),
        Paragraph("Validate, clean, EDA, ≥10 visuals, ≥5 findings", styles["TableCell"]),
        Paragraph("Answer A4; respect A5; keep data/raw untouched", styles["TableCell"]),
    ],
    [
        Paragraph("C — SQL", styles["TableCell"]),
        Paragraph("Schema, import, analytical queries", styles["TableCell"]),
        Paragraph("Same questions &amp; grain; verify totals vs Pandas", styles["TableCell"]),
    ],
    [
        Paragraph("D — Power BI", styles["TableCell"]),
        Paragraph("3+ pages, KPIs, slicers, DAX", styles["TableCell"]),
        Paragraph("Operator-facing view of A6 problem", styles["TableCell"]),
    ],
    [
        Paragraph("E — Streamlit", styles["TableCell"]),
        Paragraph("Interactive web exploration app", styles["TableCell"]),
        Paragraph("Same cleaned metrics; show data-quality notes", styles["TableCell"]),
    ],
]
nt = Table(next_rows, colWidths=[1.4 * inch, 2.3 * inch, 2.3 * inch])
nt.setStyle(table_style(TEAL))
story.append(nt)

story.append(Spacer(1, 10))
story.append(Paragraph("Short takeaway", styles["H2"]))
story.append(
    Paragraph(
        "Part A is complete: we understand the Capital Bikeshare aggregate data, every column, "
        "twelve questions, eight risks, and a clear business problem. "
        "Supervisor guidance pushes us toward a <b>trip-level enhanced dataset</b> "
        "(ride IDs, stations, durations, inventory) when available—without fabricating those fields now. "
        "Immediate next work is Part B on the current official files.",
        styles["Body"],
    )
)

story.append(Spacer(1, 8))
story.append(HRFlowable(width="100%", thickness=1, color=LINE, spaceBefore=2, spaceAfter=6))
story.append(
    Paragraph(
        "Sources: notebooks/Project_Analysis.ipynb; report/md/Part_A_Dataset_Understanding.md; "
        "local data/raw/day.csv &amp; hour.csv. Dataset citation: Fanaee-T, H. (2013). Bike Sharing [Dataset]. "
        "UCI Machine Learning Repository. https://doi.org/10.24432/C5W894",
        styles["CoverMeta"],
    )
)


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(
        PAGE_W / 2, 11 * mm, f"Group 02 | Progress Report (Part A) | Page {doc.page}"
    )
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, 15 * mm, PAGE_W - MARGIN, 15 * mm)
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(out),
    pagesize=A4,
    leftMargin=MARGIN,
    rightMargin=MARGIN,
    topMargin=0.6 * inch,
    bottomMargin=0.65 * inch,
    title="Project Progress Part A Detailed — Bike Sharing Demand Analytics",
    author="Group 02 — Toqir Dar, Abdullah Amjad, Essam Bhatti, Huzaifa Muzammil",
)
doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
print("Wrote", out)
