# C28 Donchian / Turtle (from the hooper.algo.fxx reel) - exact rules, no tuning

Rules: daily bars; channel = prior 20 bars' high/low (breakout bar excluded); a CLOSE outside -> market entry next open;
stop 3 x ATR(14); risk 1%; one position per market; no target; at +1R stop to break-even, then 2 x ATR trail.
Engine tests 11/11 (`test_c28.py`): entries, gap fills, break-even + trail, shorts, cost, shuffle; null calibrated on 60
random walks (8% at p <= 0.05; planted momentum found, p 0.01). Null = the same daily bars in shuffled order.

## Crypto (Binance daily, run in the cloud 2026-11-30, cost 0.1% round trip)
| coin | trades | win | avg R | t | p vs shuffled | 2020-26 avg R |
|---|---|---|---|---|---|---|
| BTC | 87 | 52.9% | +0.096 | 0.74 | 0.154 | +0.031 |
| ETH | 83 | 55.4% | +0.222 | 1.62 | 0.040 | +0.166 |
| BNB | 81 | 58.0% | +0.340 | 2.33 | 0.020 | +0.263 |
| SOL | 57 | 63.2% | +0.278 | 1.82 | 0.020 | +0.278 |
| DOGE | 61 | 62.3% | +0.357 | 2.03 | 0.060 | +0.340 |
| ADA | 81 | 53.1% | +0.153 | 1.13 | 0.060 | +0.116 |
| XRP | 43 | 55.8% | +0.093 | 0.59 | 0.169 | +0.189 |
| LTC | 61 | 55.7% | +0.061 | 0.46 | 0.169 | -0.011 |
Basket (1% each): 554 trades, win 56.7%, +0.202R, payoff 1.12, CAGR 12.5%, max DD -19.4% over 9.1 years.
Per year (R): 2017 +5.8, 2018 +8.0, 2019 +18.2, 2020 +34.8, 2021 +39.7, 2022 -0.3, 2023 +2.3, 2024 +7.5, 2025 -9.6, 2026 +5.8.
Caveats: 2020-21 made ~2/3 of it; 2022-26 is ~+0.02R/trade (flat). Coins move together, so the basket t (3.9) overstates
the evidence. Coins picked as today's big names = survivorship bias. All 8 beat their shuffled twins on average (trend
persistence in crypto looks real), 3 of 8 individually at p <= 0.05.
## NQ (Databento daily, back-adjusted, run on the user's PC 2026-12-01, cost 1 pt)
121 trades 2011-01..2026-11 | win 51.2% | -0.024R | payoff 0.90 | PF 0.95 | t -0.26 | CAGR -0.2% | max DD -7.5%.
2012-19: 67 tr, -0.097R, PF 0.82. 2020-26: 54 tr, +0.066R, PF 1.16, t 0.49. Shuffled twins +0.031R -> p 0.682.
Verdict: no edge on NQ - the rule does not beat the same bars in shuffled order. (Not moved to the graveyard; user's call.)
FX / gold: not run - c28 found no duka/*.npz under EDGE_DATA on the PC.
