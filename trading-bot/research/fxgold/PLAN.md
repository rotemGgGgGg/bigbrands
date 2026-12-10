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
