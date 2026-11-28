# allo's chart indicators - how each one is rebuilt (indicators.py)
| on his chart | rebuilt as | source / confidence |
|---|---|---|
| AVP Zones | blue = previous close +/- band; ladder = previous VWAP +/- k*S | decoded from his charts (certain for blue) |
| Noise Bands | Zarattini-Aziz-Barbon noise area, his inputs (N 14, k 1, gap-adjusted, 30-min checkpoints, stops 0.25/1.5, exit 15:45) | his settings screenshot (certain) |
| IV Walls | open x VXN(prev close) x sqrt(1/365) x {0.5, 1, 1.5, 2} | IV Walls+ / Omega "textbook" walls (likely) |
| IV Walls (Omega indicator) | open +/- 75th percentile of the last 20 days' max excursion from the open | Omega IV Walls indicator page (likely) |
| GexSuite EOD Levels | put/call walls and gamma flip from QQQ open interest (avp_gex.py) | matched his Oct 29 chart for 2 levels (certain); [+] strikes not reproduced |
| 10AM Dist | price at 10:00 +/- 50/75/90th pct of past post-10:00 excursions | invented from the name (guess) |
| 4H EQ | midpoint of the last finished 4-hour block (02-06, 06-10, 10-14 NY) | common ICT "4H equilibrium" (likely) |
| Vol | opening 30-minute volume vs its 20-day median | guess |
| Weekly bias | last week's close vs its open | his "Weekly bias" panel (guess at the rule) |
| SpreadMonster | not rebuilt - nothing public under this name | - |
Sources: omegatoolkit.com/learn/iv-walls, omegatoolkit.com/indicators/iv-walls, tradingview.com/script/WTkVyB4Y-IV-Walls/,
tradingview.com/script/xTNdhGBc/ (4H midpoints), id.tradingview.com/script/bJO4wm78-10-AM-Candle-Levels/.
