# Noise Band (intraday momentum, Zarattini-Aziz-Barbon 2024) on NQ, Databento 1-minute, 2011-2026 - Nov 28 2026
Settings not tuned: N=14 sessions, k=1, gap-adjusted reference, 30-min checkpoints, flat 15:45. Two stop models:
the paper (trailing max(band, VWAP)) and allo's (fixed 0.25 long / 1.5 short x band deviation).

| | paper | allo |
|---|---|---|
| 2011-2019 Sharpe / t ($, 1 pt cost) | 0.57 / 1.68 | 0.49 / 1.45 |
| 2020-2026 Sharpe / t | 1.18 / 3.08 | 1.23 / 3.22 |
| 2011-2026 Sharpe / t | 0.86 / 3.39 | 0.88 / 3.47 |
| % of NQ, all years, cost 1 / 2 / 3 pt: Sharpe | 0.76 / 0.24 / -0.28 | 0.73 / 0.35 / -0.02 |
| after publication (Jun 2024+, 618 days), cost 1 / 2 / 3 pt: Sharpe | 1.32 / 1.21 / 1.10 | 1.37 / 1.30 / 1.23 |
| max drawdown, 1 NQ, cost 1 pt | -$43.8k | -$35.1k |
| longs only / shorts only, Sharpe (all years) | 0.89 / 0.25 | 0.90 / 0.22 |
Per year, % of NQ (allo): 2018 +23%, 2021 +5%, 2022 +22%, 2023 +17%, 2024 +15%, 2025 +11%, 2026 +10%;
2011-2017 and 2019-2020 near zero or negative.

Reading: a real effect in volatile regimes (2018, 2021-2026), robust to 3 pt costs after publication because NQ points
are larger now; weak in calm 2011-2017 where 2 pt costs erase it. Regime dependence is the main risk.
Next: realistic costs (commission + 1 tick each side ~ 0.75 pt), MNQ/prop sizing, a volatility-regime filter chosen on
2011-2019 only, then a forward paper test.
