# Book 2 — strategies from the "book of modest strategies" video

Source: a YouTube video (19 Dec 2026 transcript, pasted in the chat) by a trader who builds a "book" of 7 modest
strategies across 5 families and 3 markets (gold, USDJPY, NASDAQ CFDs). He describes the logic but not his settings, and
he promotes a prop-firm coupon, so none of his numbers are taken as given.

| # | His strategy | His numbers (unverified) |
|---|---|---|
| 1 | Gold volatility breakout, long, 3 timeframes | 30 % win, 3:1, +220 % in 6 years at 1 % risk, DD 47 % |
| 2 | The same on USDJPY | ~40 trades a year, DD 4.5 % |
| 3 | Asia range, London breakout (buy stop above the range), out before the NY afternoon | +108 % in 6 years |
| 4 | NY opening momentum: first hour, extreme momentum only, skip stretched moves, flat by the close | PF 2.88, DD 3.5 %, 37 a year |
| 5 | Dip buyer: NASDAQ daily, after a sharp sell-off buy the next open, hold a few days | ~20 a year, smallest earner |
| 6-7 | Front-runners (gold, USDJPY): order just BEFORE an obvious swing level, in the direction of the move into it | his best two |

His lessons: 15 passed Python tests and only 7 survived an MT5 broker tester (swaps, broker price feeds that agreed
only 61 % of the time, real ticks vs 1-minute bars); prop firms detect identical trades across accounts.

`strange7.py` rebuilds all seven with fixed settings chosen before any run (see its docstring) and puts them through our
gates (three periods, t, a coin / mirror baseline, random entries with the same exits). Results: `RESULTS.md`, from
the PC run.
