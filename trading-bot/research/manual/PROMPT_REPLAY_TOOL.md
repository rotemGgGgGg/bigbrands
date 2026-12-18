# Prompt: build a blind replay tool + scorer for research/manual/PLAYBOOK_V1.md

Read research/manual/PLAYBOOK_V1.md first. It is locked: do not change its rules. Build the tools a human needs to replay-test it blind. Put everything in research/manual/.

## 1. Day list (make_days.py)
- Use Databento NQ 1m data, 2014-2026. Find every RDM signal day using the playbook's section 1 rule: 09:00 open vs 09:45 price disagrees with yesterday's RTH candle. Skip FOMC days.
- Draw 250 signal days at random with a fixed seed, and shuffle them.
- Write a hidden key, days_key.csv (day_id → real date). Write the public list, days.csv, with day_id only.
- The human must never see dates.

## 2. Blind replay page (replay.html, local and offline)
- Use lightweight-charts. Load one day_id at a time, with the data exported to JSON per day.
- **Anonymize each day:** no dates or weekdays anywhere. Shift prices by a random offset per day; the offset is stored in the key, not shown.
- **Show:**
  - The previous RTH day plus the overnight session from 18:00.
  - Bars revealed up to 09:45 at start.
  - The 09:00 open line and the signal direction already computed at 09:45 (shown as an arrow).
  - The 14-day ATR in points, and the 0.10 and 0.35 ATR stop sizes.
- **Controls:**
  - Next 1m bar, next 5m bar, and play/pause at adjustable speed.
  - Timeframe switch: 1m / 5m / 15m.
  - Basic drawing: horizontal line and rectangle.
- **Order entry:** "Enter long/short at this close" asks for the stop price. The page then checks:
  - the stop size against 0.10-0.35 ATR, widening it to the minimum if needed and rejecting anything over the maximum;
  - the time: no entry after 12:00;
  - one trade per day.
  It then asks for confidence 1-3 and a one-line reason, and saves a PNG screenshot of the chart automatically before revealing more bars.
- **After entry:** the trade resolves by the playbook's fixed exits (10R or 15:55) as bars are revealed. Only then is the result shown.
- **"No trade today" button:** asks for a reason.
- **Logging:** every action goes to journal.csv in the format of the playbook's section 4. Results are in R, net of 1 NQ point per round trip.

## 3. Scorer (score.py)
- Read journal.csv and days_key.csv. Compute the baseline on the SAME days, using the playbook's section 5 rules (both the 0.15 ATR 10R variant and the 0.25 ATR runner).
- **Report:**
  - n, win %, mean net R, t;
  - the paired difference vs the baseline, with t;
  - the baseline mean on taken days vs skipped days;
  - mean R by confidence level;
  - the worst losing streak;
  - mean R by year (revealed only in the report).
- **Apply the playbook's section 6 pass rules and print the verdict.** Early-stop check: at 40 trades, flag it if the mean is < -0.30R.

## 4. Checks before handing over
- **Causality:** the replay page never loads bars beyond the current reveal point. The day's JSON is split so future bars are fetched only on reveal.
- **Baseline engine:** must reproduce research/allo/CONVEX_RESULTS.md (0.15 ATR 10R, 2020-26 ≈ +0.34R) to within rounding on the same years.
- **Scorer test:** run it on a fake journal that takes the baseline trade on every day. The paired difference must be ≈ 0.

## 5. Deliver
- A short README.md with the run command (python -m http.server, then open replay.html).
- No result numbers from the human's trades until score.py is run after 40 and after 100 trades.
