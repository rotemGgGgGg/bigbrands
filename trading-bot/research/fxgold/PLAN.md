# Pound and gold - pre-registration (written 2026-12-10, before the data is on any machine we can run on)

Why these: US-index rules ported to gold and FX died (multi/RESULTS.md). These are native ideas: flows that someone
is forced to make at a known time, like the Gotobi fix that works for the yen.
Data: Dukascopy 1-minute BID candles (multi/duka.py), 2012 to the last full day. Costs per round trip: GBPUSD 1.5 pip,
XAUUSD $0.40 (doubled in a check). Choice on 2012-2019 only; judged once on 2020 to the end. Nothing is changed after.

F1 GBPUSD MONTH-END LONDON 16:00 FIX. Foreign holders of US stocks hedge their dollar exposure at the month-end
   WM/Reuters fix (16:00 London). If US stocks rose in the month they sell dollars: GBPUSD up into the fix.
   Last London business day of each month: sign = S&P 500 (USA500IDXUSD) from the previous month's last close to
   the entry time. Long GBPUSD if > 0, short if < 0; entry at E London, exit at 16:00 London.
   Variants: E = 10:00, 13:00 or 15:00 -> 3.
   Controls: same rule on the 10 business days before month-end (not month-end: should be ~0); time placebo (same
   days, the same window length at random other hours 07:00-20:00 London, 1000 draws); side placebo (random sign).
G1 GOLD LONDON FIX DRIFT. Price drifts into the LBMA fix (documented before the 2015 auction reform; may be gone).
   Every London business day: trade the window before the fix, direction = the sign of the 2012-19 mean of that
   window (chosen on the first half). Variants: AM (09:30 -> 10:30 London), PM (14:00 -> 15:00 London), both -> 3.
   Controls: time placebo (same days, same length, random other hours 07:00-20:00 London), side placebo.
G2 GOLD NIGHT. Gold's gains are said to come overnight (Asia), not in US hours. Every business day: long (or short,
   chosen on 2012-19) from 18:00 New York to X London next day. Variants: X = 03:00 or 08:00 London -> 2.
   Controls: the US-hours window 09:30 -> 16:00 New York (the claimed opposite); time placebo; side placebo.

Gates (all must hold, on 2020-end): t >= 2.0 after costs; > 0 at doubled costs; positive in >= 60 % of the years;
time placebo p < 0.05 and side placebo p < 0.05 (share of placebo draws whose mean is >= the real one).
Three hypotheses, 8 variants: expect about 0.15 false passes at p 0.05.

## G3 GOLD FVG, LIMIT AT THE FAR EDGE (added 2026-12-10, the user's idea; like AVP Pierce: not at the touch, not at
## the 0.5, but at the far edge of the gap). A search, so it is pre-registered as a whole and judged as a whole.
FVG (3 bars of the timeframe): bullish when low[i] > high[i-2], gap = high[i-2] .. low[i] (bearish mirror).
Entry: a limit at the FAR edge (bottom of a bullish gap, top of a bearish one), filled only when 1-minute price trades
$0.10 through it (no free fills), within 20 bars of the timeframe after the gap formed; first fill only, one trade per gap.
Stop: k x gap size beyond the far edge; target: R x risk; out after 240 minutes at the latest; stop first when a
minute holds both. Cost $0.40 a round trip.
Search grid (360 variants): timeframe 1, 3, 5, 15, 30, 60 min | fill window (New York time) Asia 19:00-00:00,
London 02:00-05:00, NY AM 08:00-11:00, NY PM 13:00-16:00, all day | gap size any or >= 0.25 x ATR(14) of the
timeframe | k = 0.5 or 1.0 | R = 1.5, 2 or 3.
Choice: the variant with the best 2012-19 t (at least 150 trades). Judged once on 2020-end.
Controls (same grid): entry at the NEAR edge (the touch) and at the 0.5. Is the far edge really better?
Null for the search: (a) how many of the 20 best 2012-19 variants are positive on 2020-end (a real effect keeps most);
(b) random-time twins for the chosen variant: each trade moved to a random minute of the same window on a random
2020-end day, same side and risk, 200 draws.
Gates for the chosen variant on 2020-end: t >= 2.5 (it was chosen from 360), > 0 at 2x costs, years+ >= 60 %,
twin p < 0.05, and the far edge beats both controls' best variant on 2020-end.

## Results of F1, G1, G2, G3 (PC run, commit 74ec75c, HistData 2012 - 13 Nov 2026)
F1 dead (2012-19 t 2.9, then -1.2 bp). G1 dead. G3 dead (0 of the 20 best variants positive on 2020-end).
G2 passed its gates (+3.0 bp a night, t 2.17, 86 % of years up, both placebos p <= 0.001), BUT on 2012-19 the long
night lost money after costs (-0.2 bp, t -0.2): the side was chosen on a negative number, and the gain is 2020-26,
gold's bull market. What held in BOTH halves is the gap between night and day: long night minus long US day was
+2.9 bp on 2012-19 and +4.6 bp on 2020-end. That is a new idea, found after looking, so it is G4 and is judged on
data that played no part: silver.

