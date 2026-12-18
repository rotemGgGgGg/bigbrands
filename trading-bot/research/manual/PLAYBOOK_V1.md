# Manual playbook v1: RDM direction + deep pullback entry (locked 18.12.2026)

The idea combines the two signals that keep recurring across all the research:
- **Morning momentum, RDM (live):** gives the DIRECTION.
- **Deep pullback after a sweep:** gives the ENTRY.

Discretion is allowed ONLY where marked [D]. Everything else is fixed. Rules are not changed until 100 replay trades are done; any change after that is v2, tested on new days.

Market: NQ/MNQ. Times: New York (Israel = NY + 7h).

## 1. Signal at 09:45 NY (fixed)
- **Yesterday's candle:** the RTH close (16:00) vs the RTH open (09:30), giving UP or DOWN.
- **Today:** price at 09:45 vs the 09:00 open, giving UP or DOWN.
- **If they DISAGREE,** the direction is today's direction. **If they AGREE,** there is no trade today: close the chart.
- **Skip** FOMC days.

## 2. Waiting for the pullback, 09:45-12:00 (fixed frame, [D] inside)
For a long; mirror everything for a short.
- **[D] Sweep:** price takes out a visible swing low that formed after 09:00, against the direction.
- **[D] Reclaim:** a 5m candle closes back above the swept low. You decide which sweep is clean enough to take.
- **Entry:** market at the close of the reclaim candle.
- **Stop:** below the sweep extreme minus 2 ticks.
- **Stop size limits:** min 0.10 ATR, max 0.35 ATR, where ATR = 14-day daily ATR known at the open. A stop under the minimum is widened to the minimum. A stop over the maximum means no trade.
- **Deadline:** no entry after 12:00. If no setup has come by then, the day is NO TRADE.
- **Limits:** one trade a day at most. No re-entry after a stop.

## 3. Exit (fixed, so the test measures the entry only)
- **Target:** 10R or 15:55, whichever comes first. No moving the stop and no early exit.
- **Cost:** 1 NQ point per round trip, subtracted in R (1 / stop in points).

## 4. Journal: one row per SIGNAL day, including skips
Columns:
- day_id
- direction
- traded? (Y/N) and the skip reason
- sweep level, entry, stop, stop in ATR
- confidence 1-3 [D]
- one-line reason
- screenshot taken BEFORE entry (file name)
- result R

## 5. Baseline (computed by script, not by hand)
The baseline is RDM 1:10 on the same signal days, with fixed rules:
- **Entry:** market at 09:45.
- **Stop:** 0.15 ATR.
- **Exit:** 10R or 15:55.
- **Cost:** the same.

The same script also scores the 0.25 ATR runner variant. Reference numbers are in research/allo/CONVEX_RESULTS.md: 2020-26 +0.34R (t 3.1), 2012-19 -0.02R, worst losing streak 34.

## 6. Pass rules (decided now, before any replay)
Judge after 100 trades:
1. **Main:** the playbook's mean net R per trade is ≥ 0.15R above the baseline's mean on the same signal days, and the playbook mean is > 0 with t ≥ 1.65.
2. **Filter check:** the baseline R on days you TOOK is higher than the baseline R on days you SKIPPED. This shows your filter picks better days.
3. **Dose (supporting):** confidence-3 trades average more than confidence-1 trades.

**Early stop:** after 40 trades, if the mean is below -0.30R, stop and review.

Results:
- **Rule 1 passes:** your discretion adds value. Next step is paper trading in real time.
- **Rule 1 fails, rule 2 passes:** you pick days well but your entry hurts. Try the baseline entry on the days you pick.
- **Both fail:** trade the baseline, or nothing.
