# Order flow - pre-registration (written 2026-12-09, BEFORE any order-flow data exists on any machine)

Why now: every rule tested so far used 1-minute OHLCV. "Delta" there was an approximation (quant_loop H1: rejected).
Real order flow = who hit whom: every NQ trade with its aggressor side (Databento GLBX.MDP3 `trades`, field `side`).
Data: of/of_fetch.py -> $EDGE_DATA/databento/NQ_of_<year>.npz, one row per minute: buy volume (buyer aggressed),
sell volume, trades, large-lot buy / sell volume (size >= 10 contracts). The sign of `side` is checked on the data
itself (minute delta must correlate positively with the minute's price change) before anything is built on it.

## Hypotheses (fixed now; NQ RTH 09:30-15:55; cost 1 pt; choice on the first half of the years, judge on the second;
## battery-style checks: years up, control, costs x2, 1 min late; ES not available -> sister check skipped unless bought)
O1 DELTA DIVERGENCE AT THE EXTREME: price makes a new session high (low) after 10:00 while the cumulative delta since
   09:30 is BELOW (above) its value at the previous session high (low) -> fade at the next minute; stop 1 tick beyond
   the new extreme; target the VWAP; flat 15:55. Control: the same new extremes WITH confirming delta.
O2 ABSORPTION: a minute in the top 1 % of volume of the last 20 sessions whose range is in the bottom third, at a
   session extreme -> fade; same stop / target. Control: high-volume minutes with a normal range.
O3 STACKED IMBALANCE CONTINUATION: 3 consecutive minutes with buy / sell >= 3 (or <= 1/3) and price moving the same
   way -> go with it, hold 30 min; stop at the start of the 3 minutes. Control: 3 same-direction minutes without the
   imbalance.
O4 OPENING DRIVE DELTA: delta 09:30-09:45 in its top / bottom 20 % (20-session window) -> trade that side 09:45 ->
   15:45 with RDM's 1 % stop. Control: the price move 09:30-09:45 alone (is delta more than price?).
O5 TRAPPED BREAKOUT: a break of the overnight high (low) with that minute's large-lot delta in its top 5 % that is back
   inside the overnight range within 15 minutes -> reverse; stop beyond the breakout extreme; target the overnight
   midpoint. Control: breakouts that fail without the large-lot burst.
O6 BIG TRADES AT VALUE (added 2026-12-09, still before any order-flow data exists; the user's description of a
   trader's method: "big trades and value areas". His exact rules are not known, so this is our own fixed version):
   value area = the previous RTH session's 70 % volume area from its 1-minute volume (VAH, VAL, POC).
   09:45-15:30, the FIRST touch of VAH or VAL that day. Signal: in the touch minute and the 2 minutes after it,
   large-lot volume (lots >= 10) AGAINST the move dominates: at VAL lbuy - lsell >= 2 x its 20-session median of
   |lbuy - lsell| (mirror at VAH) -> fade back into value at the next minute's open; stop 10 pt beyond the level;
   target the POC; flat 15:55. One trade per level per day.
   Variants (chosen on the first half only): lot size >= 10 or >= 20; window 1 or 3 minutes -> 4 variants.
   Controls: (a) the same first touches with no large-lot condition (is it just value-area mean reversion? That was
   already tested on 1-minute bars and died); (b) touches where the large lots go WITH the move.
   If his real rules turn up (video, screenshots), they are written here as O7 before they are run; O6 is not edited.
O7 VALUE-AREA EDGE, ABSORPTION, THEN THE PUSH (added 2026-12-09; the method as the user described it on his first
   Replay trade: "VAH / VAL zones and absorption": price came down to VAL, sellers hit it with big lots (60, 30, 40
   contracts) and price did not go lower, then a push up, entry on the push, add on the retest of VAL, out near the high).
   Value area as in O6 (previous RTH session; on his chart it is drawn by hand over a chosen range: that choice is
   discretion and is not tested here). 09:30-15:30, VAL (mirror at VAH):
   - zone: price trades within 2 pt of VAL; the absorption window is the 5 minutes from that first touch;
   - absorption: large-lot SELL volume in the window >= 2 x its 20-session median for 5 minutes, AND the window's
     low is no more than 2 pt below VAL (they sold big and price did not go);
   - trigger: the first minute in the next 30 that closes above the window's high -> long at the next minute's open;
   - stop 1 pt below the window's low; target the opposite edge (VAH); flat 15:55. One trade per edge per day.
   Variants (first half only): lot size >= 10 or >= 20; target VAH or POC -> 4 variants.
   Not tested: adding on the retest and "strong price action, so more contracts" (his discretion; judged by a trade log).
   Controls: (a) the same touch + push with no absorption condition; (b) the trade with the side of every print
   flipped at random (placebo, as for all).
PLACEBO for all seven: the same rule with the side of every trade flipped at random (keeps volume, removes who
aggressed). If the placebo works as well, order flow added nothing.
A hypothesis is kept only if it passes its gates AND beats its placebo. Seven tries -> expect ~0.35 false passes at
p 0.05; the bar is the loop battery (t >= 3), not p 0.05.
