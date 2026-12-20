"""Build A4–A6 study guide PDF."""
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
out = report_dir / "pdf" / "A4_A5_A6_Study_Guide.pdf"

PAGE_W, PAGE_H = A4
MARGIN = 0.7 * inch

NAVY = HexColor("#1B3A4B")
TEAL = HexColor("#2A6F7F")
LIGHT = HexColor("#E8F1F4")
SOFT = HexColor("#F7FAFB")
GRAY = HexColor("#44555C")
LINE = HexColor("#C5D4DA")

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=8,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverSub",
        fontName="Helvetica",
        fontSize=11,
        leading=15,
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
        fontSize=16,
        leading=20,
        textColor=NAVY,
        spaceBefore=6,
        spaceAfter=10,
    )
)
styles.add(
    ParagraphStyle(
        name="H2",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=TEAL,
        spaceBefore=12,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="H3",
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=4,
    )
)
styles.add(
    ParagraphStyle(
        name="Body",
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=black,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyTight",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=black,
        alignment=TA_JUSTIFY,
        spaceAfter=4,
    )
)
styles.add(
    ParagraphStyle(
        name="BulletBody",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=black,
        leftIndent=12,
        spaceAfter=3,
    )
)
styles.add(
    ParagraphStyle(
        name="Callout",
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=12,
        textColor=NAVY,
        leftIndent=8,
        rightIndent=8,
        spaceBefore=4,
        spaceAfter=8,
    )
)
styles.add(
    ParagraphStyle(
        name="TableCell",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=black,
    )
)
styles.add(
    ParagraphStyle(
        name="TableHead",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=HexColor("#FFFFFF"),
    )
)

story = []

# ---- Cover ----
story.append(Spacer(1, 36))
story.append(Paragraph("Bike Sharing Demand &amp; Mobility Analytics", styles["CoverTitle"]))
story.append(Paragraph("Study Guide: A4 · A5 · A6", styles["CoverSub"]))
story.append(Spacer(1, 8))
story.append(
    HRFlowable(width="80%", thickness=1.5, color=TEAL, spaceBefore=4, spaceAfter=10, hAlign="CENTER")
)
story.append(
    Paragraph("Part A – Dataset Understanding and Problem Definition", styles["CoverMeta"])
)
story.append(
    Paragraph(
        "Group 02 | Data Visualization | Capital Bikeshare (UCI) 2011–2012",
        styles["CoverMeta"],
    )
)
story.append(Spacer(1, 12))
members = [
    [
        Paragraph("<b>Name</b>", styles["TableHead"]),
        Paragraph("<b>Roll number</b>", styles["TableHead"]),
    ],
    [
        Paragraph("Toqir Dar", styles["TableCell"]),
        Paragraph("2024-DS-34", styles["TableCell"]),
    ],
    [
        Paragraph("Abdullah Amjad", styles["TableCell"]),
        Paragraph("2024-DS-55", styles["TableCell"]),
    ],
    [
        Paragraph("Essam Bhatti", styles["TableCell"]),
        Paragraph("2024-DS-10", styles["TableCell"]),
    ],
    [
        Paragraph("Huzaifa Muzammil", styles["TableCell"]),
        Paragraph("2024-DS-47", styles["TableCell"]),
    ],
]
mt_members = Table(members, colWidths=[3.2 * inch, 2.2 * inch])
mt_members.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ]
    )
)
story.append(mt_members)
story.append(Spacer(1, 14))
story.append(
    Paragraph(
        "This guide explains <b>A4 (analytical questions)</b>, "
        "<b>A5 (data-quality &amp; interpretation risks)</b>, and "
        "<b>A6 (problem definition)</b> with plain-language detail and examples "
        "from day.csv / hour.csv.",
        styles["Body"],
    )
)
story.append(Spacer(1, 10))