## G4 GOLD-STYLE NIGHT vs DAY ON SILVER (added 2026-12-10, after G2's result; fixed before silver is downloaded)
Every business day: long XAGUSD 18:00 New York -> 08:00 London, and short XAGUSD 09:30 -> 16:00 New York
(both legs, fixed: no choice, no variants). Cost $0.03 a round trip per leg (doubled in the check).
Judged on all of silver 2012 - end (none of it was looked at). Gates: the combined daily result t >= 2.0, > 0 at 2x
costs, >= 60 % of years up, time placebo p < 0.05 (both legs moved to random hours of the same length).
Each leg is also reported alone. If it passes, the gold version goes on paper from the next business day; nothing
gets real money from this alone.

## Gold batch G5-G10 (added 2026-12-10, before any of these was run; same data, costs $0.40 a round trip)
Each has a reason specific to gold. Choice (side, variant) on 2012-19 only; judged once on 2020-end.
Gates: t >= 2.0 after costs, > 0 at 2x costs, >= 60 % of judged years up, side placebo p < 0.05, and its control
beaten. Six ideas, 15 variants: expect ~0.3 false passes, so a lone pass is a lead, not a strategy.
G5 SHANGHAI OPEN: the Shanghai Gold Exchange opens 09:00 Beijing (01:00 UTC); Chinese physical demand. Trade
   00:45 UTC -> E UTC every business day, side chosen on 2012-19. E = 02:00 or 03:00. Control: the same length
   window ending at 00:45 UTC.
G6 WEEKEND GAP FADE: |Sunday open (first minute after Friday's close) / Friday's last close - 1| >= X -> fade the gap
   from 5 minutes after the open to 08:00 London Monday. X = 0.1 % or 0.3 %. Control: the same window, always long.
G7 ONE-HOUR SHOCK: at each New York full hour 09:00-15:00, if the last 60 minutes moved more than k x the standard
   deviation of 60-minute moves over the previous 20 days, trade the next 60 minutes; follow or fade chosen on
   2012-19. k = 2 or 3. Control: the same hours with no shock (all hours, same side rule = always the chosen side).
G8 TIME-SERIES MOMENTUM (daily, documented in commodities): at 17:00 New York, long if the last L days' return > 0,
   short if < 0; hold to the next 17:00. L = 20, 60 or 120. Control: always long (the bull market); must beat it.
G9 RISK-OFF NIGHT: if the S&P 500 fell more than D between 09:30 and 16:00 New York, long gold 16:00 New York ->
   08:00 London next day. D = 1 % or 2 %. Control: the same night window on all days.
G10 LONDON RANGE BREAK: the 07:00-08:00 London range; the first 1-minute close outside it before 12:00 London ->
   follow or fade (chosen on 2012-19), stop at the other side of the range (fade: one range beyond the entry; written
   before any real-data run, after a random-walk check showed the fade stop had landed on the wrong side), target 1R
   or 2R, out 12:00 London.
   Control: the same entries with a random side.

## Gold, daily: G11-G12 (added 2026-12-10, after G1-G10 died; different information, not more 1-minute patterns)
G11 AUTUMN EFFECT (Baur 2013, "The autumn effect of gold", data 1981-2010: September and November are gold's
   strong months). Fixed from the paper, so ALL of 2012-2026 is unseen: long gold from the last close of August to the
   last close of September, and of October to the last close of November; flat otherwise. Cost $0.40 per trade.
   Gates on 2012-end: mean > 0 after costs, t >= 2.0, >= 60 % of years up, and it beats the same months' always-long
   share of the year (per-month mean of Sep + Nov > the mean month of the 10 other months).
G12 REAL-YIELD MOMENTUM: gold is priced off US real yields (10-year TIPS, FRED DFII10, file fxgold/DFII10.csv, public).
   At each New York 17:00 close: if the real yield fell over the last L business days, long gold to the next close;
   if it rose, short. L = 5, 20 or 60 (chosen on 2012-19), judged once on 2020-end.
   Control: gold's own L-day momentum (G8's rule) with the same L: the yield must add something.
   Gates as for G5-G10.

## G13 GOLD FVG, WICK REJECTION AT THE FAR EDGE (added 2026-12-10, the user's follow-up to G3; before any run)
G3 bought every touch of the far edge with a limit, so it also bought every time price ran straight through. This
waits for proof: a candle of the same timeframe whose wick goes past the far edge (by >= $0.10) and that CLOSES back
inside the gap (above the far edge for a bullish gap; mirror for bearish) -> enter at the next bar's open; stop $0.10
beyond that candle's wick; target R x risk; out after 240 minutes; one trade per gap; the gap must still be open
(no close beyond its far edge before) and the rejection must come within 20 bars of the gap.
Variants (12): timeframe 5, 15 or 60 min | window all day or NY AM 08:00-11:00 | target 2R or 3R.
Choice on 2012-19, judged once on 2020-end. Cost $0.40.
Controls: (a) the G3-style limit at the far edge, same timeframe / window / target: the rejection must beat it;
(b) random-time twins (same side and risk, random minute of the same window on a random judged day, 200 draws).
Gates: t >= 2.0, > 0 at 2x costs, years+ >= 60 %, twin p < 0.05, beats control (a).
