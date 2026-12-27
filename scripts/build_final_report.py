"""Final project report covering all parts, in PDF and Word.

Figures quoted from Parts B and C are calculated from data/processed and compared with sql/results before the report is written.
Those from Part D are calculated from data/enhanced.
"""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from build_powerbi_project import MEASURES, load
from report_tools import Report

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report/figures"
SEASONS = ["Winter", "Spring", "Summer", "Fall"]
report = Report("Final Project Report")
p, bullets, steps, table, need = report.p, report.bullets, report.steps, report.table, report.need


def sql(name):
    return pd.read_csv(ROOT / f"sql/results/{name}.csv")


def query(name):
    """One named query from the SQL file, without its comments."""
    text = (ROOT / "sql/Analytics_Queries.sql").read_text(encoding="utf-8")
    block = re.search(rf"-- result: {name}\n(.*?;)", text, re.S).group(1)
    return "\n".join(line for line in block.split("\n") if not line.startswith("--"))


def chart(name, caption, share=0.82):
    """A Part B chart without its own title line, whose number would clash with the figure numbers here."""
    img = Image.open(FIG / f"{name}.png").convert("RGB")
    blank = (np.asarray(img.convert("L")) > 250).all(axis=1)
    top = int(np.argmin(blank))  # first row with ink: the title
    top += int(np.argmax(blank[top:]))  # first empty row below it
    buffer = io.BytesIO()
    img.crop((0, top, *img.size)).save(buffer, "PNG")
    report.figure(buffer.getvalue(), caption, share)


# ---------- figures used in the text ----------
day = pd.read_csv(ROOT / "data/processed/day_clean.csv")
hour = pd.read_csv(ROOT / "data/processed/hour_clean.csv")
total, casual, registered = day.cnt.sum(), day.casual.sum(), day.registered.sum()
season = day.groupby("season_label").cnt.mean()
month = day.groupby("mnth").cnt.agg(["sum", "mean"])
weekday = day.groupby("weekday_label").cnt.mean().sort_values(ascending=False)
kind = day.groupby("day_type").cnt.agg(["mean", "median", "size"])
weather = day.groupby("weathersit").cnt.agg(["mean", "size"])
band = day.groupby("temp_band").cnt.agg(["mean", "size"])
year = day.groupby("year")[["casual", "registered", "cnt"]].sum()
growth = year.loc[2012] / year.loc[2011] - 1
added = year.loc[2012] - year.loc[2011]
by_hour = hour.groupby("hr").cnt.mean()
work, off = (hour[hour.workingday == k].groupby("hr").cnt.mean() for k in (1, 0))
worked = hour[hour.workingday == 1]
commute = worked[worked.hr.isin([8, 17, 18])].cnt.sum() / worked.cnt.sum()
casual_off = day[day.workingday == 0].casual.sum() / casual
midday = work.loc[10:15].mean() / work[17]
mix = day.groupby("season_label")[["casual", "registered", "cnt"]].sum()
p90 = day.cnt.quantile(0.9)
high = day[day.cnt >= p90]
low_cut, high_cut = day.cnt.quantile([1 / 3, 2 / 3])
top_third = (day.cnt > high_cut).groupby(day.season_label).mean()
wet = weather["mean"][3] / weather["mean"][1] - 1
winter = day[day.season_label == "Winter"].groupby("year").cnt.mean()

# the same numbers must come out of the SQL database
q1, q9, q10 = sql("q01_rentals").iloc[0], sql("q09_growth"), sql("q10_high_demand")
assert (q1.rentals, q1.casual, q1.registered) == (total, casual, registered)
assert np.allclose(sql("q02_season").set_index("season_label").mean_daily, season[SEASONS], atol=0.006)
assert np.allclose(sql("q02_month").set_index("mnth").mean_daily, month["mean"], atol=0.006)
assert np.allclose(sql("q03_weekdays").mean_daily, weekday, atol=0.006)
assert np.allclose(sql("q04_day_types").set_index("day_type").mean_daily.sort_index(), kind["mean"], atol=0.006)
assert np.allclose(sql("q05_weather").mean_daily[:3], weather["mean"], atol=0.006)
assert np.allclose(sql("q06_temperature_bands").set_index("temp_band").mean_daily.sort_index(), band["mean"], atol=0.006)
assert np.allclose(sql("q07_hours").set_index("hr").mean_hourly.sort_index(), by_hour, atol=0.006)
assert np.allclose(sql("q08_hour_profile")[["working_mean", "nonworking_mean"]], np.c_[work, off], atol=0.006)
assert np.isclose(q9.total_growth_pct[1], 100 * growth.cnt, atol=0.006)
assert q10.p90[0] == p90 and q10[q10.dimension == "season"].high_days.sum() == len(high)