overview_data = [
    [
        Paragraph("<b>Section</b>", styles["TableHead"]),
        Paragraph("<b>What you must understand</b>", styles["TableHead"]),
    ],
    [
        Paragraph("A4", styles["TableCell"]),
        Paragraph(
            "Twelve project questions that drive Python, SQL, Power BI, and Streamlit work.",
            styles["TableCell"],
        ),
    ],
    [
        Paragraph("A5", styles["TableCell"]),
        Paragraph(
            "Eight risks that can make charts, totals, or recommendations wrong or misleading.",
            styles["TableCell"],
        ),
    ],
    [
        Paragraph("A6", styles["TableCell"]),
        Paragraph(
            "Business problem, analytical approach, grain rule, and success criteria for Part A.",
            styles["TableCell"],
        ),
    ],
]
ov = Table(overview_data, colWidths=[0.7 * inch, 5.5 * inch])
ov.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )
)
story.append(ov)
story.append(PageBreak())

# ---- A4 ----
story.append(Paragraph("A4. Project-specific analytical questions", styles["H1"]))
story.append(
    Paragraph(
        "Assignment requirement: write <b>at least 10</b> project-specific questions; "
        "the twelve Section 5 questions are the minimum required set. "
        "These questions define what Parts B–E must answer. Below: each question, "
        "what it means, which file/grain to use, and what a good answer looks like.",
        styles["Body"],
    )
)


def q_block(num, question, meaning, grain, answer):
    return KeepTogether(
        [
            Paragraph(f"Q{num}. {question}", styles["H2"]),
            Paragraph(f"<b>Meaning.</b> {meaning}", styles["BodyTight"]),
            Paragraph(f"<b>Grain / file.</b> {grain}", styles["BodyTight"]),
            Paragraph(f"<b>Good answer includes.</b> {answer}", styles["Callout"]),
        ]
    )


story.append(
    q_block(
        1,
        "How many rentals are recorded in total, and how are casual and registered rentals distributed?",
        "Establish the headline volume KPI and the user mix (members vs occasional riders).",
        "Either file works for totals if you do not double-count. Prefer <b>day.csv</b> for daily rollups; "
        "verify sum(cnt) matches across files (3,292,679 in the local data).",
        "Total cnt; totals and shares for casual vs registered; short comment on which group dominates.",
    )
)
story.append(
    q_block(
        2,
        "How does total rental demand vary by month and season?",
        "Find calendar seasonality for planning fleet and staffing across the year.",
        "<b>day.csv</b>. Group by mnth and season (map season codes to labels).",
        "Monthly and seasonal average or total cnt; which months/seasons are high vs low.",
    )
)
story.append(
    q_block(
        3,
        "Which weekdays have the highest and lowest average rentals?",
        "Identify strong vs weak days of week for operations scheduling.",
        "<b>day.csv</b>. Group by weekday; map 0–6 to day names (Sun–Sat in this dataset).",
        "Average cnt by weekday; clearly name highest and lowest days.",
    )
)
story.append(
    q_block(
        4,
        "How does demand differ between working days, weekends and holidays?",
        "Separate three day types—do not treat workingday=0 as “weekend only.”",
        "<b>day.csv</b>. Use workingday + holiday (+ weekday) to build Working / Weekend / Holiday.",
        "Average cnt (and maybe casual/registered mix) for each of the three day types.",
    )
)
story.append(
    q_block(
        5,
        "Which weather situations are associated with higher or lower average rentals?",
        "Compare demand across weathersit categories (associative, not causal).",
        "<b>day.csv</b> (or hour.csv if you need finer weather timing). Map weathersit 1–4 to labels.",
        "Average cnt by weather situation; phrase as association, not “weather causes.”",
    )
)
story.append(
    q_block(
        6,
        "How are temperature and feeling temperature associated with rental volume?",
        "Relate temp/atemp to cnt while remembering values are normalized.",
        "<b>day.csv</b> for daily association; hour.csv for finer detail. Label axes as normalized or denormalize.",
        "Scatter/correlation or binned averages for temp and atemp vs cnt; clear unit labeling.",
    )
)

story.append(PageBreak())
story.append(Paragraph("A4 continued", styles["H1"]))

