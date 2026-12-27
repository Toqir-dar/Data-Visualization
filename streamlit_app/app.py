"""Bike Sharing Demand & Mobility Analytics: Streamlit application (Part E, Group 02).

Run from this folder:  streamlit run app.py
Demand pages use the cleaned files from Part B. The Stations and Rides page uses the enhanced dataset.
"""
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parents[1] / "data"
SEASONS = ["Winter", "Spring", "Summer", "Fall"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_TYPES = ["Working", "Weekend", "Holiday"]
WEATHER = ["Clear / Partly cloudy", "Mist / Cloudy", "Light rain / snow"]
RIDERS = {"All riders": "cnt", "Registered": "registered", "Casual": "casual"}
TEAL, GRAY, BLUE, ORANGE = "#2A6F7F", "#9FB0B8", "#2A78D6", "#C45C26"
PURPLE = "#7A5AA6"
RIDER_COLORS = {"Registered": BLUE, "Casual": ORANGE}
YEAR_COLORS = {"2011": GRAY, "2012": TEAL}
LEVEL_COLORS = {"Low": "#B9D6F2", "Medium": "#5C9DE0", "High": "#174D8C"}
DEFAULTS = {"dates": (date(2011, 1, 1), date(2012, 12, 31)), "seasons": [], "types": [], "weather": [], "rider": "All riders"}  # filters
LOW, HIGH = 3741.3, 5312.0  # limits of three equal groups of days, over all 731 days (Part B)

st.set_page_config(page_title="Bike Sharing Analytics", page_icon="🚲", layout="wide")


# ---------- data ----------
@st.cache_data(show_spinner="Loading rentals...")
def load_demand():
    """Cleaned daily and hourly files, with ordered labels."""
    day = pd.read_csv(DATA / "processed/day_clean.csv", parse_dates=["dteday"])
    hour = pd.read_csv(DATA / "processed/hour_clean.csv", parse_dates=["dteday"])
    for df in (day, hour):
        df["season_label"] = pd.Categorical(df.season_label, SEASONS, ordered=True)
        df["weekday_label"] = pd.Categorical(df.weekday_label, WEEKDAYS, ordered=True)
        df["day_type"] = pd.Categorical(df.day_type, DAY_TYPES, ordered=True)
    return day, hour


@st.cache_data(show_spinner="Loading stations and rides...")
def load_trips():
    """Enhanced trips and stations. Dates in trips.csv are day first."""
    columns = ["ride_id", "member_type", "start_station_id", "end_station_id", "start_station_name", "end_station_name", "start_zone", "end_zone", "duration_min", "dteday", "hr"]
    trips = pd.read_csv(DATA / "enhanced/trips.csv", usecols=columns)
    trips["dteday"] = pd.to_datetime(trips.dteday, format="%d/%m/%Y")
    trips["Rider"] = trips.member_type.str.capitalize()
    return trips, pd.read_csv(DATA / "enhanced/stations.csv")


def quality_table(df, hourly):
    """Counts of problems found in one cleaned file."""
    scaled = ["temp", "atemp", "hum", "windspeed"]
    codes = {"season": range(1, 5), "yr": range(2), "mnth": range(1, 13), "weekday": range(7), "holiday": range(2), "workingday": range(2), "weathersit": range(1, 5)}
    if hourly:
        codes["hr"] = range(24)
    checks = {
        "Missing cells": df.isna().sum().sum(),
        "Duplicate rows": df.duplicated().sum(),
        "Rows with an invalid code": (~pd.concat([df[c].isin(v) for c, v in codes.items()], axis=1).all(axis=1)).sum(),
        "Weather values outside 0 to 1": (~df[scaled].apply(lambda s: s.between(0, 1)).all(axis=1)).sum(),
        "Rows where the total does not add up": (df.casual + df.registered != df.cnt).sum(),
        "Rows with 0% humidity": (df.hum == 0).sum(),
        "Missing hours": 731 * 24 - len(df) if hourly else 0,
    }
    return pd.Series({k: int(v) for k, v in checks.items()})


# ---------- filters ----------
def sidebar_filters(day):
    """Filters shared by all analysis pages. They choose days, so daily and hourly results always agree."""
    first, last = DEFAULTS["dates"]
    with st.sidebar:
        st.subheader("Filters")
        dates = st.date_input("Dates", min_value=first, max_value=last, format="DD/MM/YYYY", key="dates")
        seasons = st.multiselect("Season", SEASONS, key="seasons", placeholder="All seasons")
        types = st.multiselect("Day type", DAY_TYPES, key="types", placeholder="All day types")
        weather = st.multiselect("Weather of the day", WEATHER, key="weather", placeholder="All weather")
        rider = st.radio("Riders", list(RIDERS), key="rider")
        st.button("Reset filters", on_click=st.session_state.update, args=(DEFAULTS,), width="stretch")
    if len(dates) < 2:
        st.info("Choose an end date to continue.")
        st.stop()
    keep = day.dteday.between(*map(pd.Timestamp, dates))
    for column, chosen in (("season_label", seasons), ("day_type", types), ("weathersit_label", weather)):
        if chosen:
            keep &= day[column].isin(chosen)
    if not keep.any():
        st.warning("No days match these filters. Remove one or choose Reset filters.")
        st.stop()
    return day[keep], rider


def start_page(title, text):
    """Heading, filters and filtered data for an analysis page."""
    day_all, hour_all = load_demand()
    st.title(title)
    st.write(text)
    day, rider = sidebar_filters(day_all)
    hour = hour_all[hour_all.dteday.isin(day.dteday)]
    if len(day) < len(day_all) or rider != "All riders":
        st.caption(f"Filtered: {len(day):,} of {len(day_all)} days · {rider}")
    return day, hour, rider, RIDERS[rider]


# ---------- charts ----------
def show(fig, title, y=None, x=None, height=360, legend=True):
    fig.update_layout(title=dict(text=title, font_size=16), height=height, margin=dict(l=10, r=10, t=70 if legend else 50, b=10), plot_bgcolor="white", showlegend=legend,
                      legend=dict(title=None, orientation="h", yanchor="bottom", y=1.0, x=0), xaxis_title=x, yaxis_title=y, hoverlabel_font_size=13)
    fig.update_yaxes(gridcolor="#E6ECEF", zeroline=False, separatethousands=True)
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=title)