trips, stations, renters, days = load()  # Part D
e_year = days.groupby("year").cnt.sum()
e_season = days.groupby("season").cnt.mean()
e_work = trips[trips.workingday == 1]
e_casual = trips.member_type == "casual"
e_median = trips.groupby("member_type").duration_min.median()
early = (trips.year < trips.renter_id.map(renters.set_index("renter_id").signup_year)).sum()

# ---------- cover and summary ----------
report.cover("Bike Sharing Demand & Mobility Analytics", "Final project report", "Group 02 · Data Visualization, Assignment 02",
             "Toqir Dar 2024-DS-34 · Abdullah Amjad 2024-DS-55 · Essam Bhatti 2024-DS-10 · Huzaifa Muzammil 2024-DS-47")
p("Summary", "h1")
p(f"We studied two years of bike rentals in Washington, D.C. (2011 and 2012) to show a bike operator when demand is highest and how to plan for it. The data holds {total:,} rentals. We cleaned it in Python, stored and queried it in SQL, and built an interactive Power BI dashboard and a Streamlit web application.")
bullets(f"<b>Demand is growing.</b> Rentals rose {growth.cnt:.1%} from 2011 to 2012. Registered riders brought {added.registered / added.cnt:.0%} of the increase.",
        f"<b>Season matters most in the calendar.</b> An average summer day has {season['Summer']:,.0f} rentals, against {season['Winter']:,.0f} in winter. Weekdays differ much less.",
        f"<b>Commuters set the daily pattern.</b> On working days, 08:00, 17:00 and 18:00 carry {commute:.0%} of rentals.",
        f"<b>Casual riders are different.</b> They ride mostly in the afternoon, and {casual_off:.0%} of their rentals fall on weekends and holidays.",
        f"<b>Wet days are quiet.</b> Days with light rain or snow average {-wet:.0%} fewer rentals than clear days.")
p("<b>Main advice:</b> stage bikes and staff before the two commuter peaks, plan more capacity for summer, and do maintenance in winter and on wet days. Section 9 gives the full list.")

# ---------- scenario ----------
p("1. Scenario and objective", "h1")
p("A city mobility operator runs a public bike-sharing service. Its operations team wants to know when bikes are in greatest demand, how weather and calendar conditions relate to use, and how to plan staff and bikes better. We worked as its junior data analyst team.")
p("The objective was to turn the raw rental records into a reliable analysis and explain what it means for the operator. Part A sets out twelve questions. Section 6 answers the first eleven, and section 9 answers the last one, on recommendations.")
table(["Part", "What we did", "Status"], [
    ["A. Dataset understanding", "Context, data dictionary, questions and risks", "Done"],
    ["B. Python, NumPy and Pandas", "Validation, cleaning, 25 charts and findings", "Done"],
    ["C. SQL", "SQLite database, checks and queries for every question", "Done"],
    ["D. Power BI", "15-page interactive dashboard", "Done"],
    ["E. Streamlit", "Seven-page web application", "Done"]], [2.2, 3.6, 1.5])

# ---------- dataset ----------
p("2. Dataset (Part A)", "h1")
p("We used the Bike Sharing Dataset from the UCI Machine Learning Repository [1]. It records Capital Bikeshare rentals from 1 January 2011 to 31 December 2012. Our copy is dated 4 December 2026. The original files are kept unchanged in data/raw.")
table(["File", "One row is", "Rows", "Used for"], [
    ["day.csv", "One day for the whole city", f"{len(day)}", "Totals, calendar, season and weather"],
    ["hour.csv", "One hour for the whole city", f"{len(hour):,}", "Time of day"]], [1.2, 2.2, 0.9, 3])
