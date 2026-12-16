# BOT NQ loop state

Goal: code that reproduces his 21 trades (trades_fixed.csv) one-to-one - right side, within 3 min of his window,
within 12 pts of his price - with about 2 signals a day. Scorer: bot_rule.score (hits, signals, random-twin p).

## Best so far
- Fingerprint (not yet a rule): 13/21 entry minutes break the prior-30-min range in the trade direction (p 2e-8),
  1H MSS direction agrees in 10/11 taken breaks (91% vs 55%), exits +10..+20 within ~1 min in 21/21.
- As a firing rule, best = 2/21 hits at 3.4 signals/day (loop_grid1, p 0.005) -> nowhere near.
- Best ceiling: 2m bars, close entry, every fresh 30-min break in his windows: 10/21 at 19.5/day;
  best trade-off so far 6/21 at 6.5/day (2m N60 + day + week + ES co-break). Target 21/21 at ~2/day.

## Done
1. loop_grid1 (162 rules: N 15/30/60 x bias none/15m/1H x pick first/second/all x entry level/close/fvg x 1-2 per window,
   windows 05:30-07:30 + 09:25-12:35 NY): max 2/21 hits. p<0.01: 1 rule (luck ~1.6). Nothing.
2. Ceiling test (every fresh break 04:00-16:00 NY, no pick limit): level 5-6/21, close 6-8/21, fvg 0/21.
   -> even firing on EVERY fresh break, at most 8/21. The 'fresh break minute' is not his entry mechanism:
   his entries sit 1-15 min after a break, often at a pullback price (16.11: break 14:04-14:05, entry 14:06 at 27,683,
   21 pts above the low, inside the 1m gap 27,682.5-27,693.75). The 'fvg' mode found 0 because it only looked for a gap
   at the fresh-break minute; the gap forms 1-2 minutes later.

3. Pullback after a break (signals_pb: first 1m/2m gap formed after a fresh break, limit near edge / mid, 24 variants):
   ceiling 3/21 at 16-29 signals/day. Worse than firing at the break. (16.11 shows why: he used the SECOND gap of the leg.)
4. Retrace into the newest 1m gap (signals_gap: every fresh gap, first touch within W, filters: fresh 30-min break in the
   last 15 min, 1H bias): ceiling 6/21 at 33-126 signals/day; best p 0.03 (G3 W10 K15, 48/day). Not a rule.

## Reading of 1-4
No entry mechanism tried reaches more than 8 of his 21 (time +-3 min AND price +-12 pts), even with no selection at all.
Either his entries come from something not yet modelled, or the read prices/minutes carry errors larger than the
tolerance. Next: separate the two - score on time + side only (price ignored) to see the ceiling without price error.

4b. Time-only diagnosis (side + minute only, price ignored - a diagnostic, NOT the hit definition): 'some minute
    breaks the 30/60-min range his way within +-3 min of his entry' = 19/21 (1H bias: 14/21). With the price
    condition the same mechanism reaches 8/21 -> he enters around break minutes but at prices 12+ pts away from the
    break bar's close (pullbacks inside the move). The selection problem is the real one: ~136 break minutes a day.

4c. Rank of his entry minute among the ~21 same-side break minutes within +-60 min (17 trades): range, volume,
    10-min run, minutes since the opposite break, distance past the level -> all typical (median percentile 0.42-0.61).
    Only 'streak' stands out: his minute is the FIRST minute of a run of breaks (median streak 0) - i.e. a fresh break,
    already used. Nothing in the 1-minute NQ tape picks his break from the others.
5. Time anchors (first fresh break after 06:00 / 06:30 / 07:00 / 05:45 and 09:30 / 10:00 NY; N 15/30; bias none/15m/1H;
   entry close/level): no variant reaches 3/21.