story.append(
    q_block(
        7,
        "At what hours is demand highest and lowest in the hourly dataset?",
        "Find peak and trough hours for staffing and bike readiness.",
        "<b>hour.csv</b> only (uses hr). Note ~165 missing hour-rows vs 731×24.",
        "Average (or total) cnt by hr; identify peak and lowest hours; mention possible missing hours.",
    )
)
story.append(
    q_block(
        8,
        "How does the hourly demand profile differ between working days and non-working days?",
        "Compare commute-shaped vs leisure-shaped daily curves.",
        "<b>hour.csv</b>. Split by workingday (optionally refine holidays). Plot cnt by hr for each group.",
        "Two hourly profiles; note morning/evening peaks on working days vs midday peaks on non-working days if present.",
    )
)
story.append(
    q_block(
        9,
        "How has rental demand changed between the available years (2011 vs 2012)?",
        "One year-over-year comparison only (yr: 0=2011, 1=2012).",
        "<b>day.csv</b>. Compare totals or daily averages by yr; do not over-generalize beyond 2011–2012.",
        "2011 vs 2012 totals/averages and % change; limitation sentence about short window.",
    )
)
story.append(
    q_block(
        10,
        "Which conditions are associated with unusually high-demand periods?",
        "Describe when demand is extreme (high cnt days/hours) and shared conditions.",
        "day.csv for high-demand days; hour.csv for high-demand hours. Define a clear threshold (e.g. top 5%/10%).",
        "Definition of “high,” top conditions (season, weather, day type, hour), associative wording.",
    )
)
story.append(
    q_block(
        11,
        "What is the contribution of registered versus casual users across seasons?",
        "See whether member vs casual mix shifts by season.",
        "<b>day.csv</b>. Aggregate casual and registered by season; report shares or stacked comparison.",
        "Seasonal totals/shares for both user types; note which seasons are more casual-heavy.",
    )
)
story.append(
    q_block(
        12,
        "What operational recommendations can be made from observed demand patterns?",
        "Translate evidence into staffing / availability guidance without overclaiming.",
        "Uses findings from Q1–Q11. Stay city-wide and associative (A5 limits).",
        "3–5 evidence-linked recommendations (e.g. peak hours/days); explicit limits (no station stockouts, no causation).",
    )
)

# A4 memory table
story.append(Paragraph("A4 quick map: question → grain", styles["H2"]))
qmap = [
    [
        Paragraph("<b>Q</b>", styles["TableHead"]),
        Paragraph("<b>Theme</b>", styles["TableHead"]),
        Paragraph("<b>Primary file</b>", styles["TableHead"]),
    ],
    [
        Paragraph("1, 11", styles["TableCell"]),
        Paragraph("Volume &amp; user mix", styles["TableCell"]),
        Paragraph("day.csv", styles["TableCell"]),
    ],
    [
        Paragraph("2, 3, 4, 9", styles["TableCell"]),
        Paragraph("Calendar patterns", styles["TableCell"]),
        Paragraph("day.csv", styles["TableCell"]),
    ],
    [
        Paragraph("5, 6", styles["TableCell"]),
        Paragraph("Weather associations", styles["TableCell"]),
        Paragraph("day.csv", styles["TableCell"]),
    ],
    [
        Paragraph("7, 8", styles["TableCell"]),
        Paragraph("Time-of-day", styles["TableCell"]),
        Paragraph("hour.csv", styles["TableCell"]),
    ],
    [
        Paragraph("10, 12", styles["TableCell"]),
        Paragraph("Extremes &amp; recommendations", styles["TableCell"]),
        Paragraph("Both (state grain)", styles["TableCell"]),
    ],
]
qt = Table(qmap, colWidths=[1.0 * inch, 2.4 * inch, 2.8 * inch])
qt.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
    )
)
story.append(qt)
story.append(PageBreak())

# ---- A5 ----
story.append(Paragraph("A5. Data-quality and interpretation risks", styles["H1"]))
story.append(
    Paragraph(
        "Assignment requirement: identify <b>at least five</b> risks and explain how they may affect results. "
        "Your notebook lists eight. Each risk: meaning, evidence, if ignored, safe practice.",
        styles["Body"],
    )
)