p("Both files describe the same rentals, so we never add them together. Each row has the number of casual, registered and total rentals, with calendar and weather fields. A rental is a ride, not a person. Appendix A describes every field.")
need(2.8)
p("Risks we identified", "h2")
table(["Risk", "Effect on results", "What we did"], [
    ["Weather values are scaled from 0 to 1", "They could be read as real units", "Converted them to °C and % with the published formulas"],
    ["Codes such as season look like numbers", "Averaging them has no meaning", "Replaced them with labels"],
    ["Two files cover the same rentals", "Adding them counts rentals twice", "Used one file for each question"],
    ["Some hours are missing", "Hourly averages could be biased", "Averaged only the recorded hours and reported the gaps"],
    ["Weekends and holidays are both non-working days", "They could be mixed up", "Built separate Working, Weekend and Holiday types"],
    ["Weather and demand change together", "Weather could be called a cause", "Reported associations only"],
    ["No stations or bike counts", "Shortages cannot be measured", "Made no claims about shortages"],
    ["Only two years", "One growth figure is not a trend", "Made no forecast"]], [2.3, 2.2, 2.8])
need(2)
p("The enhanced dataset", "h2")
p("The UCI files have no stations, trips or riders. Following our supervisor's advice, we made an enhanced dataset at trip level. Our script simulated it from the hourly file, so it keeps the real pattern by date, hour, user type and weather.")
table(["Table", "Rows", "Contents"], [
    ["trips.csv", f"{len(trips):,}", "One row per rental: start and end station, times, ride length, renter, bike, calendar and weather"],
    ["stations.csv", str(len(stations)), "Name, position, zone and number of docks"],
    ["renters.csv", f"{len(renters):,}", "User type, home zone and signup year"]], [1.3, 0.9, 5])
p("It is a sample of about 3% of the real volume, and its trips are not real records. Section 6 therefore uses only the UCI files. The Power BI dashboard uses the enhanced dataset, and so does one page of the web application.")

# ---------- methods ----------
p("3. Methods", "h1")
steps("<b>Understand.</b> We read the UCI documentation, wrote the data dictionary and fixed the twelve questions.",
      "<b>Prepare.</b> In a Jupyter notebook, we checked, cleaned and labelled the data with reusable Python functions.",
      "<b>Explore.</b> We used NumPy and Pandas to answer the questions, and Matplotlib and Seaborn to draw 25 charts.",
      "<b>Store and query.</b> We loaded the cleaned data into SQLite and answered the questions again in SQL.",
      "<b>Present.</b> We built the Power BI dashboard on the enhanced dataset, and a Streamlit application on the cleaned UCI files and the enhanced dataset.",
      "<b>Check.</b> We compared SQL, Power BI and Streamlit results with Pandas.")
need(2.4)
p("Definitions used in every part", "h2")
table(["Term", "Definition"], [
    ["Total rentals", "Casual plus registered rentals"],
    ["Average rentals per day", "Total rentals divided by the number of days in the group"],
    ["Working day", "A day that is not a weekend or a holiday"],
    ["Holiday", "A public holiday in the dataset. It is counted as a holiday even if it falls on a weekend"],
    ["Growth", "Change in total rentals from 2011 to 2012, as a share of 2011"],
    ["Season", "The season code given in the dataset, with the labels in Appendix A"]], [1.8, 5.4])

# ---------- cleaning ----------
need(3)
p("4. Data preparation (Part B)", "h1")
p("Checks", "h2")
hum0 = (day.hum == 0).sum(), (hour.hum == 0).sum()
table(["Check", "Daily file", "Hourly file"], [
    ["Missing cells", "0", "0"], ["Duplicate rows", "0", "0"], ["Invalid codes or out-of-range values", "0", "0"], ["Casual + registered differs from total", "0", "0"],
    ["Humidity of 0%, which is not realistic", f"{hum0[0]} day", f"{hum0[1]} hours"], ["Missing hours", "Not applicable", "165 hours on 76 dates"]], [3.6, 1.8, 1.8])
need(2.8)
p("Cleaning rules", "h2")
steps("Keep the raw files unchanged and save results in data/processed.", "Convert the date text to real dates.", "Add readable labels for season, weekday, year and weather.",
      "Create one day type: Holiday first, then Working or Weekend.", "Convert temperature, humidity and wind speed from their 0 to 1 scale.",
      "Add useful fields: user shares, temperature bands and parts of the day.", "Remove a row only if a count is negative or the total does not add up. No row met this rule.",
      "Do not fill missing hours with zero. Leave the 0% humidity day out of the humidity chart.")
