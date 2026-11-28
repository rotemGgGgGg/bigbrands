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

## All of allo's indicators (test_all.py, Nov 28 2026), Sharpe on % returns, cost 1 pt
Part B - Noise Band (allo settings) + one filter, kept only if it helps 2011-19:
| filter | Sharpe 2011-19 | Sharpe 2020-26 | trades |
|---|---|---|---|
| none | 0.32 | 1.14 | 2841 |
| weekly bias | 0.03 | 0.97 | 1390 (drop) |
| VXN above 1y median | 0.63 | 0.84 | 1453 (kept in-sample, worse out of sample) |
| opening volume high | 0.17 | 0.91 | 1614 (drop) |
| side of 10:00 price | 0.33 | 1.14 | 2771 (no change) |
| side of 4H EQ | 0.32 | 1.15 | 2826 (no change) |
| all kept | 0.58 | 0.85 | 1416 -> worse than no filter out of sample |
Part A - each level alone (avg R, t): every FADE loses in 2011-19 (t -2.7 to -4.1) and mostly in 2020-26;
breakouts are flat to slightly positive: IV Walls break 2020-26 +0.042R t 1.39, Omega break +0.087R t 1.76 (placebo p 0.05),
both ~0 in 2011-19.
Reading: intraday NQ rewards momentum and punishes fading levels. Noise Band without filters stays the best candidate.

## AVP as the base + each confirmation (avp_combos.py)
AVP blue-zone fade alone: 2011-19 -0.096R (t -3.49), 2020-26 -0.089R (t -2.53). Every single confirmation stays negative
in 2020-26 (best: IV Wall near the zone +0.004R, n 326). The "all kept" combination leaves 28 + 7 trades - too few to mean
anything. Conclusion: AVP as an entry does not work, with or without allo's other indicators.
Next: use his levels as TARGETS for Noise Band momentum entries (nb_levels.py).

## Noise Band + allo's levels as targets (nb_levels.py)
Sharpe 2011-19 / 2020-26: base 0.32 / 1.14; first level -1.55 / 1.27; >=0.5 dev -0.09 / 1.30; >=1 dev 0.20 / 1.23;
>=2 dev 0.29 / 1.17. No variant beats the base on 2011-19, so none is selected (the 2020-26 gains are not usable).
Conclusion: none of allo's levels adds value as entry, filter or target. Plain Noise Band remains the model.
Next: the paper's own volatility sizing (nb_sizing.py).

## Volatility sizing (nb_sizing.py)
Sharpe / maxDD% 2011-19 | 2020-26: fixed 1x 0.32 / -14.1 | 1.14 / -13.6; vol 1% cap 4x 0.25 / -15.4 | 1.36 / -6.6;
vol 2% cap 4x 0.22 / -28.4 | 1.37 / -12.6. Worse on 2011-19, so rejected by the rule (2020-26 gains not usable).
Pattern across every test: changes that help 2020-26 hurt 2011-19 - the edge is a post-2020 momentum regime.
Model kept: plain Noise Band, allo settings, fixed size. Next step: live paper trading on MNQ.