def risk_block(num, title, meaning, evidence, wrong, safe):
    return KeepTogether(
        [
            Paragraph(f"{num}. {title}", styles["H2"]),
            Paragraph(f"<b>Meaning.</b> {meaning}", styles["BodyTight"]),
            Paragraph(f"<b>Evidence in this project.</b> {evidence}", styles["BodyTight"]),
            Paragraph(f"<b>If ignored.</b> {wrong}", styles["BodyTight"]),
            Paragraph(f"<b>Safe practice.</b> {safe}", styles["Callout"]),
        ]
    )


story.append(
    risk_block(
        1,
        "Normalized weather scales",
        "Fields <b>temp</b>, <b>atemp</b>, <b>hum</b>, and <b>windspeed</b> are scaled (often near 0–1), "
        "not everyday °C / % / mph.",
        "UCI temp = (t − (−8)) / (39 − (−8)). In day.csv, temp is about <b>0.06 to 0.86</b>. "
        "Humidity ÷ 100; windspeed ÷ 67.",
        "Stakeholders may read “0.5” as 0.5°C. Axis labels and thresholds become wrong.",
        "Label as normalized, or denormalize for communication. Within-dataset comparisons remain valid.",
    )
)
story.append(
    risk_block(
        2,
        "No station inventory (city-wide aggregate only)",
        "Each row is system-wide Capital Bikeshare demand for D.C.—no stations, docks, or routes.",
        "Outcomes are casual, registered, and cnt only.",
        "You cannot prove “Station X was empty.” Peak cnt ≠ dock shortage.",
        "Keep recommendations at system / time-of-day / calendar level.",
    )
)
story.append(
    risk_block(
        3,
        "Association ≠ causation",
        "Weather and demand can move together without proving weather caused the change.",
        "weathersit 1–4; worse weather often co-occurs with colder seasons and day-type patterns.",
        "“Rain causes fewer rentals” overstates evidence.",
        "Say “associated with.” Avoid causal claims without a causal design.",
    )
)
story.append(
    risk_block(
        4,
        "Possible missing hours in hour.csv",
        "Some hours are missing as entire rows (not just blank cells).",
        "731 days × 24 = 17,544 expected; hour.csv has <b>17,379</b> rows (~165 missing).",
        "Peak-hour ranks/averages can be biased if gaps are uneven.",
        "Use day.csv for daily totals; note incomplete hourly coverage for Q7–Q8.",
    )
)

story.append(PageBreak())
story.append(Paragraph("A5 continued", styles["H1"]))

story.append(
    risk_block(
        5,
        "Double-counting across day.csv and hour.csv",
        "Daily file aggregates the same rentals as the hourly file.",
        "sum(cnt) day = sum(cnt) hour = <b>3,292,679</b>. Adding both ≈ doubles the total.",
        "KPIs and dashboards inflate; tools disagree.",
        "One file per total. Daily for calendar/weather; hourly for time-of-day.",
    )
)
story.append(
    risk_block(
        6,
        "Integer-coded categories",
        "season, weekday, yr look numeric but are category codes.",
        "season 1–4; yr 0/1; weekday 0–6 (Sun–Sat here).",
        "mean(season) is meaningless; wrong labels confuse stakeholders.",
        "Group and map labels; do not average codes as real measures.",
    )
)
story.append(
    risk_block(
        7,
        "Working-day definition mixes weekends and holidays",
        "workingday=1 only if neither weekend nor holiday; workingday=0 mixes both.",
        "day.csv: 500 working days; 231 non-working (~21 holidays + ~210 weekend-like).",
        "“Weekend” filters on workingday=0 include holidays.",
        "For Q4, build Working / Weekend / Holiday explicitly.",
    )
)
story.append(
    risk_block(
        8,
        "Short time span (2011–2012 only)",
        "Only two calendar years; one YoY comparison.",
        "2011-01-01 to 2012-12-31.",
        "Over-generalizing to later years or other cities overreaches.",
        "Treat YoY as a historical snapshot; state the limit in Q9/Q12.",
    )
)