need(2)
p("Before and after cleaning", "h2")
table(["Measure", "Before", "After"], [["Daily rows", "731", f"{len(day)}"], ["Hourly rows", "17,379", f"{len(hour):,}"], ["Total rentals in each file", "3,292,679", f"{total:,}"]], [3.6, 1.8, 1.8])
p("Nothing was lost, because the source files were already consistent. Cleaning added labels and fields but did not change any count.")
need(2.6)
p("NumPy and Pandas", "h2")
p("We converted daily rentals, temperature, casual and registered counts to NumPy arrays and removed any non-finite values before calculating.")
table(["Daily measure", "Mean", "Median", "Minimum", "Maximum", "Standard deviation"], [
    [name, *(f"{f(day[c].to_numpy()):,.{d}f}" for f in (np.mean, np.median, np.min, np.max, lambda v: np.std(v, ddof=1)))] for name, c, d in (("Total rentals", "cnt", 0), ("Temperature (°C)", "temp_c", 1))], [1.7, 1, 1, 1, 1, 1.5])
p("The registered share and the standard score of each day were calculated on whole arrays at once. This is shorter and faster than a Python loop. In Pandas, we used filtering, sorting, groupby, value_counts, pivot tables and merges with lookup tables.")

# ---------- SQL ----------
need(3.5)
p("5. SQL database (Part C)", "h1")
p("We used SQLite. Calendar and weather details are stored once and linked to the daily and hourly tables, which avoids repeating them. The enhanced dataset is kept in its own three tables.")
table(["Table", "Rows", "Primary key", "Foreign keys"], [
    ["calendar", "731", "dteday", "None"], ["weather", "4", "weathersit", "None"], ["daily", "731", "instant", "calendar, weather"], ["hourly", "17,379", "instant", "calendar, weather"],
    ["stations", "36", "station_id", "None"], ["renters", "20,000", "renter_id", "None"], ["trips", "99,552", "ride_id", "renters; stations (start and end)"]], [1.3, 1, 1.5, 3.4])
p("<b>Loading.</b> The script run_part_c.py creates the tables, loads the cleaned CSV files with foreign keys switched on, runs every query and compares the results with Pandas. The rebuild stops if anything differs.")
p(f"<b>Checks.</b> The row counts match. Both files give {casual:,} casual and {registered:,} registered rentals, or {total:,} in total. Daily and hourly totals agree on all 731 dates.")
p("<b>Queries.</b> The SQL file answers all the questions. It uses WHERE, ORDER BY, GROUP BY and HAVING, the main aggregate functions, joins, subqueries and window functions. Two examples follow.")
report.code("<b>Join.</b> Rentals by season, joining daily counts to the calendar (Q2).", query("q02_season"))
report.code("<b>Subquery with HAVING.</b> The three busiest hours for each type of day (Q12). Hours with fewer than 100 records are left out.", query("q12_staffing"))

