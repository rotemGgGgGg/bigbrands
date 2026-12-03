# BOT NQ loop state

Goal: code that reproduces his 21 trades (trades_fixed.csv) one-to-one - right side, within 3 min of his window,
within 12 pts of his price - with about 2 signals a day. Scorer: bot_rule.score (hits, signals, random-twin p).

## Best so far
- Fingerprint (not yet a rule): 13/21 entry minutes break the prior-30-min range in the trade direction (p 2e-8),
  1H MSS direction agrees in 10/11 taken breaks (91% vs 55%), exits +10..+20 within ~1 min in 21/21.
- As a firing rule, best = 2/21 hits at 3.4 signals/day (loop_grid1, p 0.005) -> nowhere near.

## Done
1. loop_grid1 (162 rules: N 15/30/60 x bias none/15m/1H x pick first/second/all x entry level/close/fvg x 1-2 per window,
   windows 05:30-07:30 + 09:25-12:35 NY): max 2/21 hits. p<0.01: 1 rule (luck ~1.6). Nothing.
2. Ceiling test (every fresh break 04:00-16:00 NY, no pick limit): level 5-6/21, close 6-8/21, fvg 0/21.
   -> even firing on EVERY fresh break, at most 8/21. The 'fresh break minute' is not his entry mechanism:
   his entries sit 1-15 min after a break, often at a pullback price (16.11: break 14:04-14:05, entry 14:06 at 27,683,
   21 pts above the low, inside the 1m gap 27,682.5-27,693.75). The 'fvg' mode found 0 because it only looked for a gap
   at the fresh-break minute; the gap forms 1-2 minutes later.

## Queue (next first)
3. Entry = pullback after a break: after a fresh break in the bias direction, wait for the first 1m FVG that forms
   in the next 1-5 min, limit at its near edge / mid, fill within 10 min. Ceiling first (no pick limit), then selection.
4. Same on 2-minute bars (most of his story charts are 2m) - gaps and swings on 2m.
5. Time anchors: a trade forced near 07:00 NY and 10:00 NY (his 'BOT NY' alerts at 10:00 / 10:05): which setup is
   active at those minutes on each day.
6. SMT with ES on the same days (needs ES 1m dump from the PC: dump_nov.py with EDGE_SYMBOL=ES).
7. Scale-in model from 1s data: first entry, add at +X against, exit at +10..20 from the average.
