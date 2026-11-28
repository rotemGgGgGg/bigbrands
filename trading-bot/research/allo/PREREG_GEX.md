# Pre-registered tests (written Nov 28 2026, BEFORE downloading May-Jul 2026 open interest)

Discovery period (already seen): Aug 3 - Nov 27 2026. There, fading the rebuilt option levels lost -0.398R/trade
(74 trades, t -3.26), the blue-zone fade -0.282R (37), the confluence fade -0.125R (25).

Judgement period (untouched, one run only): May 1 - Jul 31 2026. Script: avp_gex_oos.py, settings below are frozen.

Common: NQ 5m RTH bars, entry at the signal bar close, flat 16:00, cost 1 NQ pt/round trip, target 2R, stop = far edge
of the zone + 2 ticks, one trade per zone per day, one position at a time. Levels: avp_gex.levels(day, IV 0.22),
expiries <= 7 days: put wall, call wall, gamma flip; zone = level +/- 30 NQ pt (RATIO 41.35). Blue = previous
session close +/- 30 pt.

H1 - Breakout through option levels: price was on one side of a level zone (last close outside it) and a 5m bar closes
beyond the far side -> trade in the breakout direction.
  Pass: mean R > 0 and placebo p < 0.05 (same rules on levels shifted +/-150..600 pt at random, 200 runs).

H2 - Gamma regime on the blue zone: if the previous session close is ABOVE the <=7d gamma flip (positive gamma) take the
blue-zone FADE (the AVP counter-close); if BELOW (negative gamma) take the blue-zone BREAKOUT (rule of H1).
  Pass: mean R > 0 and p < 0.05 against 200 random regime labels (same days, labels shuffled).

Both fail -> option levels + AVP are closed. One passes -> it earns a longer test (2025 data) before any trading.
No parameter is changed after seeing May-Jul.

H3 - allo's posted style (added Nov 28 2026, still BEFORE the May-Jul download; read off his screenshots #71-#80):
blue zone that has an option level (put wall / call wall / gamma flip, <=7d) within 60 pt of its centre -> blue-zone
FADE (AVP counter-close), stop = far edge + 2 ticks, target = the nearest option level or round 100-pt number beyond
the entry that is at least 2R away (if none within the day's reach, 4R); flat 16:00.
  Pass: mean R > 0 and placebo p < 0.05 (blue zone and its levels shifted together by +/-150..600 pt, 200 runs).
