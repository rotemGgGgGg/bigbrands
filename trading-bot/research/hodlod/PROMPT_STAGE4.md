# HOD/LOD stage 4: the timing map (spec as received 18 Dec 2026, summarised)

Goal: at what times of day (to 5 minutes) can the HOD/LOD be caught better than chance, and how long must a low/high
hold before it is worth taking? "No time beats chance" is also an answer.

- Split, fixed before any run: discovery = NQ 2011-2022 (sub-periods 2011-19, 2020-22); confirmation = NQ 2023-2026
  AND ES 2011-2026, not loaded until PREREG_STAGE4.md is written.
- Part A: % of days the RTH high / low is first touched per 5-minute bin vs 200 random walks (median, 2.5-97.5 % band);
  flag only if outside the band in both sub-periods; table + PNG.
- Part B1: P(running low is the final LOD | 30-minute window 09:30-15:30 x age 5/10/15/30/60), real vs 200 walks.
- Part B2: buy at the close of the trigger minute (sell for highs), stop L_t - 2 ticks, floor 0.10 ATR, skip > 0.35 ATR;
  exits 2R/3R/5R/10R/hold 15:55; COST and 1.5x COST; one trade per cell per day; random-time twin (same window, day,
  side, stop distance) and walk placebo. 600 cells.
- Qualify (discovery): mean > 0 in both sub-periods, t >= 3.0, >= +0.10R over the twin, >= +0.10R over the walk,
  n >= 150; top 5 by t at most; none -> "no time window is better than chance".
- Part C (qualifiers only, discovery only): gap / ON range terciles, prior day up/down, weekday; a filter counts only if
  the better side is >= 0.15R above the worse with t >= 2; at most 1 per cell.
- Lock: PREREG_STAGE4.md with stage4.py's sha256, the cells, filters and pass criteria, before confirmation; run once.
- Confirmation pass (per cell): mean > 0 on NQ 2023-26 AND ES; pooled t >= 2.0; mean > 0 at 1.5x COST; beats the twin.
- Engine checks: causality (300 samples), planted rule ("the 10:00-10:30 low with age >= 15 is the LOD 70 %").
- Output RESULTS_STAGE4.md: answer in 5 lines at the top, Part A, B1 heatmaps, B2 qualifiers + top 20 by t, Part C,
  confirmation verdicts, and a "not tested, ideas" list. No rule changes after seeing results.
