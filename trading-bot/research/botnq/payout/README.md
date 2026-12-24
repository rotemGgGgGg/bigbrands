# Prop payout system: which version withdraws the most money (24 Dec 2026)

Measure: money withdrawn after the split minus every evaluation bought, per month, one account at a time. Not bot profit.

## Result
1. **No version found that can be expected to pay.** The best of 3.67 million combinations per account made $2,890 a month on the selection years (Rapid 50K)
   and lost $85 a month on the tick year. Four of the six account picks lost there; the two that gained (Rapid 100K / 150K, $823 / $1,556) go below zero with an entry 1 point worse.
2. **Eliav's own shape (+4 target, 60 stop) pays only with a perfect fill.** Filled at the exact tick that touches the level, it makes $324 to $2,121 a month on every account.
   With the fill 10 to 100 milliseconds later the average trade falls from $3.77 to $0.20-0.87 (not distinguishable from zero) and all six accounts lose money (latency.txt).
   At 0 ms half of the winners finish in under one second: the target is reached inside the same burst that fills the entry.
   A real stop order is filled inside or after that burst, so 0 ms is a best case, not an expectation. The true fill lies somewhere between; only live fills can tell.
3. **The money does not come from the prop structure either, at MFFU's list prices.** Random and fixed-hour entries with the same target, stop and size lose
   $391 to $1,641 a month. Given their own search they choose not to trade (1-3 micros, only the first fee is lost).
   So with a perfect fill the entry does add something, and that something is the first instant after the touch.
4. **It is also the behaviour MFFU bans**: HFT, and using tight brackets to profit from missing slippage on simulated fills. No minimum trade time was found.
5. This also corrects the tick tables in HANDOFF_ELIAV.md: they fill at the touching tick, so their profit has the same weakness.

## Limit order at the edge instead of a stop order (limit_fill.py, limit_fill.txt; Rapid 50K / 150K, Pro 50K, +4 / 60)
A buy limit cannot rest at the range high while price is below it, so two orders were tested: **follow** (his direction; the touch arms a limit
that fills when price returns to the edge) and **fade** (a limit that truly rests at the edge, opposite to his trades).
- **Tick year: all 18 account results lose** (2 orders x 3 fill rules x 3 accounts). Follow, points a trade after commission: +0.64 filled on the touch,
  +0.18 one tick beyond, -0.16 two ticks beyond (none distinguishable from zero). Fade: -1.5 to -1.6.
- **38 months: an estimate, not a measurement.** One-minute bars cannot order the events around the entry, and the answer runs from -4.7 to +0.8 points
  (follow, touch) depending on that order. The share between the ends was set so the bars equal the ticks on the tick year. Follow then gives $316 / $669 / $79 a month
  on the touch, $194 / $413 / $24 one tick beyond, $57 / $55 / -$56 two ticks beyond. It sits at the kind end of the range, and includes the tick year.
- The verdict stays: the more realistic the fill, the closer to zero or below. Only seconds or ticks for 2023-2025 (a paid download) would settle the earlier years.

## Lone peak or plateau
Combinations within 10 % of the best on the selection years: 16 (Rapid 50K), 54, 37, 44, 26, 23, of 3,674,160 each. A handful, so mostly luck, and the tick year agrees.

## What to know about the numbers
- Start days overlap. "53 % first payout" is a few long-lived accounts seen from many start days, not hundreds of independent accounts.
- That his bot did well on the tick year was known before this round, so his row is weaker evidence than the frozen search pick.
- latency.py and his.mjs were run after the judgement. They choose nothing; they test the frozen row.
- Inside a losing trade the best open profit is taken first; inside a winner the open loss first. Pass and payout are decided at the end of the day.
- Not modelled: resets (no price published), MFFU's risk reviews, the live stage, several accounts at once.

## Rules (rules_mffu.json, read 24 Dec 2026; corrections from the dashboard: rules_user.json)
Edge Lab > Prop Hunt > Account rules shows every number with its source. After a correction run search and judge again.
| question | answer |
|---|---|
| Trades of seconds | HFT is banned; no minimum time found. A 2024 MFFU post against micro scalping is known only from a search summary |
| Bots | allowed with your own settings |
| Same bot on several accounts | NOT FOUND |
| Most funded accounts | Rapid 3 (5 with a daily loss limit; MFFU's pages disagree), Pro 1 per size |
| Most evaluations | NOT FOUND |
| Still open | reset price, a cap on a Rapid payout, whether the buffer itself can be withdrawn, 100K / 150K prices (third-party only) |

## Files
gen.py (trades), sim.mjs (search, judge), picks.json (frozen before the tick year), results.md, his.mjs / his.md, latency.py / latency.mjs / latency.txt,
durations.py, check_engine.py (a second implementation in Python: 400 random cases, 0 differences).

    python make_rules.py; python gen.py bars; python gen.py ticks 0..3; python gen.py join; node sim.mjs search; node sim.mjs judge
