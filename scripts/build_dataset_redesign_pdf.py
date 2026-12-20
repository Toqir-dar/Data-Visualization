"""PDF: redesigned dataset with locations and renter IDs."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor, black
from reportlab.lib.units import inch, mm
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY

report_dir = Path(__file__).resolve().parents[1] / "report"
out = report_dir / "pdf" / "Dataset_Redesign_Locations_RenterIDs.pdf"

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
styles.add(ParagraphStyle(name="CoverTitle", fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=NAVY, alignment=TA_CENTER, spaceAfter=6))
styles.add(ParagraphStyle(name="CoverSub", fontName="Helvetica", fontSize=11, leading=14, textColor=TEAL, alignment=TA_CENTER, spaceAfter=4))
styles.add(ParagraphStyle(name="CoverMeta", fontName="Helvetica", fontSize=9, leading=12, textColor=GRAY, alignment=TA_CENTER, spaceAfter=2))
styles.add(ParagraphStyle(name="H1", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=4, spaceAfter=8))
styles.add(ParagraphStyle(name="H2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=TEAL, spaceBefore=9, spaceAfter=5))
styles.add(ParagraphStyle(name="Body", fontName="Helvetica", fontSize=9, leading=12, textColor=black, alignment=TA_JUSTIFY, spaceAfter=5))
styles.add(ParagraphStyle(name="BodyTight", fontName="Helvetica", fontSize=8.5, leading=11, textColor=black, alignment=TA_JUSTIFY, spaceAfter=3))
styles.add(ParagraphStyle(name="BulletBody", fontName="Helvetica", fontSize=8.5, leading=11, textColor=black, leftIndent=10, spaceAfter=2))
styles.add(ParagraphStyle(name="Callout", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=NAVY, leftIndent=6, rightIndent=6, spaceBefore=3, spaceAfter=6))
styles.add(ParagraphStyle(name="Warn", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=ACCENT, leftIndent=6, rightIndent=6, spaceBefore=3, spaceAfter=6))
styles.add(ParagraphStyle(name="TableCell", fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=black))
styles.add(ParagraphStyle(name="TableHead", fontName="Helvetica-Bold", fontSize=7.5, leading=9.5, textColor=HexColor("#FFFFFF")))


def ts(header=NAVY):
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SOFT, LIGHT]),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ])


story = []
story.append(Spacer(1, 24))
story.append(Paragraph("Dataset Redesign: Locations &amp; Renter IDs", styles["CoverTitle"]))
story.append(Paragraph("Group 02 | Supervisor-driven enhancement for richer analytics", styles["CoverSub"]))
story.append(HRFlowable(width="80%", thickness=1.5, color=TEAL, spaceBefore=4, spaceAfter=8, hAlign="CENTER"))
story.append(Paragraph("Toqir Dar 2024-DS-34 · Abdullah Amjad 2024-DS-55 · Essam Bhatti 2024-DS-10 · Huzaifa Muzammil 2024-DS-47", styles["CoverMeta"]))
story.append(Spacer(1, 10))
story.append(Paragraph(
    "This document explains how we redesigned the bike-sharing data from city-wide aggregates "
    "into a trip-level model with <b>ride_id</b>, <b>renter_id</b>, and <b>station locations</b> "
    "(lat/lng + zones), so Parts B–E can support station, OD, duration, and renter analytics.",
    styles["Body"],
))

story.append(Paragraph("1. Why redesign?", styles["H1"]))
story.append(Paragraph(
    "Original UCI files (`day.csv`, `hour.csv`) only store <b>counts per day/hour for the whole city</b>. "
    "Supervisor feedback: enhance the dataset (e.g. ride IDs and locations) to unlock operational analytics.",
    styles["Body"],
))
before = [
    [Paragraph("<b>Before (raw)</b>", styles["TableHead"]), Paragraph("<b>After (enhanced)</b>", styles["TableHead"])],
    [Paragraph("1 row = city-day or city-hour", styles["TableCell"]), Paragraph("1 row = one ride (trip)", styles["TableCell"])],
    [Paragraph("No station / no map coords", styles["TableCell"]), Paragraph("start/end station_id + lat/lng + zone", styles["TableCell"])],
    [Paragraph("Only casual/registered totals", styles["TableCell"]), Paragraph("renter_id per trip + member_type", styles["TableCell"])],
    [Paragraph("No trip duration", styles["TableCell"]), Paragraph("started_at, ended_at, duration_min", styles["TableCell"])],
    [Paragraph("No bike asset tracking", styles["TableCell"]), Paragraph("bike_id on each ride", styles["TableCell"])],
]
story.append(Table(before, colWidths=[3.0 * inch, 3.0 * inch]))
story[-1].setStyle(ts())

story.append(Paragraph("2. What we built", styles["H1"]))
story.append(Paragraph("Raw data is unchanged in <b>data/raw/</b>. New files are in <b>data/enhanced/</b>.", styles["BodyTight"]))
built = [
    [Paragraph("<b>File</b>", styles["TableHead"]), Paragraph("<b>Rows (approx.)</b>", styles["TableHead"]), Paragraph("<b>Purpose</b>", styles["TableHead"])],
    [Paragraph("stations.csv", styles["TableCell"]), Paragraph("36", styles["TableCell"]), Paragraph("Location master: id, name, lat/lng, capacity, zone", styles["TableCell"])],
    [Paragraph("renters.csv", styles["TableCell"]), Paragraph("20,000", styles["TableCell"]), Paragraph("Renter master: renter_id, member_type, home_zone", styles["TableCell"])],
    [Paragraph("trips.csv", styles["TableCell"]), Paragraph("~99,550", styles["TableCell"]), Paragraph("Ride fact table with locations + renter/bike IDs", styles["TableCell"])],
    [Paragraph("station_hour_summary.csv", styles["TableCell"]), Paragraph("rollup", styles["TableCell"]), Paragraph("Dashboard-ready station × hour demand", styles["TableCell"])],
]
story.append(Table(built, colWidths=[1.8 * inch, 1.2 * inch, 3.0 * inch]))
story[-1].setStyle(ts(TEAL))
story.append(Paragraph(
    "<b>Honesty:</b> trips are SYNTHETIC, sampled from hour.csv demand patterns for course analytics. "
    "Flag on every trip: data_source = synthetic_enhanced_from_hour_csv. Not official trip-history exports.",
    styles["Warn"],
))

story.append(Paragraph("3. Schema (keys for SQL / Power BI)", styles["H1"]))
story.append(Paragraph("stations 1 — * trips * — 1 renters · trips also carry bike_id and weather/calendar attributes.", styles["BodyTight"]))
keys = [
    [Paragraph("<b>Table</b>", styles["TableHead"]), Paragraph("<b>Primary key</b>", styles["TableHead"]), Paragraph("<b>Foreign / links</b>", styles["TableHead"])],
    [Paragraph("stations", styles["TableCell"]), Paragraph("station_id", styles["TableCell"]), Paragraph("← trips.start_station_id / end_station_id", styles["TableCell"])],
    [Paragraph("renters", styles["TableCell"]), Paragraph("renter_id", styles["TableCell"]), Paragraph("← trips.renter_id", styles["TableCell"])],
    [Paragraph("trips", styles["TableCell"]), Paragraph("ride_id", styles["TableCell"]), Paragraph("renter_id, start/end station_id, bike_id", styles["TableCell"])],
]
story.append(Table(keys, colWidths=[1.3 * inch, 1.5 * inch, 3.2 * inch]))
story[-1].setStyle(ts())

story.append(PageBreak())
story.append(Paragraph("4. Important new columns", styles["H1"]))
cols = [
    [Paragraph("<b>Column</b>", styles["TableHead"]), Paragraph("<b>Enables</b>", styles["TableHead"])],
    [Paragraph("ride_id", styles["TableCell"]), Paragraph("True trip grain; join/audit without double-counting people", styles["TableCell"])],
    [Paragraph("renter_id", styles["TableCell"]), Paragraph("Repeat riders, trips per person, member behaviour", styles["TableCell"])],
    [Paragraph("bike_id", styles["TableCell"]), Paragraph("Fleet utilization / maintenance-style views", styles["TableCell"])],
    [Paragraph("start_station_id / end_station_id", styles["TableCell"]), Paragraph("Hotspots, empty-dock hypotheses, station rankings", styles["TableCell"])],
    [Paragraph("start/end latitude &amp; longitude", styles["TableCell"]), Paragraph("Maps, spatial clusters, catchment visuals", styles["TableCell"])],
    [Paragraph("start_zone / end_zone", styles["TableCell"]), Paragraph("OD matrices (e.g. Northwest → Downtown)", styles["TableCell"])],
    [Paragraph("started_at / ended_at / duration_min", styles["TableCell"]), Paragraph("Duration distributions; short commute vs long leisure", styles["TableCell"])],
    [Paragraph("member_type on trip", styles["TableCell"]), Paragraph("Casual vs registered at ride level (not only daily totals)", styles["TableCell"])],
]
story.append(Table(cols, colWidths=[2.2 * inch, 3.8 * inch]))
story[-1].setStyle(ts())

story.append(Paragraph("5. New analytics unlocked", styles["H1"]))
for b in [
    "Top start and end stations / zones",
    "Origin–destination (OD) flow tables and charts",
    "Trip duration by hour, weather, and member type",
    "Repeat-renter analysis with renter_id",
    "Bike utilization with bike_id",
    "Station-hour demand for staffing / rebalancing stories",
    "Map visuals using latitude / longitude",
    "Proper SQL PK/FK model for Part C",
]:
    story.append(Paragraph(f"• {b}", styles["BulletBody"]))

story.append(Paragraph("6. How generation works (short)", styles["H1"]))
story.append(Paragraph(
    "Generator: scripts/generate_enhanced_dataset.py. "
    "It reads hour.csv, keeps the casual/registered mix per hour, samples ~100k rides across 2011–2012, "
    "assigns renter_id from the renter pool, picks start stations with commute/leisure bias, "
    "picks a different end station, and draws a realistic duration.",
    styles["Body"],
))
story.append(Paragraph("Regenerate: py -3 scripts/generate_enhanced_dataset.py", styles["Callout"]))

story.append(Paragraph("7. How to use in later parts", styles["H1"]))
use = [
    [Paragraph("<b>Part</b>", styles["TableHead"]), Paragraph("<b>Use enhanced data for…</b>", styles["TableHead"])],
    [Paragraph("B", styles["TableCell"]), Paragraph("EDA: station charts, OD, duration, maps; still answer aggregate Qs on raw files", styles["TableCell"])],
    [Paragraph("C", styles["TableCell"]), Paragraph("SQL schema stations/renters/trips with keys and JOINs", styles["TableCell"])],
    [Paragraph("D", styles["TableCell"]), Paragraph("Power BI pages for stations, zones, duration KPIs, map visuals", styles["TableCell"])],
    [Paragraph("E", styles["TableCell"]), Paragraph("Streamlit filters by station/zone/renter type; show data_source note", styles["TableCell"])],
]
story.append(Table(use, colWidths=[0.7 * inch, 5.3 * inch]))
story[-1].setStyle(ts(TEAL))

story.append(Spacer(1, 8))
story.append(HRFlowable(width="100%", thickness=1, color=LINE, spaceBefore=4, spaceAfter=6))
story.append(Paragraph(
    "See also: data/enhanced/README.md and report/md/Dataset_Redesign_Enhanced.md. "
    "Official raw citation remains Fanaee-T (2013) UCI Bike Sharing Dataset.",
    styles["CoverMeta"],
))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(PAGE_W / 2, 11 * mm, f"Group 02 | Dataset Redesign | Page {doc.page}")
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
    title="Dataset Redesign — Locations and Renter IDs",
    author="Group 02",
)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Wrote", out)