# ---------- analysis ----------
report.word_break()
need(6)
p("6. Analysis and findings", "h1")
p("These answers use the original UCI files. Python and SQL give the same results. In the charts, “cnt” means total rentals.")
p("Q1. How many rentals are there, and who makes them?", "h2")
p(f"There are {total:,} rentals. Registered riders made {registered:,} ({registered / total:.1%}) and casual riders {casual:,} ({casual / total:.1%}). An average day has {day.cnt.mean():,.0f} rentals.")
p("Q2. How does demand vary by month and season?", "h2")
p(f"Summer has the highest daily average ({season['Summer']:,.0f}), followed by spring ({season['Spring']:,.0f}), fall ({season['Fall']:,.0f}) and winter ({season['Winter']:,.0f}). August has the largest total ({month['sum'][8]:,}), but June has the highest daily average ({month['mean'][6]:,.0f}). The daily average is the better guide for staffing.")
chart("fig02_monthly_trend", "Average daily rentals by month. Every month of 2012 is above the same month of 2011.")
need(1.5)
p("Q3. Which weekdays are highest and lowest?", "h2")
p(f"Friday is highest ({weekday['Fri']:,.0f} a day) and Sunday lowest ({weekday['Sun']:,.0f}). The gap is only {weekday['Fri'] / weekday['Sun'] - 1:.0%}, so the weekday matters much less than the season.")
need(2.2)
p("Q4. How do working days, weekends and holidays differ?", "h2")
table(["Day type", "Days", "Average rentals per day", "Median"], [[k, f"{kind['size'][k]}", f"{kind['mean'][k]:,.0f}", f"{kind['median'][k]:,.0f}"] for k in ("Working", "Weekend", "Holiday")], [2, 1.2, 2.2, 1.8])
p("Holidays are quietest, but there are only 21 of them, so their average is less certain.")
need(4.2)
p("Q5. Which weather goes with higher or lower demand?", "h2")
p(f"Clear or partly cloudy days average {weather['mean'][1]:,.0f} rentals, misty or cloudy days {weather['mean'][2]:,.0f}, and days with light rain or snow {weather['mean'][3]:,.0f}. Only {weather['size'][3]} days were in the last group. No full day was classed as heavy rain or snow.")
chart("fig06_weather_bar", "Average daily rentals by weather. This is an association, not proof of a cause.")
need(4.2)
p("Q6. How is temperature related to demand?", "h2")
p(f"Warmer days usually have more rentals. The correlation with daily rentals is {day.temp_c.corr(day.cnt):.3f} for temperature and {day.atemp_c.corr(day.cnt):.3f} for feels-like temperature. The rise levels off in warm weather: days from 15 to 25 °C average {band['mean']['Mild']:,.0f} rentals and days above 25 °C average {band['mean']['Warm']:,.0f}. Humidity ({day[day.hum > 0].hum.corr(day.cnt):.2f}) and wind ({day.windspeed.corr(day.cnt):.2f}) have weaker links.")
chart("fig07_temp_scatter", "Daily rentals and temperature. Each dot is one day.")
p("Q7. Which hours are busiest and quietest?", "h2")
p(f"17:00 is busiest, with an average of {by_hour[17]:,.0f} rentals an hour. 04:00 is quietest, with {by_hour[4]:,.0f}.")
need(4.2)
p("Q8. How do working and non-working days differ by hour?", "h2")
p(f"Working days have two peaks, at 08:00 ({work[8]:,.0f}) and 17:00 ({work[17]:,.0f}). Non-working days have one wide peak around 13:00 ({off[13]:,.0f}). At 08:00, a working day has {work[8] / off[8]:.1f} times the rentals of a non-working day. Between 10:00 and 15:59, working-day demand falls to {midday:.0%} of the 17:00 peak.")
chart("fig10_hourly_workingday", "Average rentals by hour on working and non-working days.")
chart("fig17_hourly_user_type", "Average rentals by hour, user type and day type. The two peaks on working days come from registered riders.", 0.95)
need(4.2)
p("Q9. How did demand change between the years?", "h2")
p(f"Rentals rose from {year.cnt[2011]:,} in 2011 to {year.cnt[2012]:,} in 2012, an increase of {growth.cnt:.1%}. Registered rentals grew {growth.registered:.0%} and casual rentals {growth.casual:.0%}. 2012 had one extra day, but the daily average still rose {day[day.year == 2012].cnt.mean() / day[day.year == 2011].cnt.mean() - 1:.1%}.")
chart("fig20_daily_timeline", "Daily rentals and 7-day average, 2011 to 2012.", 0.95)
need(4.6)
p("Q10. Which conditions go with unusually high demand?", "h2")
p(f"We called a day unusually high if it was in the top 10%, which means {p90:,.0f} rentals or more. There are {len(high)} such days. {(high.season_label == 'Summer').sum()} were in summer and only {(high.season_label == 'Winter').sum()} in winter. {(high.weathersit == 1).sum()} had clear or partly cloudy weather, and none had rain or snow.")
p(f"We also split all days into three equal groups. Low is up to {low_cut:,.0f} rentals and high is above {high_cut:,.0f}. {top_third['Summer']:.0%} of summer days were high demand, against {top_third['Winter']:.0%} of winter days. This is a simple description, not a prediction.")
chart("fig22_demand_categories", "Share of low, medium and high demand days by season and weather.", 0.95)
need(4.2)
p("Q11. How does the user mix change by season?", "h2")
share = mix.casual / mix.cnt
p(f"Registered riders are the majority in every season. The casual share is largest in spring ({share['Spring']:.1%}) and smallest in winter ({share['Winter']:.1%}). Summer has the most casual rentals ({mix.casual['Summer']:,}).")
chart("fig11_user_mix_season", "Casual and registered rentals by season: totals and shares.", 0.95)
p("Q12. What should the operator do?", "h2")
p("Section 9 gives our recommendations, each with its evidence.")

