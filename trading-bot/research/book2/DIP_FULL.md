# DIP FULL — every check before the dip buyer may join The Algo (run once)
Code sha256 12327adde395aed7 · gates fixed in the docstring before the run.

Full sample 2012-26: NEW Sharpe +2.19, max DD -8.0% | V3 Sharpe +2.42, max DD -9.3% (book_test.py: FAIL on this DD, on record)

## G1 walk-forward 2016-26 — PASS
NEW +2.15 | V3 +2.38 | chooser +2.38 | 2023-26: NEW +2.01, V3 +2.33
Chooser picked: 2016 V3, 2017 V3, 2018 V3, 2019 V3, 2020 V3, 2021 V3, 2022 V3, 2023 V3, 2024 V3, 2025 V3, 2026 V3

## G2 costs x2 — PASS: NEW +1.79 | V3 +2.04
## G3 one minute late — PASS: NEW +2.04 | V3 +2.28

## G4 paired bootstrap — PASS: V3 beats NEW in 97.9% of 2,000 resamples
## G5 — PASS: V3 bootstrap 5th pct +2.02 | without 2013 +2.29

## G6 Monte Carlo, one-year paths (R; 1R = 0.63% of account) — FAIL
| book | median year | 5th pct year | losing years | median DD | 5th pct DD |
|---|---|---|---|---|---|
| NEW | +39.3 | +14.4 | 0.5% | -8.9 | -15.9 |
| V3 | +43.3 | +15.1 | 0.4% | -9.4 | -17.1 |

## G7 parameter robustness (V3 Sharpe / DIP mean R)
| drop \ hold | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| 1.25 sd | +2.25 / +0.11 | +2.42 / +0.24 | +2.51 / +0.36 | +2.73 / +0.49 |
| 1.5 sd | +2.31 / +0.15 | +2.42 / +0.29 | +2.44 / +0.39 | +2.67 / +0.50 |
| 1.75 sd | +2.22 / +0.09 | +2.27 / +0.18 | +2.26 / +0.26 | +2.48 / +0.40 |
| 2.0 sd | +2.31 / +0.17 | +2.40 / +0.28 | +2.34 / +0.33 | +2.62 / +0.52 |
V3 beats NEW in 16/16, DIP positive in 16/16 — PASS

## G8 ES out of sample — PASS: 289 trades, mean +0.208R, t +2.10 | random 3-day long +0.071R | edge +0.137R

## G9 every period — PASS: 2012-22 NEW +2.25 V3 +2.46 | 2023-24 NEW +2.52 V3 +2.88 | 2025-26 NEW +1.59 V3 +1.79
## G10 beyond R40 — PASS: V3 with DIP off on R40 days +2.48 vs NEW +2.19

## Verdict
| gate | result |
|---|---|
| G1 walk-forward | PASS |
| G2 costs x2 | PASS |
| G3 one minute late | PASS |
| G4 paired bootstrap | PASS |
| G5 bootstrap p5 / without best year | PASS |
| G6 Monte Carlo drawdown | FAIL |
| G7 parameter robustness | PASS |
| G8 ES out of sample | PASS |
| G9 every period | PASS |
| G10 beyond R40 | PASS |

**9/10 gates.** DIP does NOT join The Algo. It stays a shadow leg on paper only.

## סיכום
- 9/10 בדיקות עברו. DIP לא נכנס לאלגו, נשאר רגל צל על נייר.
