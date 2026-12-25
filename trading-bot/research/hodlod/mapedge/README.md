# The map as a filter: does it make money? (25 Dec 2026)
Rules and picks were committed (0ba88b8) before the judge period was opened. Choose 2020 - Jun 2023, judge Jul 2023 - Dec 2026. After costs. **Nothing passes, so nothing goes to TradingView.**

| idea, picked version | judge | against random | walk-forward |
|---|---|---|---|
| 1 NQ: 5-minute close beyond 80, 09:30-10:30, stop .15u, 2R | 92 trades, 34 %, -0.4 pts | beats 57 % | +5.0 pts, t 1.0, beats 80 % |
| 1 ES: touch of 80, 10:30-15:30, stop .4u, 4R | 169, 38 %, -1.3 pts | 43 % | +0.1 pts, 77 % |
| 2 NQ: fade when the map says 90 % | 117, 35 %, -5.1 pts | 23 % | -5.2 pts |
| 2 ES: fade when the map says 95 % | 96, 21 %, -1.9 pts | 9 % | -1.7 pts |
| 3 NQ: 88 passed before 12:00, stop .25u, 4R | 115, 28 %, +15.2 pts, t 1.1 | 94 % | +4.1 pts, 80 % |
| 3 ES: the same version (picked separately) | 114, 22 %, -2.5 pts | 17 % | -1.5 pts |
| 4 NQ bot, filter picked: not past line 64 | losers 7 of 7 stay, total $9,982 -> $6,398 | worse than random skipping | beats 3 % |

- "Break side's extreme under 50 % set" is true at every break by construction. The usable form, the OPPOSITE extreme under 50 %, leaves 10 NQ trades in the judge period, all before 09:30.
- Why weak before 2020: COSTS, not volatility. NQ gross was better before 2020 (+7.2 % of the day's sigma, t 4.0) than after (+4.8 %, t 2.7), but costs ate 4.1 % then and 0.8 % now. A more volatile day does not help. Breaks on days that were quiet until the break did better in both periods on NQ and ES (seen afterwards, not tested as a rule).
- Lead, NOT a result: bot trades only when the map gives the target 93 %+: 364 trades, 2 losers, +11.3 pts, against 507 / 7 / +9.8. It was not the version picked on 2020-2023; the best of 11 filters looks this good on shuffled results in 12 %; on ES it does not improve the average trade. The skipped trades also made money (+6.1 pts, $1,745).
- Judge caveat: 2020-2026 had been seen for the 80 break in `../daymap/trade.py`, and the bot itself was tuned on Oct 2023 - Dec 2026. Gold not run.

Files: `PLAN.md` rules, `eng.py` engine, `ideas.py` choosing, `judge.py` -> `judge.txt`, `bot.py` -> `bot.txt`, `botcheck.py` -> `botcheck.txt`. Set BT_TMP to a scratch folder.