# ---------- Power BI ----------
report.word_break()
need(7)
p("7. Power BI dashboard (Part D)", "h1")
p(f"The dashboard, powerbi/Project_Dashboard.pbix, lets the operator explore demand without writing code. It uses the enhanced dataset, so it can also show stations, zones, ride length, renters and bikes. It has 15 pages, 45 charts and 17 KPI cards. A separate Power BI module report explains every chart.")
table(["Pages", "What they show"], [
    ["Executive Demand Overview", "KPI cards, daily trend and growth"],
    ["Calendar, Weather & Seasonal Patterns; Weekdays and Demand Levels", "Month, season, weather, temperature, weekday and day type"],
    ["Hourly and User-Type Analysis", "Hourly profiles, user mix and a weekday by hour heatmap"],
    ["Stations; Map and Docks; Station Hours; Zone Flows", "Where rentals start and end, and how hard docks work"],
    ["Ride Length; Ride Length by Group", "How long rides last, by user type, hour, zone, season and weather"],
    ["Renters; Bikes; Weather Conditions", "Repeat use, bike use and rentals by weather condition"],
    ["Growth Decisions", "Four actions to test and a what-if planner"],
    ["Definitions and Limitations", "Meaning of each measure and limits of the data"]], [3.4, 3.8])
p("<b>Interaction.</b> A side menu opens each page. Filters for year, season, user type and start zone stay in sync. Clicking a mark filters the other charts, and one chart drills down from year to quarter to month.")
report.figure(FIG / "powerbi/01_executive.png", "Executive Demand Overview page.", 0.85)
report.figure(FIG / "powerbi/04_hourly_users.png", "Hourly and User-Type Analysis page.", 0.85)
report.figure(FIG / "powerbi/06_map_docks.png", "Map and Docks page.", 0.85)
report.figure(FIG / "powerbi/14_growth.png", "Growth Decisions page with the what-if planner.", 0.85)
need(3)
p("Data model and DAX", "h2")
p(f"One table of rentals is linked to lookup tables for dates, stations, renters and bikes. There are {len(MEASURES)} main DAX measures. Four important ones are below.")
by = {n: (d, m) for n, d, _, m in MEASURES}
for name in ("Total Rentals", "Average Rentals per Day", "Year-over-Year Change", "Arrivals"):
    dax, meaning = by[name]
    report.code(meaning, f"{name} =" + (dax if dax.startswith("\n") else f" {dax}"))
need(3.2)
p("Does it agree with Parts B and C?", "h2")
p("Counts cannot match, because the enhanced dataset is a small sample. The patterns do match closely.")
table(["Measure", "Python and SQL (UCI data)", "Power BI (enhanced dataset)"], [
    ["Total rentals", f"{total:,}", f"{len(trips):,}"],
    ["Registered share", f"{registered / total:.1%}", f"{(~e_casual).mean():.1%}"],
    ["Growth from 2011 to 2012", f"{growth.cnt:.1%}", f"{e_year[2012] / e_year[2011] - 1:.1%}"],
    ["Busiest hour", f"{by_hour.idxmax()}:00", f"{trips.hr.value_counts().idxmax()}:00"],
    ["Summer day compared with winter day", f"{season['Summer'] / season['Winter']:.1f} times", f"{e_season['Summer'] / e_season['Winter']:.1f} times"],
    ["Three commuter hours, share of working-day rentals", f"{commute:.0%}", f"{e_work.hr.isin([8, 17, 18]).mean():.0%}"],
    ["Casual rentals on weekends and holidays", f"{casual_off:.0%}", f"{(trips[e_casual].workingday == 0).mean():.0%}"],
    ["Busiest weekday", "Friday", "Thursday"]], [3, 2.1, 2.1])
p("The busiest weekday differs because Thursday and Friday are almost equal in both sources. We also compared the dashboard with Pandas on 54 totals and breakdowns of the enhanced dataset. All of them matched.")
p(f"<b>Extra patterns in the enhanced dataset.</b> The median ride lasts {e_median['casual']:.0f} minutes for casual riders and {e_median['registered']:.0f} for registered riders. Tourist-area stations start {trips.start_station_id.map(stations.set_index('station_id').is_tourist_area).mean():.0%} of rentals. These come from rules in our script, so they show what the dashboard can do and are not findings about the real service.")