story.append(Paragraph("A5 quick memory table", styles["H2"]))
mem = [
    [
        Paragraph("<b>#</b>", styles["TableHead"]),
        Paragraph("<b>Risk</b>", styles["TableHead"]),
        Paragraph("<b>One-line fix</b>", styles["TableHead"]),
    ],
    [
        Paragraph("1", styles["TableCell"]),
        Paragraph("Normalized weather", styles["TableCell"]),
        Paragraph("Label or denormalize", styles["TableCell"]),
    ],
    [
        Paragraph("2", styles["TableCell"]),
        Paragraph("No stations", styles["TableCell"]),
        Paragraph("System-level advice only", styles["TableCell"]),
    ],
    [
        Paragraph("3", styles["TableCell"]),
        Paragraph("Not causation", styles["TableCell"]),
        Paragraph("Say “associated with”", styles["TableCell"]),
    ],
    [
        Paragraph("4", styles["TableCell"]),
        Paragraph("Missing hours", styles["TableCell"]),
        Paragraph("Daily totals from day.csv", styles["TableCell"]),
    ],
    [
        Paragraph("5", styles["TableCell"]),
        Paragraph("Double-count", styles["TableCell"]),
        Paragraph("Never add both files", styles["TableCell"]),
    ],
    [
        Paragraph("6", styles["TableCell"]),
        Paragraph("Coded categories", styles["TableCell"]),
        Paragraph("Map labels; don’t average codes", styles["TableCell"]),
    ],
    [
        Paragraph("7", styles["TableCell"]),
        Paragraph("workingday=0 mix", styles["TableCell"]),
        Paragraph("Split weekend vs holiday", styles["TableCell"]),
    ],
    [
        Paragraph("8", styles["TableCell"]),
        Paragraph("Only 2011–2012", styles["TableCell"]),
        Paragraph("Limit generalization", styles["TableCell"]),
    ],
]
mt = Table(mem, colWidths=[0.4 * inch, 1.6 * inch, 4.2 * inch])
mt.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
    )
)
story.append(mt)
story.append(PageBreak())

# ---- A6 ----
story.append(Paragraph("A6. Problem definition", styles["H1"]))
story.append(
    Paragraph(
        "A6 turns the dataset into a clear project brief: what business question you answer, "
        "how you analyze it, and what success looks like—while respecting A5 limits and answering A4.",
        styles["Body"],
    )
)

story.append(Paragraph("1. Business problem", styles["H2"]))
story.append(
    Paragraph(
        "<b>Explain bike rental demand over time and across weather, season, and calendar conditions</b> "
        "so a city mobility operator can plan staffing and bicycle availability more effectively.",
        styles["Body"],
    )
)
story.append(Paragraph("Operators care about three practical questions:", styles["BodyTight"]))
story.append(
    Paragraph(
        "• <b>When</b> is demand highest and lowest? (hour, weekday, month, season, year)",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>How</b> do weather and calendar conditions relate to usage?",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• <b>What</b> does that imply for operations? (staffing windows, fleet readiness—not station claims)",
        styles["BulletBody"],
    )
)

story.append(Paragraph("Role framing", styles["H3"]))
story.append(
    Paragraph(
        "Junior analyst team for a city mobility operator. Analysis is <b>descriptive and associative</b> only—"
        "not causal weather effects or station-level shortages (A5 risks 2 and 3).",
        styles["Body"],
    )
)

story.append(Paragraph("2. Analytical approach", styles["H2"]))
approach = [
    [
        Paragraph("<b>Tool</b>", styles["TableHead"]),
        Paragraph("<b>Role in the project</b>", styles["TableHead"]),
    ],
    [
        Paragraph("Python / Pandas / NumPy", styles["TableCell"]),
        Paragraph("Load, validate, clean, EDA, visuals, findings (Part B)", styles["TableCell"]),
    ],
    [
        Paragraph("SQL", styles["TableCell"]),
        Paragraph("Schema + queries for the same A4 questions (Part C)", styles["TableCell"]),
    ],
    [
        Paragraph("Power BI", styles["TableCell"]),
        Paragraph("Operator dashboard: KPIs, trends, slicers (Part D)", styles["TableCell"]),
    ],
    [
        Paragraph("Streamlit", styles["TableCell"]),
        Paragraph("Web app on the same cleaned data (Part E)", styles["TableCell"]),
    ],
]
at = Table(approach, colWidths=[1.7 * inch, 4.5 * inch])
at.setStyle(
    TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
    )
)
story.append(at)
story.append(Spacer(1, 8))
story.append(
    Paragraph(
        "<b>Grain rule:</b> calendar/weather/season → <b>day.csv</b>; time-of-day → <b>hour.csv</b>. "
        "Never add both files for the same period.",
        styles["Callout"],
    )
)