def bars(series, title, y="Average rentals per day", horizontal=False, height=360):
    """Bars for one measure, with the largest highlighted."""
    series = series.dropna()
    colors = [TEAL if v == series.max() else GRAY for v in series]
    names = [str(i) for i in series.index]
    text = [f"{v:,.0f}" for v in series]
    if horizontal:
        fig = go.Figure(go.Bar(x=series.values, y=names, orientation="h", marker_color=colors, text=text, textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        show(fig, title, None, y, height, legend=False)
        fig.update_xaxes(rangemode="tozero")
    else:
        fig = go.Figure(go.Bar(x=names, y=series.values, marker_color=colors, text=text, textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:,.0f}<extra></extra>"))
        show(fig, title, y, None, height, legend=False)


def heatmap(table, title, x, height=360, unit="rentals"):
    fig = px.imshow(table, color_continuous_scale=["#F1F6F8", "#7FB2BF", "#174B57"], aspect="auto")
    fig.update_traces(hovertemplate="%{y}, %{x}: %{z:,.0f} " + unit + "<extra></extra>")
    fig.update_layout(coloraxis_colorbar=dict(title=None, thickness=12))
    show(fig, title, None, x, height, legend=False)


def riders_long(df, by):
    """Casual and registered rentals as rows, for charts with one colour per rider type."""
    out = df.groupby(by, observed=True)[["registered", "casual"]].sum().reset_index()
    return out.melt(by, var_name="Rider", value_name="Rentals").assign(Rider=lambda d: d.Rider.str.capitalize())


# ---------- pages ----------
def home():
    day, hour = load_demand()
    st.title("Bike Sharing Demand & Mobility Analytics")
    st.write("This app shows when people rent bikes in Washington, D.C., and what goes with high and low demand. It helps a bike operator plan staff, bikes and maintenance.")
    a, b, c, d = st.columns(4)
    a.metric("Total rentals", f"{day.cnt.sum():,}")
    b.metric("Days covered", f"{len(day)}")
    c.metric("Average per day", f"{day.cnt.mean():,.0f}")
    d.metric("Growth, 2011 to 2012", f"{day[day.year == 2012].cnt.sum() / day[day.year == 2011].cnt.sum() - 1:.1%}")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Pages")
        for page, text in (("demand", "main figures and trend"), ("calendar", "season, weekday and weather"), ("hours", "busy hours of the day"),
                           ("stations", "map, ride length and flows"), ("data", "preview, checks and download"), ("findings", "results, advice and limits")):
            st.page_link(PAGES[page], label=f"**{PAGES[page].title}**: {text}")
    with right:
        st.subheader("Data")
        st.markdown(f"""
- **Demand pages** use the cleaned [UCI Bike Sharing Dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset): {len(day)} days and {len(hour):,} hours, from 1 January 2011 to 31 December 2012.
- **Stations and Rides** uses our enhanced dataset of 99,552 trips. We simulated these trips from the UCI hourly file, because the original has no stations.
- One rental is one ride, not one person.
""")
        st.subheader("How to use the app")
        st.write("Open a page from the menu on the left. Its filters stay the same as you move between pages. Hover over a chart to see exact values.")
    st.caption("Group 02 · Toqir Dar, Abdullah Amjad, Essam Bhatti, Huzaifa Muzammil · Data Visualization, Assignment 02")


def demand():
    day, hour, rider, col = start_page("Demand Overview", "How much demand is there, and is it growing?")
    total = day[col].sum()
    yearly = day.groupby("year")[col].agg(["sum", "size"])
    # growth needs both full years, with a similar number of days left in each after filtering
    start, end = st.session_state.dates
    whole = (end - start).days == 730 and len(yearly) == 2 and yearly["size"].min() / yearly["size"].max() > 0.9
    peak = hour.groupby("hr")[col].mean()
    k = st.columns(5)
    k[0].metric("Total rentals", f"{total:,}")
    k[1].metric("Average per day", f"{day[col].mean():,.0f}")
    k[2].metric("Registered share", f"{day.registered.sum() / day.cnt.sum():.1%}", help="Registered rentals as a share of all rentals on the chosen days. It ignores the Riders filter.")
    k[3].metric("Busiest hour", f"{peak.idxmax():02d}:00", help="The start hour with the highest average rentals.")
    k[4].metric("Growth, 2011 to 2012", f"{yearly['sum'][2012] / yearly['sum'][2011] - 1:+.1%}" if whole else "Not shown", help="Change in total rentals. Shown only when the filters keep similar days from both full years.")

    trend = day.set_index("dteday")[col]
    fig = go.Figure([go.Scatter(x=trend.index, y=trend, name="Daily rentals", mode="lines", line=dict(color="#C3CFD5", width=1)),
                     go.Scatter(x=trend.index, y=trend.rolling("7D").mean(), name="7-day average", mode="lines", line=dict(color=TEAL, width=2.5))])
    fig.update_traces(hovertemplate="%{y:,.0f}")
    fig.update_layout(hovermode="x unified")
    show(fig, "Daily rentals and 7-day average", "Rentals per day")

    left, right = st.columns(2)
    with left:
        monthly = day.groupby(["year", "mnth"])[col].mean().reset_index(name="Rentals").assign(Year=lambda d: d.year.astype(str), Month=lambda d: d.mnth.map(lambda m: MONTHS[m - 1]))
        fig = px.line(monthly, x="Month", y="Rentals", color="Year", markers=True, color_discrete_map=YEAR_COLORS, category_orders={"Month": MONTHS})
        fig.update_traces(hovertemplate="%{x}: %{y:,.0f}")
        fig.update_yaxes(rangemode="tozero")
        show(fig, "Average rentals per day by month", "Average rentals per day")
    with right:
        mix = riders_long(day, "season_label")
        mix["Share"] = mix.Rentals / mix.groupby("season_label", observed=True).Rentals.transform("sum")
        fig = px.bar(mix, x="season_label", y="Share", color="Rider", color_discrete_map=RIDER_COLORS, text_auto=".0%", custom_data=["Rentals"], category_orders={"season_label": SEASONS})
        fig.update_traces(hovertemplate="%{x}: %{y:.1%} (%{customdata[0]:,} rentals)")
        fig.update_yaxes(tickformat=".0%")
        show(fig, "Registered and casual riders by season", "Share of rentals")
        if rider != "All riders":
            st.caption("This chart always shows both rider types.")


def calendar():
    day, _, _, col = start_page("Calendar and Weather", "Which days are busy? Bars show average rentals per day, so groups with different numbers of days can be compared.")
    a, b, c = st.columns(3)
    with a:
        bars(day.groupby("season_label", observed=True)[col].mean(), "By season")
    with b:
        bars(day.groupby("weekday_label", observed=True)[col].mean(), "By weekday")
    with c:
        bars(day.groupby("day_type", observed=True)[col].mean(), "By day type")
    a, b = st.columns(2)
    with a:
        bars(day.groupby("weathersit_label")[col].mean().reindex(WEATHER), "By weather of the day")
        st.caption(f"Days with light rain or snow in this selection: {(day.weathersit == 3).sum()}. No full day was classed as heavy rain or snow.")
    with b:
        fig = px.scatter(day, x="temp_c", y=col, color=day.year.astype(str), color_discrete_map=YEAR_COLORS, opacity=0.75, custom_data=[day.dteday.dt.strftime("%d %b %Y")])
        fig.update_traces(marker_size=7, hovertemplate="%{customdata[0]}<br>%{x:.1f} °C, %{y:,.0f} rentals<extra></extra>")
        show(fig, "Temperature and daily rentals", "Rentals per day", "Temperature (°C)")
        if len(day) > 2:
            st.caption(f"Correlation: {day.temp_c.corr(day[col]):.2f}. This is an association, not proof of a cause.")
    levels = pd.cut(day.cnt, [-1, LOW, HIGH, float("inf")], labels=["Low", "Medium", "High"])
    share = pd.crosstab(day.season_label, levels, normalize="index").reset_index().melt("season_label", var_name="Level", value_name="Share")
    fig = px.bar(share, x="season_label", y="Share", color="Level", color_discrete_map=LEVEL_COLORS, category_orders={"season_label": SEASONS, "Level": ["Low", "Medium", "High"]})
    fig.update_traces(hovertemplate="%{x}: %{y:.0%}")
    fig.update_yaxes(tickformat=".0%")
    show(fig, "Low, medium and high demand days by season", "Share of days")
    st.caption("All 731 days are split into three equal groups by total rentals. Low is up to 3,741 and high is above 5,312. This describes past days and does not predict new ones.")


def hours():
    day, hour, rider, col = start_page("Hourly Patterns", "When during the day are bikes needed? Values are average rentals per hour, over the hours that were recorded.")
    left, right = st.columns(2)
    with left:
        lines = hour.assign(Day=hour.workingday.map({1: "Working day", 0: "Weekend or holiday"})).groupby(["Day", "hr"])[col].mean().reset_index(name="Rentals")
        fig = px.line(lines, x="hr", y="Rentals", color="Day", color_discrete_map={"Working day": TEAL, "Weekend or holiday": PURPLE})
        fig.update_traces(line_width=2.5, hovertemplate="%{x}:00, %{y:,.0f}")
        fig.update_xaxes(dtick=3)
        show(fig, "Working days against weekends and holidays", "Average rentals per hour", "Start hour")
    with right:
        lines = hour.groupby("hr")[["registered", "casual"]].mean().reset_index().melt("hr", var_name="Rider", value_name="Rentals").assign(Rider=lambda d: d.Rider.str.capitalize())
        fig = px.line(lines, x="hr", y="Rentals", color="Rider", color_discrete_map=RIDER_COLORS)
        fig.update_traces(line_width=2.5, hovertemplate="%{x}:00, %{y:,.0f}")
        fig.update_xaxes(dtick=3)
        show(fig, "Registered and casual riders", "Average rentals per hour", "Start hour")
        if rider != "All riders":
            st.caption("This chart always shows both rider types.")
    grid = hour.pivot_table(index="weekday_label", columns="hr", values=col, aggfunc="mean", observed=True)
    heatmap(grid, "Average rentals by weekday and hour", "Start hour")
    st.subheader("Three busiest hours")
    top = hour.assign(Day=hour.workingday.map({1: "Working day", 0: "Weekend or holiday"})).groupby(["Day", "hr"])[col].mean().reset_index(name="Average rentals")
    top = top.sort_values(["Day", "Average rentals"], ascending=[False, False]).groupby("Day", sort=False).head(3)
    top["Hour"] = top.hr.map(lambda h: f"{h:02d}:00 to {h:02d}:59")
    st.dataframe(top[["Day", "Hour", "Average rentals"]], hide_index=True, column_config={"Average rentals": st.column_config.NumberColumn(format="%.0f")})


def stations_page():
    day, _, rider, _ = start_page("Stations and Rides", "Where do rides start and end, and how long do they last?")
    st.info("This page uses the enhanced dataset. We simulated its 99,552 trips from the UCI hourly file, about 3% of the real volume. It shows what station data could tell an operator, not facts about real stations.")
    trips, stations = load_trips()
    trips = trips[trips.dteday.isin(day.dteday)]
    if rider != "All riders":
        trips = trips[trips.Rider == rider]
    zone = st.selectbox("Start zone", ["All zones", *sorted(stations.zone.unique())])
    if zone != "All zones":
        trips = trips[trips.start_zone == zone]
    if trips.empty:
        st.warning("No trips match these filters.")
        return
    k = st.columns([1, 1, 2, 1])
    k[0].metric("Trips", f"{len(trips):,}")
    k[1].metric("Median ride", f"{trips.duration_min.median():.0f} min")
    k[2].metric("Busiest start station", trips.start_station_name.value_counts().idxmax())
    k[3].metric("Round trips", f"{(trips.start_station_id == trips.end_station_id).mean():.1%}", help="Trips that end at the station where they started.")
    left, right = st.columns(2)
    starts = trips.start_station_id.value_counts()
    with left:
        points = stations.assign(Departures=stations.station_id.map(starts)).dropna(subset="Departures")
        points["Area"] = points.is_tourist_area.map({1: "Tourist area", 0: "Other area"})
        fig = px.scatter(points, x="longitude", y="latitude", size="Departures", color="Area", color_discrete_map={"Tourist area": ORANGE, "Other area": TEAL}, size_max=18, custom_data=["station_name", "Departures"])
        fig.update_traces(hovertemplate="%{customdata[0]}: %{customdata[1]:,} departures<extra></extra>")
        fig.update_yaxes(scaleanchor="x", scaleratio=1.28)  # one degree of latitude is longer than one of longitude here
        show(fig, "Station map: a larger bubble means more departures", "Latitude", "Longitude", height=440)
    with right:
        bars(trips.start_station_name.value_counts().head(12), "Top 12 start stations", "Departures", horizontal=True, height=440)
    left, right = st.columns(2)
    with left:
        fig = px.histogram(trips[trips.duration_min < 60], x="duration_min", color="Rider", color_discrete_map=RIDER_COLORS, category_orders={"Rider": ["Registered", "Casual"]})
        fig.update_traces(xbins=dict(start=0, end=60, size=5), hovertemplate="%{x} min: %{y:,} trips")
        show(fig, "Ride length", "Trips", "Minutes")
        st.caption(f"{(trips.duration_min >= 60).mean():.1%} of trips last an hour or more and are not shown.")
    with right:
        heatmap(pd.crosstab(trips.start_zone, trips.end_zone), "Trips from start zone (rows) to end zone (columns)", None, unit="trips")


def data_page():
    day_all, hour_all = load_demand()
    day, hour, rider, _ = start_page("Data and Quality", "Look at the data behind the app, check its quality and download what you selected.")
    files = {"Daily rentals": day, "Hourly rentals": hour}
    name = st.radio("Dataset", [*files, "Enhanced trips"], horizontal=True)
    if name == "Enhanced trips":
        trips, _ = load_trips()
        data = trips[trips.dteday.isin(day.dteday) & ((rider == "All riders") | (trips.Rider == rider))].drop(columns="Rider")
    else:
        data = files[name]
    st.subheader("Preview")
    st.write(f"{len(data):,} rows and {data.shape[1]} columns match your filters. The first 100 are shown.")
    st.dataframe(data.head(100), hide_index=True, height=300, column_config={"dteday": st.column_config.DateColumn("dteday", format="DD/MM/YYYY")})
    if name != "Enhanced trips" and rider != "All riders":
        st.caption("The Riders filter does not remove rows here, because each row holds both casual and registered counts.")
    st.download_button("Download filtered data as CSV", lambda: data.to_csv(index=False).encode("utf-8-sig"), f"{name.lower().replace(' ', '_')}_filtered.csv", "text/csv", type="primary")
    left, right = st.columns(2, gap="medium")
    with left:
        st.subheader("Quality checks")
        st.write(f"Problems found in all {len(day_all)} daily and {len(hour_all):,} hourly rows, not only the filtered ones.")
        checks = pd.DataFrame({"Daily": quality_table(day_all, False), "Hourly": quality_table(hour_all, True)})
        st.dataframe(checks.rename_axis("Check").reset_index(), hide_index=True)
        same = day_all.cnt.sum() == hour_all.cnt.sum()
        st.write(f"Both files give {day_all.cnt.sum():,} rentals." if same else "The daily and hourly totals differ.")
        st.write("We did not fill the missing hours with zero. Hourly averages use only recorded hours.")
    with right:
        st.subheader("Summary")
        st.write("For the filtered days.")
        labels = {"cnt": "Total rentals", "registered": "Registered rentals", "casual": "Casual rentals", "temp_c": "Temperature (°C)", "hum_pct": "Humidity (%)"}
        summary = day[list(labels)].rename(columns=labels).agg(["mean", "median", "min", "max", "std"]).T.rename(columns={"mean": "Mean", "median": "Median", "min": "Min", "max": "Max", "std": "Std. dev."})
        st.dataframe(summary.rename_axis("Daily value").reset_index(), hide_index=True, column_config={c: st.column_config.NumberColumn(format="%.1f") for c in summary})


def findings():
    day, hour = load_demand()
    season = day.groupby("season_label", observed=True).cnt.mean()
    weather = day.groupby("weathersit").cnt.mean()
    year = day.groupby("year")[["registered", "cnt"]].sum()
    work, off = (hour[hour.workingday == k].groupby("hr").cnt.agg(["sum", "mean"]) for k in (1, 0))
    peak = work["sum"][[8, 17, 18]].sum() / work["sum"].sum()
    casual_off = day[day.workingday == 0].casual.sum() / day.casual.sum()
    st.title("Findings and Recommendations")
    st.write("These use all 731 days of the UCI data and do not change with the filters.")
    st.subheader("What we found")
    st.markdown(f"""
- **Demand grew {year.cnt[2012] / year.cnt[2011] - 1:.1%} from 2011 to 2012.** Registered riders brought {(year.registered[2012] - year.registered[2011]) / (year.cnt[2012] - year.cnt[2011]):.0%} of the increase.
- **Summer is busiest.** An average summer day has {season['Summer']:,.0f} rentals, against {season['Winter']:,.0f} in winter.
- **Working days have two peaks.** The hours starting at 08:00, 17:00 and 18:00 carry {peak:.0%} of working-day rentals.
- **Casual riders prefer days off.** {casual_off:.0%} of their rentals fall on weekends and holidays.
- **Wet days are quiet.** Days with light rain or snow average {1 - weather[3] / weather[1]:.0%} fewer rentals than clear days.
""")
    st.subheader("What the operator could do")
    st.table(pd.DataFrame([
        ("Stage bikes and staff before 08:00 and 17:00 on working days", "Bikes available at peak times"),
        ("Put more cover between 12:00 and 15:00 on weekends and holidays", "Rentals and complaints in those hours"),
        ("Add bikes for summer and do major maintenance in winter", "Rentals per day, bikes in repair"),
        ("Move flexible work to wet days, using the weather forecast", "Rentals on wet days"),
        ("Offer membership to casual riders on weekend afternoons", "New sign-ups per 1,000 casual rentals"),
        ("Test off-peak offers at midday on working days", f"Midday rentals (now {work['mean'].loc[10:15].mean() / work['mean'][17]:.0%} of the 17:00 peak)"),
        ("Record bikes and free docks at each station", "Time stations are empty or full")], columns=["Action", "What to track"]).set_index("Action"))
    st.subheader("Limitations")
    st.markdown("""
- **Association, not cause.** Weather, season and holidays change together, so we cannot say that one of them causes a change in demand.
- **City totals only.** The UCI data has no stations, routes, bike counts or prices. It cannot show shortages.
- **Two years, one city.** One year of growth is not a forecast, and the data is old.
- **Missing hours.** 165 hours on 76 dates have no record.
- **Simulated trips.** Results on the Stations and Rides page must not guide real decisions.
""")


PAGES = {
    "home": st.Page(home, title="Home", icon=":material/home:", default=True),
    "demand": st.Page(demand, title="Demand Overview", icon=":material/monitoring:", url_path="demand"),
    "calendar": st.Page(calendar, title="Calendar and Weather", icon=":material/partly_cloudy_day:", url_path="calendar"),
    "hours": st.Page(hours, title="Hourly Patterns", icon=":material/schedule:", url_path="hours"),
    "stations": st.Page(stations_page, title="Stations and Rides", icon=":material/pin_drop:", url_path="stations"),
    "data": st.Page(data_page, title="Data and Quality", icon=":material/table:", url_path="data"),
    "findings": st.Page(findings, title="Findings", icon=":material/lightbulb:", url_path="findings"),
}

missing = [f for f in ("processed/day_clean.csv", "processed/hour_clean.csv", "enhanced/trips.csv", "enhanced/stations.csv") if not (DATA / f).exists()]
if missing:
    st.error(f"Data files not found in {DATA}: {', '.join(missing)}. Keep the streamlit_app folder inside the project folder.")
    st.stop()
for key, value in DEFAULTS.items():
    # assigned on every page, because Streamlit forgets a filter when a page without it is open
    st.session_state[key] = st.session_state.get(key, value)
st.navigation(list(PAGES.values())).run()
