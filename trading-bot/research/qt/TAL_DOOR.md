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