# ---------- Streamlit ----------
need(5)
p("8. Streamlit application (Part E)", "h1")
p("The web application lets anyone explore the data in a browser. Its demand pages use the same cleaned UCI files as Parts B and C, so its totals match them. One page uses the enhanced dataset to show stations and rides, and says that those trips are simulated.")
table(["Page", "What it offers"], [
    ["Home", "The project, the data and links to each page"],
    ["Demand Overview", "Five KPIs, daily trend, months by year and rider mix"],
    ["Calendar and Weather", "Season, weekday, day type, weather, temperature and demand level"],
    ["Hourly Patterns", "Working days against days off, rider types, and a weekday by hour heatmap"],
    ["Stations and Rides", "Station map, top stations, ride length and flows between zones"],
    ["Data and Quality", "Data preview, quality checks, summary and CSV download"],
    ["Findings", "Findings, recommendations and limitations"]], [2, 5.2])
p("<b>Filters.</b> Users can choose dates, season, day type, weather and rider type. The choices stay the same between pages. The filters select whole days, so daily and hourly results always describe the same rentals.")
report.figure(FIG / "streamlit/demand.png", "Demand Overview page of the web application.", 0.85)
report.figure(FIG / "streamlit/hours.png", "Hourly Patterns page of the web application.", 0.85)
p("<b>Checks.</b> We opened every page in a browser and found no errors. We then filtered to casual riders on summer weekends and compared the KPIs and the downloaded files with Pandas. They matched.")
p("<b>How to run it.</b> In the streamlit_app folder, install the packages in requirements.txt and run python -m streamlit run app.py. The README gives the full steps.")

# ---------- recommendations ----------
need(5)
p("9. Recommendations (Q12)", "h1")
p("Each action follows from a pattern in the UCI data. The operator should test it on a small scale first.")
table(["Action", "Evidence", "What to track"], [
    ["<b>Prepare for commuter peaks.</b> Stage bikes and staff before 08:00 and 17:00 on working days.", f"08:00, 17:00 and 18:00 carry {commute:.0%} of working-day rentals.", "Bikes available at peak times"],
    ["<b>Use a separate weekend plan.</b> Put more cover between 12:00 and 15:00 on weekends and holidays.", f"12:00 to 14:59 are the three busiest hours, at about {off.loc[12:14].mean():,.0f} rentals an hour.", "Rentals and complaints in those hours"],
    ["<b>Plan capacity by season.</b> Add bikes for summer and use winter for major maintenance.", f"A summer day has {season['Summer'] / season['Winter']:.1f} times the rentals of a winter day. Winter demand still grew, so keep basic cover.", "Rentals per day, bikes in repair"],
    ["<b>Use the weather forecast.</b> Move flexible work to wet days.", f"Days with light rain or snow average {-wet:.0%} fewer rentals than clear days.", "Rentals on wet days"],
    ["<b>Invite casual riders to join.</b> Offer membership on weekend afternoons, mainly from spring to summer.", f"{casual_off:.0%} of casual rentals are on weekends and holidays. The casual share is highest in spring and summer.", "New sign-ups per 1,000 casual rentals"],
    ["<b>Fill the midday gap.</b> Test off-peak offers on working days.", f"Demand from 10:00 to 15:59 is {midday:.0%} of the 17:00 peak.", "Midday rentals per working day"],
    ["<b>Collect station data.</b> Record bikes and free docks at each station.", "The UCI data has no station or bike counts, so shortages cannot be seen.", "Time stations are empty or full"]], [3, 2.7, 1.6])

# ---------- limitations ----------
need(3)
p("10. Limitations", "h1")
bullets("<b>Association, not cause.</b> Weather, season and holidays change together. We cannot say that one of them causes a change in demand.",
        "<b>City totals only.</b> The UCI data has no stations, routes, bike counts, prices or costs. It cannot show shortages or profit.",
        "<b>Two years, one city.</b> The growth figure compares only 2011 and 2012 and is not a forecast. The data is also old, so patterns should be checked with recent records.",
        "<b>Missing hours.</b> 165 hours on 76 dates have no record. We did not treat them as zero.",
        f"<b>Simulated trips.</b> Trips, stations, renters and bikes in the enhanced dataset are not real records. For example, {early:,} trips happen before their renter's signup year. Station, zone, ride length and renter results must not guide real decisions.",
        "<b>Small groups.</b> There are only 21 holidays and 21 days with light rain or snow.")

