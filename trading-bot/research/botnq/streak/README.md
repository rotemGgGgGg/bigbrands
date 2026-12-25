# Longest winning streak on the range-edge touch, and the OpenMarket indicator

> **Verdict after further checks (24 Dec 2026): version B does NOT hold up. Do not trade it as an edge.**
> B was found on Oct 2023 - Dec 2026. On the years it never saw it loses money. The numbers further down are the fitted period.

| B, distances scaled to the price of NQ, all costs scaled | Trades | Losers | Win rate | Per trade (today's points) |
|---|---|---|---|---|
| Oct 2023 - Nov 2026 (found here) | 502 | 11 | 97.8% | +8.6 |
| 2021 - Oct 2023 | 493 | 17 | 96.6% | -0.5 |
| 2018 - Oct 2023 | 991 | 38 | 96.2% | -1.2 |
| 2011 - Oct 2023 | 2,206 | 110 | 95.0% | -4.2 (22 near-full stops) |
| ES 2011 - Oct 2023, same share of the average day | 2,156 | 124 | 94.2% | -11.9 |
| ES since Oct 2023 | 514 | 25 | 95.1% | -9.8 |

- Scaled by the average daily range instead of price it is worse in the old years (-9.2). Old years before all costs: -1.8 (price), -5.6 (range).
- Break-even loss rate at the old years' loss size: 3.8%; actual 5.0%. Best stretch of 502 trades in the old years: 96.8% and +3.3; 78% of the stretches lose.
- The filters add nothing in the old years: B -7.9 a trade with the real commission, no filters -8.6, other weekdays skipped -7.2 to -9.1.
- Random entries in the same hours and on the same side win 93.5% in the old years (B 94.9%) and also lose. The wide stop and the adds make the win rate.
- `walk.py`: the same kind of search repeated for each year 2013-2025 (26 months to choose, next 12 months to judge). In sample the top 10 lose 0.4-1.5% of trades and always profit;
  in the next 12 months they lose 1.6-3.6% and the average trade is negative in 12 of 13 years. A near-perfect streak is what this search finds in any period.
- Old years are 1-minute bars; on the fitted period bars and ticks agree (+11.3 against +11.2 a trade).

Scripts: `oldyears.py`, `fair.py`, `walk.py`. In `oldyears.py` the commission is not scaled, which is too harsh for ES and the early years: use `fair.py` for those.

Question: which version of "touch of the range high = long, touch of the low = short" gives the longest winning streak over about 3 years
(23 Oct 2023 - 11 Dec 2026), once with a small target and once with a target of 6-10 points. Large stops and adding contracts allowed.

**How:** 1.8M combinations on 26 months of 1-minute bars (`streak_search.py`), 60 picks frozen in `picks.json` (commit 06af871), then judged on a year of
real ticks (`judge.py`). The two versions below were chosen from the frozen list AFTER seeing the tick year, so that year is no longer a clean test of them.

| | A: target 4 | B: target 10 |
|---|---|---|
| Range / entries | 09:00-10:05 New York, first touch until 13:00 | same |
| Filter | no Thursday, only with the 1H structure | no Wednesday, only on the side of the day's direction (edge vs 18:00 open) |
| Stop / adds | 200 points, 1 add 20 points against | 300 points, 2 adds every 20 points against |
| Trades / losers | 397 / 0 | 507 / 7 (98.6%) |
| Longest / average streak | 397 (still open) / - | 167 / 62 |
| Average per trade after costs (first entry 1 MNQ) | +3.89 points, $7.8 | +11.15 points, $22.3 |
| Tick year only | 0 of 133, +3.88 | 3 of 157, +8.46 |
| Full stop costs | about -383 points, $766 = about 98 average wins | about -843 points, $1,686 = about 76 average trades |

**What limits it**
- Same A rules without the filters: 7 losers of 888, and -1.14 points a trade in the tick year. On the 00:00-06:00 range: 6 of 430, -1.15 a trade. The result depends on the filters found in the search.
- A's stop was almost reached: the worst trade was 174 points against the first entry. With a stop of 150 it has a loser, with 100 it has 6, with 60 and no adds 17.
- 0 of 397 is still compatible with a true loss rate of about 0.75% (95%), before counting the search; A breaks even at about 1%.
- Random entries with the same exits also give long streaks (about 60-200): the wide stop and the adds make most of the streak.
- B with a stop of 300 or 400 gave the same trades; 300 is used because it loses less if it is hit.

**Indicator:** `range_streak.wrun.ts`, for a 1-minute NQ1!/MNQ1! chart on openmarket.xyz (Editor, New indicator, replace everything, Run). It is an indicator and not a
strategy because OpenMarket does not backtest strategies on CME charts. Its card counts only the bars loaded on the chart, starting from 0.
Checked: compiled with the plain AssemblyScript compiler (declarations replaced by stand-ins) and compared with the engine trade by trade on the same bars and dates (`check_indicator.py`):
A 397 of 397 trades, 389 with the same points; B 506 of 507 (the indicator has 3 more), 490 with the same points. The differences are trades where one minute bar does not show what came first and the engine uses ticks or
another rule. NOT run in OpenMarket's own editor (it needs the user's sign-in).