story.append(Paragraph("3. How A6 uses A4", styles["H2"]))
story.append(
    Paragraph(
        "The business problem is answered by completing Q1–Q12. A6 is the “why”; A4 is the “what to measure.”",
        styles["BodyTight"],
    )
)
story.append(Paragraph("• Volume &amp; mix → Q1, Q11", styles["BulletBody"]))
story.append(Paragraph("• Calendar → Q2, Q3, Q4, Q9", styles["BulletBody"]))
story.append(Paragraph("• Weather → Q5, Q6", styles["BulletBody"]))
story.append(Paragraph("• Time-of-day → Q7, Q8", styles["BulletBody"]))
story.append(Paragraph("• Extremes &amp; recommendations → Q10, Q12", styles["BulletBody"]))

story.append(Paragraph("4. Success criteria", styles["H2"]))
story.append(
    Paragraph(
        "• Answer all twelve A4 questions with documented cleaning and reproducible totals.",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• Keep Python, SQL, Power BI, and Streamlit aligned on cnt, grain, workingday, and season labels.",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• Clear visuals/dashboards/apps with insight statements.",
        styles["BulletBody"],
    )
)
story.append(
    Paragraph(
        "• Recommendations respect A5 (no false causation, no station inventory claims, no over-generalization).",
        styles["BulletBody"],
    )
)

story.append(Paragraph("5. What comes next", styles["H2"]))
story.append(
    Paragraph(
        "<b>Part B:</b> load, validate, clean, and explore raw files while preserving originals in "
        "<b>data/raw</b>. Cleaning must not break the grain rule or category encodings.",
        styles["Body"],
    )
)

story.append(
    KeepTogether(
        [
            Paragraph("Short exam-style answers", styles["H2"]),
            Paragraph(
                "<b>A4:</b> Twelve questions covering volume/mix, calendar, weather, hourly profiles, "
                "YoY change, high-demand conditions, and operational recommendations—answered at the "
                "correct grain (daily vs hourly).",
                styles["BodyTight"],
            ),
            Paragraph(
                "<b>A5:</b> Main risks are normalized weather, city-wide grain, association vs causation, "
                "missing hours, double-counting files, coded categories, workingday mixing weekends/holidays, "
                "and a two-year window only.",
                styles["BodyTight"],
            ),
            Paragraph(
                "<b>A6:</b> Explain demand over time and weather/calendar conditions to support staffing and "
                "bike availability, using consistent descriptive analysis across tools and respecting A5 limits.",
                styles["BodyTight"],
            ),
            Spacer(1, 6),
            HRFlowable(width="100%", thickness=1, color=LINE, spaceBefore=2, spaceAfter=6),
            Paragraph(
                "Sources: notebooks/Project_Analysis.ipynb (A4–A6); report/md/Part_A_Dataset_Understanding.md. "
                "Local CSV checks: 731 days; 17,379 hours; cnt sum 3,292,679.",
                styles["CoverMeta"],
            ),
        ]
    )
)


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(
        PAGE_W / 2, 12 * mm, f"Group 02 | A4–A6 Study Guide | Page {doc.page}"
    )
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, 16 * mm, PAGE_W - MARGIN, 16 * mm)
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(out),
    pagesize=A4,
    leftMargin=MARGIN,
    rightMargin=MARGIN,
    topMargin=0.65 * inch,
    bottomMargin=0.7 * inch,
    title="A4 A5 A6 Study Guide – Bike Sharing Demand Analytics",
    author="Group 02 — Toqir Dar, Abdullah Amjad, Essam Bhatti, Huzaifa Muzammil",
)
doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
print("Wrote", out)
