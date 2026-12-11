# Tal Yitzhak - door + key + compass (pre-registration, 10 Dec 2026, written before any real run)

Source: the user's transcript of Tal (10 Dec 2026): "SSMT alone is a key, a key without a door opens nothing. The quarter
sequence is the door (when), SSMT is the key (direction), the true opens are the compass; liquidity says where."
Why this is NEW: qt/ictq.py (DEAD) tested a different "door" - the signal candle being first or last of its 90-min
sequence. Tal's door is a CHAIN of quarters across adjacent cycles. It was never tested.

Every definition, the one choice (target) and the pass rule are in the docstring of qt/tal_door.py. Summary:
- Ladder month > week > day > session > 90 min, 4 quarters each. Door = >= 3 adjacent cycles in the same quarter now
  (Q4 next to Q1 also links). His example "week 3, Wednesday, New York session = 3, 3, 3" is month Q3, week Q3, day Q3.
- Key = SSMT on the previous quarter of a cycle in the door: NQ takes its high and ES does not (or the reverse) -> short
  NQ; lows -> long.
- Compass = short only above >= 2 of the 5 true opens (each cycle's Q2 open), long only below >= 2.
- Trade NQ at the next 5-min open, stop beyond the current quarter's extreme, flat 15:55, cost 0.5 pt.
- Target chosen on 2012-19 by t: 2R / 3R / the other side of the swept quarter (liquidity).
- Book = door + key + compass. Control = key + compass when that cycle is NOT in a door.
- ALIVE only if all pass: 2020-26 avg > 0 with t >= 2; 2012-19 avg > 0; beats the control by >= 0.05 R in both periods;
  costs x2 still > 0; beats >= 9 of 10 nulls (ES taken from a random other day).
Undefined in the transcript, filled here and owned: month quarters by the week's Monday date (29+ = none), Friday has no
week quarter, the 90-min cycle's quarters are 22.5 min, a quarter's "high taken" is on wicks.
Random-walk check (fake NQ / ES, 2020-26): DEAD as it should be (book -0.150 R vs control -0.163 R, nulls about the same);
the door chains were checked by hand, e.g. quarters (1, 2, 1, 4, 1) -> day, session, 90 min chained through Q4 / Q1.

## v1 result (real data, PC, commit 1e432c7) - DEAD
LIQ target chosen on 2012-19. Book 2012-19 -0.292 R (t -8.07, n 5,999) | 2020-26 -0.031 R (t -0.76, n 5,516). Control
(no door) -0.320 R | -0.079 R. The door helps a little (+0.028 / +0.048 R) but under the 0.05 R bar in 2012-19.
The only pass: the real book beat all 10 random-ES nulls (-0.07..-0.12 R) -> the SSMT key carries information; the cost
on tiny stops (0.5 pt) is what sinks it.

## v2 (pre-registered 10 Dec 2026, before its run) - entry menu, new years only, minimum stop
User: "Tal's entries change between PSP, QT FVG and more" and "only the new years". Changes, all in qt/tal_door.py:
- Entry menu (6): MKT | PSP (NQ / ES close opposite colours) | FVG limit at the near edge | IFVG close-through | CISD |
  FIRST of the four. Window 30 min after the setup; a setup whose stop is hit first is void. x 3 targets = 18 variants.
- Years: CHOOSE 2023-24 (highest t, n >= 100), JUDGE once on 2025-26, 2012-22 information only.
- Minimum stop 0.1 % of price (loop round 49 house rule).
- Null: each of the 10 random-ES runs PICKS ITS OWN best of the 18 the same way; the real 2025-26 must beat 9.
HONEST FLAGS: 2025-26 was seen inside v1's 2020-26 aggregate (-0.031 R); the min-stop rule was added after v1. With 18
variants, the selection-aware null is the guard.
Random-walk check: DEAD (FVG|3R chosen, 2025-26 +0.047 R t 0.58, nulls -0.06..+0.15 R).

## v2 result (real data, PC, commit f4e085e) - DEAD; the door HURT
Chosen FVG 3R on 2023-24 (+0.189R, n 109) lost on 2025-26 (-0.222R, t -1.63); most nulls did better. Without the door the
same entries made +0.12..+0.20R on 2025-26 (CISD 3R t 3.14) but lost in 2012-22 and 2023-24 - found after the fact.

## v3 factory (pre-registered 10 Dec 2026, before its run) - qt/tal_factory.py
User: "all 3 stages work; the question is how to find his method - keep sending huge tests". So: every reading the
transcript leaves open, 1,296 variants = door link (Q4/Q1 or strict) x chain >= 3 / >= 4 x key on any / smallest / largest
cycle in the chain x SSMT on wicks / closes x compass >= 2 / >= 3 / all the chain's true opens x 18 entry-targets.
Choose 2023-24 (highest t, n >= 100), judge 2025-26. Guards: 10 random-ES nulls each run the WHOLE factory and pick their
own best; the real pick must beat 9 of 10 AND the real count of variants positive (t >= 1) in both periods must beat 9 of
10 null counts; costs x2 > 0; judge t >= 2.
Random-walk check: DEAD (judge t 1.20, family 12 vs nulls 1-32). On noise a 73-trade pick passed 3 of 5 checks - so the
minimum was raised from 60 to 100 trades before any real run, and every check must pass.
HONEST FLAG: 2025-26 has been seen twice now (v1 aggregate, v2). Only a forward paper run from Dec 2026 is fully clean.

## v3 result (real data, PC, commit d92cfd7) - DEAD
Pick (link A, chain >= 4, key any, wick, compass 3, MKT 3R): 2023-24 +0.414R t 2.33 n 102 -> 2025-26 -0.030R t -0.21 n 124.
9 of 10 random-ES nulls' picks did better on 2025-26 (+0.04..+0.18R); family 6 vs nulls 4-30. 1 of 5 checks.
Medians by setting on 2025-26: IFVG +0.088R, PSP +0.050R, chain >= 4 +0.043R; full-chain compass -0.103R, MKT -0.142R, FVG -0.159R.
Verdict: no reading of door + key + compass from the transcript beats NQ with ES from random days. Closed unless Tal's own
trades (date, time, side) become available - then reverse-engineer them as in botnq/.

## v4 factory (pre-registered 10 Dec 2026, before its run) - qt/tal_factory2.py
User: "make the code trade like a trader in hindsight; the secret is in the three things; search a lot". Three things v3
never looked at: (1) the chain's QUARTER NUMBER (his example is Q3; QT: Q2 manipulation, Q3 distribution); (2) a trader's
entry - a 1-min market-structure shift after the SSMT (close beyond the leg start before the SSMT extreme), market or a
limit at the displacement's last 1-min FVG; (3) "liquidity says where" - target the nearest untaken opposite
previous-quarter level of ANY cycle >= 2R away. 2,880 variants (details in the docstring). Choose 2023-24, judge 2025-26,
confirm 2016-22 (information). Same selection-aware null and five checks as v3.
Dropped after v3 (owned): MKT and FVG entries and the strict link - the worst in v3.
Random-walk check (fake NQ / ES): DEAD (pick judge -0.136R; nulls' picks -0.19..+0.17R).

## v5 event study (pre-registered 10 Dec 2026, before its run) - qt/tal_events.py
Question changed from "does a rule make money" to "does Tal's SSMT mark the turn" - what a trader in hindsight relies on.
Every SSMT event (any cycle, wick / close, door or not, compass or not), from the next 5-min open with the stop beyond NQ's
quarter extreme: HOLD = the stop never touched before 15:55; REACH3 = 3R before the stop. No costs (information only).
160 groups = door x chain quarter 1-4 x cycle x wick / close x compass. 10 random-ES nulls. A group is flagged if it beats
all 10 nulls in BOTH 2023-24 and 2025-26 (n >= 50 each); chance ~1/121 per group; family binomial p < 0.01 = information.
Tal's claim in this language: door + compass groups flagged, no-door groups not; pooled door vs no-door hold rates shown.
Random-walk check: 1 of 68 usable groups flagged, p 0.43 -> no more than chance, as it should be.

## v4 result (real data, PC, commit 42e7be5) - DEAD
Pick chain >= 3, Q1, key any, wick, compass >= 3, MSS 3R: 2023-24 +0.193R t 1.42 n 144 -> 2025-26 +0.042R t 0.33 n 153;
2016-22 -0.068R. Beat 9 of 10 null picks, but family 17 vs null families 18-116: random ES gives MORE variants that hold
in both periods than the real ES. Medians: LIQ target -0.239R on 2023-24 then +0.256R on 2025-26 (a regime flip, not an
edge); MSS / MSSFVG entries no better than the 5-min ones; Q2 chains (the "manipulation") the worst on 2025-26 (-0.133R).

## v5 result (real data, PC, commit 4525d82)
HOLD: 0 of 35 usable groups beat the nulls (p 1.0); pooled real hold rates sit BELOW the null means in every period, door or
not (2025-26 door 0.135 / no door 0.122 vs nulls 0.150 / 0.145). REACH3: 8 of 35 groups beat all 10 nulls in both periods
(chance ~0.3, p ~0) - real information - but 6 of the 8 are no-door groups, mostly the 90-min cycle; 2016-22 is mixed;
the lift is +0.02..+0.06 in the 3R rate (about +0.1R gross a trade), and v2's no-door 3R rows (MKT 2023-24 -0.127R, CISD
-0.029R after the 0.5 pt cost) show the cost on small stops eats it.
Reading: the real SSMT comes before bigger moves (more 3R AND fewer clean holds) - volatility, not a reliable direction; the
door adds nothing. CLOSED on data: Tal's words give a small, real but untradable signal. Reopen only with Tal's own trades.

## v6 volatility bracket (pre-registered 10 Dec 2026, before its run) - qt/tal_vol.py
Built on v5's one real finding: the real SSMT comes before bigger moves in BOTH directions. So trade the expansion, not a
side: after the first wick SSMT of a quarter (day / session / 90-min cycle), a breakout bracket on NQ's last 15 / 30 / 60
minutes (stop = the other side of the box), exit 1R / 2R / 60 minutes. 27 variants. Controls: the same bracket at the same
minute of the previous session (no SSMT) must be beaten by 0.05R in both periods; 10 random-ES nulls pick their own best.
Choose 2023-24, judge 2025-26, 2016-22 information. Cost 0.5 pt, box >= 0.1 % of price.
Random-walk check: DEAD (chosen -0.065R on 2023-24; 4 of 5 checks fail).

## v6 result (real data, PC, commit 77a8942) - DEAD
Pick 90-min, box 60, 2R: 2023-24 +0.035R t 2.66 | 2025-26 +0.025R t 1.91 (9,127 trades) | 2016-22 -0.001R. The same bracket
at the same minute with no SSMT: +0.008R / +0.026R - no difference on 2025-26; 4 of 10 nulls' picks did better. The v5
volatility lift does not survive as a trade. Tal closed on data (v1-v6).