6. SMT with ES (loop_6_smt.py, ES 1m from the PC): at his 11 taken 30-min breaks vs the other breaks.
   smt_top (NQ swept the 60-min extreme, ES did not) 9% vs 27%; smt_any 27% vs 39% -> his breaks are LESS often SMT
   setups than the others. SMT is not his selector.
   Side finding: ES also breaks its own 30-min level within +-2 min on 11/11 of his breaks (vs 78% of the others).
   As a filter on top of day&week: 64 -> 51 breaks, keeps 9/9, precision 14% -> 18%. A small, real cut, not a rule.

7. Where his printed price trades (loop_7_fill.py, 1s bars): all 21 prices trade inside his window +-3 min, so the reads
   are physically possible. Max adverse in the next 120 s up to 54 pts (19.11 short) -> far stop or scale-in.
8. Which level is his price? (loop_8_level.py; distance to the nearest level vs every 1m close in +-10 min)
   1m swing: median pct 0.57, 9/21 within 3 pts | open 1m FVG edge: 0.48, 3/21 | open 5m FVG edge: 0.29, 1/21 |
   prior 30-min high/low: 0.90, 5/21.
   -> He does NOT enter at FVG edges (chance level or worse) - the MMXM 'limit at the FVG' entry is not what the bot
   does. His price hugs the broken 30-min level (already known) and, weaker, a recent 1m swing.

9. Break rule on 2m / 3m / 5m bars (loop_9_tf.py, loop_9_tf.csv; 96 variants): 2m bars + close entry is the best
   family. Every fresh 2m break of the prior 30 min inside his windows = 10/21 at 19.5/day (1m ceiling was 8/21).
   9b filters (loop_9b.py) on that set:  none 10/21 @19.5/day | ES co-break 10/21 @16.2 | day 9/21 @12.6 |
   N60 day 8/21 @9.2 | N60 day+wk+ES 6/21 @6.5. Every cut removes his trades almost as fast as the others.
   With pick=1/2 per window (~1.6-1.9/day): 2/21. The selection problem is unchanged; only the ceiling moved up.

10. MMXM stage 1 as the selector (loop_10_htf.py): break came after price traded into an unfilled opposite 15m/1H/4H
    FVG in the last 3/6/12 h. his vs others: 15m 91% vs 89% | 1H 64% vs 69% | 4H 55% vs 55%. HTF-gap reactions
    are present before almost every break on these days, so they do not pick his. With day&week: precision 13-15%.

User fact (03.12): one bot alert = one trade; there are no alerts he skips. -> the bot is mechanical; the 'he picks by
eye' explanation is dropped. Stories may still be winners-only (100% shown).
11. Winners-only sample? (loop_11_winners.py, 2m break set, TP before SL on 1m): matched signals win 89-100%, extras win
    62-75%. Keeping only winners: 10/21 at 12.7/day. Posting bias alone does not explain the selection.

## Queue (next first)
4c-done. Selection among break minutes inside +-15 min windows: rank his entry minute vs the other break minutes of the
    same hour by bar range, volume, 10-min run, minutes since the opposite break, distance to the 30-min mid.
10. Scale-in model from 1s data: first entry, add at +X against, exit at +10..20 from the average.

12. mimic_factory.py (16 Dec 2026): 7.07 M rules (AND of up to 5 of 62 features) on 11,280 minute x side events.
    Best at his rate: 5/21 at 1.9-2.5/day (bigvol + fresh 2m break + 15m MSS). With a 15-min cooldown:
    8/21 at 5.8-7/day = 1m gap in the last 3 min + 10-min move > 2 ATR + pullback candle after a fresh 30-min break
    + NQ leading ES (his style: the pullback inside a fast leg). Fake lists (times moved, K<=3): real beats 100 % at
    every rate (real 4-9 vs fakes' max 2-6) -> his trades are not random minutes. But chosen on 16-20 Nov the best
    rules hit 1/10 of the unseen 23 Nov - 2 Dec trades -> the style is real, the selection is still not found.