Run: `BT_TMP=<scratch>`; `wide/tickcache.py` first, then `streak_search.py`, `judge.py`, `final.py`, `check_indicator.py`.

**Any interval:** `range_streak_history.wrun.ts` (made by `make_history.py` from `final_trades.csv` and `history_template.txt`) places the 507 recorded trades of B on any chart up to 1 day. It does not calculate: nothing after 11 Dec 2026. OpenMarket serves about 10 days of 1-minute bars, 52 days of 5-minute, 2 years 10 months of 1h and more on 4h. `range_streak.wrun.ts` on 5-minute bars gives 12 losers of 499 instead of 7 of 505.

**150K account factory (factory.py, factory_book.py; version B with a 200-point stop, one account at a time, 24 Oct 2023 - 11 Dec 2026).** 507 trades, 9 losers, 2 full stops, +8.89 points a trade.
A full stop costs about $1,088 per MNQ of the first entry (two adds), so 4 MNQ is the largest size at which one stop does not kill a fresh $4,500 account.
MFFU Rapid 150K, first-day start: 4 MNQ = 3 accounts, 23 payouts, $11,270 paid, $9,881 net, but $68 a month averaged over start days, and no payout after June 2025. 3 MNQ = 1 account, 26 payouts, $12,206 net, $202 a month. 10 MNQ = 19 accounts, 33 payouts, $10,129 net, -$83 a month.
The best size in hindsight (31 in the evaluation, 6 funded) made $33,210; sizes chosen on Oct 2023 - Dec 2025 lost $30 to $583 a month in the next year at all three firms. On 2011 - Oct 2023 every size loses at Rapid. The two simulations agree on accounts, payouts and dollars at eight Rapid sizes.

**Bigger targets on B's entry (target_search.py, target_accounts.py, target_area.py; 1-minute bars, 23 Oct 2023 - Nov 2026).** 333 combinations of target 8-80, stop 30-300, adds.
- Target 20 with B's own stop and adds (200, 2 x 20): 37 losers of 494 instead of 9, streak 11-13 instead of 50, worse on accounts. Adds and a big target do not go together.
- The entry beats random entries up to a target of about 30 (95-100 % of random versions); at 40 it is 63-94 %, at 60 nothing is left (20-49 %).
- Candidate for the risky track: target 20-30, stop 50-80, NO adds, at the largest size at which one stop fits (27-43 MNQ on MFFU Rapid 150K). All 12 neighbours pay in both periods, $871 to $2,181 a month over start days. Target 30 / stop 70 / 31 MNQ: 75 accounts, 73 payouts, $113,590 paid, $78,865 net, up to 20 accounts in a row without a payout. Target 35 breaks it.
- Weak points: the points per trade are about zero in the last year (-1.6 to +2.2), so the recent money comes from the account structure; every neighbour loses on 2011 - Oct 2023; it was picked after seeing both periods; no ticks; MFFU price, no payout cap and unlimited repurchases are assumptions.
- factory.py now follows the floor inside a trade (open profit first lifts it); used only when a trade carries its minute path, so factory.json is unchanged.

**MFFU's published fee (fee_check.py, 24 Dec 2026).** The runs above use $1.34 a micro; MFFU's page lists $1.90. Version B, stop 200, 3 MNQ on bars to 27 Nov 2026 (502 trades): $12,736 net becomes $11,815, 28 payouts become 24,
$224 a month averaged over start days becomes $196. Still one account, never burned. The verdict at the top (B loses on the years it never saw) does not change.
