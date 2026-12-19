# ALGO AUDIT — The Algo v3 (v2 + DIP): bugs and technical errors

## B1 contract rolls — 51 roll sessions found (NQ_rolls.json + data); median gap +26.0 pt
Last 6: 2025-09-18 +242.2, 2025-12-17 +236.8, 2026-03-18 +219.8, 2026-06-17 +314.0, 2026-06-22 +135.0, 2026-09-16 +290.0
- ASIA-VXN: 21 of 1255 trades on roll sessions; they booked +904 bp in total (the leg's total +7891 bp) -> fixed
- R31: 19 of 546 trades on roll sessions, +424 bp -> skipped
- R54: 0 roll sessions inside post-opex weeks -> gap removed; and booked per session (B3)
- R58: 0 trades on roll sessions (should be 0)
- DIP: 8 of 288 trades hold across a roll; signals raw 288, back-adjusted 292 (only raw 2, only adjusted 6)

## B4 DIP causality — PASS: 0 of ~100 signals change when the data stops at the signal day
(rebuild check: my R54 without fixes reproduces the published R54: True)

## B5 integrity
- NaN/inf in legs: 0 | duplicate days: 0 | DIP days not in the calendar: 8
- realised vol per year (target 10 %): 2012 10.6, 2013 10.2, 2014 11.8, 2015 13.8, 2016 11.8, 2017 10.3, 2018 12.1, 2019 9.8, 2020 12.7, 2021 11.6, 2022 11.0, 2023 10.1, 2024 11.7, 2025 14.0, 2026 11.4
- realised vol 2012-26: 11.6%
- share of the book's risk: RDM-NQ 14%, GOTOBI 5%, NB-NQ 14%, ASIA-VXN 19%, R31 8%, R40 8%, R54 14%, R58 8%, DIP 9%
- 10 biggest book days (date, book %, biggest leg):
    2015-08-26 +10.52% — R40 (39% of the day)
    2025-04-09 +9.74% — NB-NQ (47% of the day)
    2016-01-04 -5.27% — R58 (-62% of the day)
    2020-02-27 -4.87% — R54 (-61% of the day)
    2016-09-12 +4.77% — DIP (67% of the day)
    2012-05-21 +4.35% — R54 (34% of the day)
    2024-12-20 +4.33% — R31 (61% of the day)
    2019-06-04 +4.15% — R40 (79% of the day)
    2013-01-02 +4.09% — R58 (100% of the day)
    2020-03-04 +3.95% — R40 (70% of the day)
- the 10 best days make 14% of all profit

## Books before / after the fixes
| book | Sharpe | 2012-22 | 2023-24 | 2025-26 | % a year | max DD | MC 5th pct 1-yr DD (R) |
|---|---|---|---|---|---|---|---|
| v2 published | +2.19 | +2.25 | +2.52 | +1.59 | +27.4% | -8.0% | -15.9 |
| v2 fixed (B1, B3) | +2.13 | +2.23 | +2.31 | +1.42 | +26.6% | -7.5% | -16.0 |
| v3 published (DIP spread) | +2.42 | +2.46 | +2.88 | +1.79 | +30.8% | -9.3% | -17.1 |
| v3 fixed (B1, B2, B3) | +2.12 | +2.20 | +2.42 | +1.43 | +27.0% | -7.8% | -16.0 |

Leg by leg, Sharpe published -> fixed: ASIA-VXN +0.78->+0.71, R31 +0.53->+0.49, R54 +0.71->+0.71, DIP +1.29->+0.65

## Verdict
BUG — Sharpe +2.42 -> +2.12, % a year +30.8 -> +27.0, max DD -9.3% -> -7.8%, MC DD -17.1 -> -16.0R
רותם מצאתי באג. Sharpe ‏2.42 → 2.12, רווח בשנה 30.8% → 27.0%, DD ‏-9.3% → -7.8%.