need(2)
p("11. Conclusion", "h1")
p("Demand for bikes follows clear patterns. It is highest in warm months, at commuter hours on working days, and in dry weather. It grew strongly between 2011 and 2012, mainly through registered riders. The operator can use these patterns to time staff, bikes and maintenance. Its next step should be to collect station-level data, which would show where bikes run short.")

need(3.5)
p("12. Files and how to run them", "h1")
table(["Deliverable", "Location", "Status"], [
    ["Dataset", "data/raw, data/processed, data/enhanced", "Ready"],
    ["Notebooks", "notebooks/Project_Analysis.ipynb (Part A); notebooks/Part_B_Data_Preparation_EDA.ipynb", "Ready"],
    ["SQL", "sql/Analytics_Queries.sql, sql/Bike_Sharing.sqlite, sql/README.md", "Ready"],
    ["Power BI", "powerbi/Project_Dashboard.pbix, report/pdf/Power_BI_Module_Report.pdf", "Ready"],
    ["Streamlit", "streamlit_app/app.py, requirements.txt, README.md", "Ready"], ["Final report", "report/Final_Project_Report.pdf", "Ready"], ["Presentation", "presentation/Final_Presentation.pptx", "Ready"]], [1.3, 4.7, 1.3])
bullets("<b>Part B:</b> run py -3 scripts/run_part_b.py from the project folder.", "<b>Part C:</b> run py -3 scripts/run_part_c.py.",
        "<b>Part D:</b> open the .pbix file in Power BI Desktop. The data is already inside.", "<b>Part E:</b> run python -m streamlit run app.py in the streamlit_app folder.")
p("Reference", "h2")
p("[1] Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894")

# ---------- appendix ----------
report.word_break()
need(7)
p("Appendix A. Data dictionary", "h1")
p("All fields are in both UCI files, except hr, which is only in the hourly file.")
table(["Field", "Data type", "Kind", "Meaning", "Role"], [
    ["instant", "Integer", "Identifier", "Row number in its own file", "Row key"],
    ["dteday", "Date", "Date", "Date of the record", "Trends and filters"],
    ["season", "Integer code", "Category", "1 winter, 2 spring, 3 summer, 4 fall", "Compare seasons"],
    ["yr", "Integer code", "Category", "0 is 2011, 1 is 2012", "Growth"],
    ["mnth", "Integer", "Category", "Month, 1 to 12", "Monthly pattern"],
    ["hr", "Integer", "Category", "Hour, 0 to 23", "Hourly pattern"],
    ["holiday", "0 or 1", "Category", "1 if the day is a public holiday", "Day type"],
    ["weekday", "Integer code", "Category", "0 is Sunday, 6 is Saturday", "Compare weekdays"],
    ["workingday", "0 or 1", "Category", "1 if not a weekend or holiday", "Day type"],
    ["weathersit", "Integer code", "Category", "1 clear or partly cloudy, 2 mist or cloudy, 3 light rain or snow, 4 heavy rain, snow or fog", "Compare weather"],
    ["temp", "Decimal", "Number", "Temperature, scaled: °C = value × 47 − 8", "Relationship with demand"],
    ["atemp", "Decimal", "Number", "Feels-like temperature, scaled: °C = value × 66 − 16", "Relationship with demand"],
    ["hum", "Decimal", "Number", "Humidity divided by 100", "Relationship with demand"],
    ["windspeed", "Decimal", "Number", "Wind speed divided by 67", "Relationship with demand"],
    ["casual", "Integer", "Number", "Rentals by casual riders", "User mix"],
    ["registered", "Integer", "Number", "Rentals by registered riders", "User mix"],
    ["cnt", "Integer", "Number", "Total rentals: casual + registered", "Main measure of demand"]], [0.95, 0.95, 0.85, 3, 1.5])

report.save(ROOT / "report/Final_Project_Report.pdf", ROOT / "report/docx/Final_Project_Report.docx")
