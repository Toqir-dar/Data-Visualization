# Part C — Bike sharing demand in SQL

The [SQLite queries](../../sql/Analytics_Queries.sql) use the Part B files for
Washington, D.C., from 1 January 2011 through 31 December 2012.
Source: Fanaee-T, H. (2013), [Bike Sharing, UCI Machine Learning Repository](https://doi.org/10.24432/C5W894).
The daily and hourly files describe the same rentals. The [coverage check](../../sql/results/check_coverage.csv)
found 165 missing hour slots on 76 dates, but the observed hourly counts summed to
the daily counts for all 731 dates, including both rider types.

## Totals

The [headline totals](../../sql/results/kpi_totals.csv) are:

| Total | Value |
| --- | ---: |
| Days | 731 |
| Hourly records | 17,379 |
| Casual rentals | 620,017 |
| Registered rentals | 2,672,662 |
| All rentals | 3,292,679 |
| Stations (synthetic) | 36 |
| Renters (synthetic) | 20,000 |
| Synthetic trips | 99,552 |

Casual and registered rentals add to the official total. The 99,552 synthetic trips
are a separate sample and are not included in the 3,292,679 official rentals.

## Calendar and weather

1. **Total rentals.** Of [3,292,679 rentals](../../sql/results/q01_rentals.csv),
   registered users accounted for 2,672,662 (81.17%) and casual users for
   620,017 (18.83%). These are rides, not counts of distinct people.
2. **Months and seasons.** [August](../../sql/results/q02_month.csv) had the largest
   combined monthly total (351,194), but June had the highest daily average
   (5,772.37). This distinction matters when staffing a typical day.
   [Summer](../../sql/results/q02_season.csv) recorded 1,061,129 rides versus
   471,348 in winter, using the season labels from Part B.
3. **Weekdays.** [Friday](../../sql/results/q03_weekdays.csv) averaged 4,690.29 rides,
   the highest of the seven days. Sunday averaged 4,228.83, the lowest.
4. **Day types.** [Working days](../../sql/results/q04_day_types.csv) averaged
   4,584.82 rentals, weekends 4,389.69 and holidays 3,735.00. Only 21 holidays
   were observed. Holidays take precedence over weekends in this comparison.
5. **Weather.** [Clear or partly cloudy days](../../sql/results/q05_weather.csv)
   averaged 4,876.79 rentals versus 4,035.86 in mist/cloud and 1,803.29 in light
   rain or snow. No entire day had weather code 4, so its mean is undefined.
6. **Temperature.** [Pearson correlations](../../sql/results/q06_correlations.csv)
   with daily rentals were 0.6275 for temperature and 0.6311 for apparent temperature.
   [Mean demand](../../sql/results/q06_temperature_bands.csv) was similar in mild
   and warm conditions (5,586 vs 5,664). Neither relationship proves causation.

## Timing, growth and operating decisions

7. **Hourly extremes.** Across observed hours, [17:00](../../sql/results/q07_hours.csv)
   averaged 461.45 rides and 04:00 averaged 6.35. Those averages use 730 and 697
   observations respectively; missing hours are not assumed to represent zero demand.
8. **Work schedule.** The [hourly profiles](../../sql/results/q08_hour_profile.csv)
   differ most visibly around commuting times. At 08:00, working days averaged
   477.01 rides versus 105.65 on non-working days. At 13:00 the pattern reversed:
   198.43 versus 372.73.
9. **Growth.** [Annual totals](../../sql/results/q09_growth.csv) rose from 1,243,103
   to 2,049,576, an increase of 64.88%. Mean daily rentals rose by 64.43%, accounting
   for the extra day in 2012. One year-to-year comparison is not a forecast.
10. **Unusually high demand.** Matching Part B’s Q10, the
    [90th percentile](../../sql/results/q10_high_demand.csv) was 7,290 rentals.
    Including the threshold gave 74 days. Summer accounted for 33 of those days
    (44.59%); put differently, 33 of 188 summer days (17.55%) met the cutoff.
    Clear or partly cloudy conditions occurred on 60 of the 74 days. Season,
    weather and day type describe the same days and must not be added together.
11. **User mix.** [Registered shares](../../sql/results/q11_season_mix.csv) were
    87.14% in winter, 77.84% in spring, 78.69% in summer and 84.58% in fall.
    Spring had the highest casual share (22.16%), but summer had the most
    casual rentals (226,091).
12. **Recommendations.** Use different staffing windows by schedule. The
    [three busiest hours](../../sql/results/q12_staffing.csv) on working days were
    17:00, 18:00 and 08:00. Prepare bikes before the morning and evening peaks.
    On weekends and holidays, prioritize noon through 14:59. The query requires
    at least 100 observed instances per schedule and hour to avoid ranking sparse
    groups. Plan more summer capacity, then verify that pattern with recent data.
    Inventory and availability records would be needed to identify actual shortages.

## Separate synthetic demonstration

The [zone query](../../sql/results/demo_zone_flows.csv) joins simulated rides to
both station roles and renter type. Its results demonstrate SQL relationships only.
The generated renter signup years are not reliable for tenure analysis: **8,969**
simulated rides precede their assigned signup year. The following check reproduces
that count. No synthetic rows enter the 12 official demand answers.

```sql
SELECT COUNT(*) AS trips_before_signup_year
FROM trips AS t JOIN renters AS r USING (renter_id)
WHERE CAST(strftime('%Y', t.started_at) AS INTEGER) < r.signup_year;
```
