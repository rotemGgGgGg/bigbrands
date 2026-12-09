"""Builds data.json for the strategy-lab page: registry of every strategy we tested + series/Monte Carlo from series.json.
To add a test: append a dict to REG (and a series to series.json if it has trades), run this, republish the page."""
import json, datetime
S = json.load(open("series.json"))
REG = [
 dict(id="gotobi", name="Gotobi Fix", market="USDJPY · EURJPY · GBPJPY", status="LIVE", family="Calendar flow",
      rule="Long 03:00 Tokyo → 09:55, short 09:55 → 10:30 on 5/10/15/20/25/last day (prev. bank day).", rr=1.10, p="<0.001",
      note="Replicated vendor CASE01. +$175K 2012–26 at 1 lot ×3. Units: normalised R (1 = avg 2012–19 day).", series="gotobi"),
 dict(id="rdm", name="RDM", market="NQ", status="LIVE", family="Intraday momentum",
      rule="09:45: if 09:00→09:45 move disagrees with yesterday's RTH candle, trade today's direction to 15:55. Skip FOMC.", rr=1.25, p="0.004",
      note="Born in the theory factory (2.48M theories, 142 real vs 2 placebo). Units: normalised R. Nov 2026 independent re-build on Databento NQ (exit 15:45): +7.9 bp/trade, t 3.7, 15/15 years, win 53%, payoff 1.14; same trade on AGREE days -0.9 bp; 1,000-shuffle p 0.004. S&P proxy same sign, weaker (+1.2 bp, p 0.06). Worst day -573 bp: a 100 bp emergency stop keeps t 3.1 and caps it at -104 bp.", series="rdm"),
 dict(id="rdm10", name="RDM 1:10", market="NQ", status="LIVE", family="Convex",
      rule="RDM entry, stop 0.15 × ATR(14 sessions), target 10R, flat 15:55. Cost 1 pt.", rr=10.0, p="0.000",
      note="Pine: rdm_convex.pine. 20% win, avg winner 5.1R, worst losing streak 34. Random-direction null median +0.16R.", series="rdm10"),
 dict(id="rdmtrail", name="RDM Runner", market="NQ", status="WATCH", family="Convex",
      rule="RDM entry, stop 0.25 × ATR, break-even at +2R then 2R trail, flat 15:55.", rr=None, p="—",
      note="Fixed 10R at 0.25 ATR scored +0.28R OOS (t 3.3, p 0.005); trail variant shown.", series="rdmtrail"),
 dict(id="avpeq", name="AVP Equation", market="NQ", status="WATCH", family="Meta-labelling",
      rule="AVP signal taken only if ridge E[R] > 0 (9 features, fit 2012–19).", rr=2.0, p="0.081",
      note="E[R] = −0.345 + 0.603·width + 0.137·emptiness − 0.162·risk + … Promising, not significant.", series="avpeq"),
 dict(id="pluto", name="Pluto Sequence", market="NQ", status="DEAD", family="Time & price",
      rule="Divide-by-4 time quarters, liquidity sweep entries.", rr=None, p="n.s.", note="Shifted-grid placebo matched it.", series="pluto"),
 dict(id="sp", name="SP Model v8", market="NQ", status="DEAD", family="ICT / sessions",
      rule="London range sweep → NY reversal. 00–06 and 02:00–09:30 windows.", rr=None, p="n.s.", note="−0.03R per trade both windows.", series="sp"),
 dict(id="sp_B", name="SP Model v8 · London 02:00", market="NQ", status="DEAD", family="ICT / sessions",
      rule="SP v8 with the London range 02:00-09:30.", rr=None, p="n.s.", note="-0.03R per trade; 1-minute re-check +0.07R in 2020-26, 2012-19 negative."),
 dict(id="avp", name="AVP Zones", market="NQ", status="DEAD", family="Volume profile",
      rule="Composite 5-session profile, LVN rejection, 2R. Exact Pine port, real volume.", rr=2.0, p="0.42",
      note="540-setting grid: 0 pass. Aug–Nov 2026 positive window reproduced, 14 years negative.", series="avp"),
 dict(id="crt", name="CRT Sweep", market="NQ · ES", status="DEAD", family="Candle range", rule="Candle range sweep / engulf, 31,716 variants.", rr=None, p="n.s.", note="Survivors equal to placebo count."),
 dict(id="lbr", name="London Break & Retest", market="NQ", status="DEAD", family="Sessions", rule="London range break, retest entry.", rr=None, p="n.s.", note="No OOS edge after costs."),
 dict(id="macro", name="Macro Events", market="NQ", status="DEAD", family="Event", rule="CPI / PPI / NFP / FOMC drift and fade.", rr=None, p="n.s.", note="Only useful as a filter: skip FOMC for RDM."),
 dict(id="onr", name="Overnight Quarters", market="NQ", status="DEAD", family="Time & price", rule="Overnight range split in 4, quarter levels as targets.", rr=None, p="n.s.", note="Shuffled-day placebo equal."),
 dict(id="ict", name="ICT Macros · Gann · QT", market="NQ", status="DEAD", family="Time & price", rule="Macro windows, Gann times, Quarterly Theory 90-min cycles.", rr=None, p="n.s.", note="Shifted time grids score the same."),
 dict(id="vid", name="Video Strategies", market="USDJPY · XAU · NQ", status="DEAD", family="Breakout", rule="London breakout, gold sweep, NY momentum.", rr=None, p="n.s.", note="Grid winners failed 2020–26."),
 dict(id="layers", name="Layers 13M (FVG multi-TF)", market="NQ", status="DEAD", family="Multi-timeframe",
      rule="D/4H/1H gap → touch → 15m confirm → 1m entry → stop → target × 960 filters = 13,271,040 strategies.", rr=None, p="n.s.",
      note="17 survivors vs 22 for random zones; 1 of 17 positive in 2022–26. Daily gaps beat random levels by ~0.1R, still ~0 after costs."),
 dict(id="avpzones2", name="AVP Blue Zone & Ladder", market="NQ", status="DEAD", family="Price levels",
      rule="Fade / break / retest of the AVP blue zone and ladder levels, 72 + 288 settings (zone type, width, target, window). 2020-26.", rr=None, p="n.s.",
      note="0 significant settings. Fade in the blue zone -0.09R. Zones moved 150-600 pt score the same."),
 dict(id="allo", name="allo Indicators", market="NQ", status="DEAD", family="Price levels",
      rule="IV Walls, Omega, 10AM Dist, 4H EQ, GEX - alone, as a filter and as a target, also combined with the AVP zones.", rr=None, p="n.s.",
      note="Fading levels loses intraday on NQ. No filter or target beat random filters with the same keep rate. 'All together' = 7 trades."),
 dict(id="theoryboard", name="Theory Board · 34 ICT ideas", market="NQ", status="DEAD", family="ICT × zones",
      rule="34 pre-registered ideas (sweep, FVG, iFVG, BPR, CISD, MSS, breaker, 21 blue-zone touches), rules fixed before the run, R:R ≥ 3.", rr=3.0, p="n.s.",
      note="0 of 34 passed: 30 ran and failed, 4 could not run or had too few trades. Best 2020-26: +0.33R t 2.4, needed t ≥ 3.3."),
 dict(id="dfrzones", name="DFR Levels × Zones", market="NQ", status="DEAD", family="Fib levels",
      rule="DFR -1 / -2 / -2.5 / -4 (Asia 21:00-00:00 range) inside the blue zone, a ladder, or no zone.", rr=None, p="n.s.",
      note="Bounce rate 44-57% everywhere - a coin flip. 0 of 8 cells beat the shifted-zone control."),
 dict(id="ote", name="OTE · NY hours", market="NQ", status="DEAD", family="ICT / retracement",
      rule="Zigzag leg ≥ 0.25%, limit at 0.705, stop beyond A, target B + 0.27 × leg (≈3.3R), NY 09:30-15:45, 1 pt cost.", rr=3.3, p="n.s.",
      note="Looked +0.13R - a backtest bug (same-minute legs, skipped stop-in-fill-minute trades). Audited engine + 24 unit tests: -0.140R t -8.25 (2020-23), -0.007R t -0.30 (2024-26)."),
 dict(id="otefvg", name="OTE · no FVG / × zones", market="NQ", status="DEAD", family="ICT / retracement",
      rule="OTE filtered by 'no FVG in the leg' (16 definitions) and by overlap with the blue zone / DFR / ladder.", rr=3.3, p="n.s.",
      note="Zones add nothing. The 'no FVG' edge (+0.3R) was the same intrabar bug: those legs were 1-2 minute spikes."),
 dict(id="bias369", name="369 Bias × Zones", market="NQ", status="DEAD", family="Time & price",
      rule="Lunch (12:00-12:45) high/low of the past N days sets the bias; trade the next zone that matches, flip on the next match. 16 stop/target variants.", rr=None, p="n.s.",
      note="Real entries beat controls in 3 of 30 cells (chance). 0 of 16 variants alive after the fill-minute fix."),
 dict(id="tbpda", name="Time-based PDA × AVP", market="NQ", status="DEAD", family="Time & price",
      rule="Same-weekday daily candles (200 / 52 weeks, back-adjusted like B-ADJ), nearest wick zone or a two-wick cluster, AVP zone overlap, stop beyond the candle or the AVP zone, target next time-based level / 2R / 3R / 15:45. 160 settings.", rr=None, p="n.s.",
      note="Reproduced the 2026-10-21 trade exactly (+1.36R). Re-run with the user's wick rule (long only from upper wicks, short from lower): chosen on 2020-23 (t 0.97) -> 2024-26 +0.03R t 0.10. Without AVP +0.16R. Cluster rule negative in 2020-23."),
 dict(id="timematrix", name="Time-candle matrix", market="NQ", status="DEAD", family="Time & price",
      rule="Does the 5m / 1m candle at time A predict the candle at time B? Every pair: same day and yesterday->today, 2.97M pairs, vs B taken from a random day.", rr=None, p="n.s.",
      note="Strong pairs (t>=4) real vs random-day placebo: 5m 2 vs 3 and 5 vs 6; 1m 70 vs ~47 (adjacent-minute bid/ask bounce) and 79 vs ~95. 2020-26: same direction 48-60%, -0.8 to -1.0 pt after cost."),
 dict(id="psp", name="PSP × AVP / PSP factory", market="NQ · ES", status="DEAD", family="ICT / SMT",
      rule="PSP = NQ and ES 5-min candles close in opposite colours (ES = free HistData S&P 500). v1: 2 PSP at AVP zones (120 settings). Factory: 5 locations (AVP, 1h swing, PDH/PDL, Asia range, any) x 1/2/no PSP x MSS/EMA x windows x targets (405).", rr=None, p="0.85",
      note="v1 best 2020-23 t 0.38 -> 2024-25 -0.08R. Factory best t 1.69 vs fake-PSP best t 2.14. Its two leads tested fixed on unseen 2012-19: -0.11R (t -2.15, worse than without PSP, p 0.85) and -0.06R (p 0.35)."),
 dict(id="multi", name="8-Market Portfolio", market="DAX · Gold · JPN · Oil …", status="DEAD", family="Portfolio", rule="Same sleeves on non-US markets.", rr=None, p="n.s.", note="Non-US sleeves fail OOS."),
 # ---- December 2026: everything tested after the first registry. Sources: prop/RESULTS.md (rounds 1-74), loop/STATE.md and
 # loop/RESULTS.md (rounds 1-58), ote/notes/VERDICT.md, ict/notes/VERDICT.md, botnq/. Grouped by line of research, one row each.
 dict(id="noiseband", name="Noise Band", market="NQ", status="WATCH", family="Intraday momentum",
      rule="Zarattini noise area: checks at 10:00, 10:30 .. 15:30; enter when price leaves the day's normal noise band and VWAP agrees; exit back inside; flat 15:55.", rr=1.72, p="—",
      note="Prop rounds 39-44 and 64-69. Positive across 2011-26 and through every pre-set robustness test; passes the Lucid prop gate against 20 coin twins. Misses the pre-set gate against RDM + Gotobi on 2025-26, and the edge needs the fill inside the first minute after the half-hour check. A leg of the 8-leg paper book."),
 dict(id="avppierce", name="AVP Pierce", market="NQ", status="WATCH", family="Volume profile",
      rule="First touch of an AVP zone 09:45-10:05 New York, pierced within 30 minutes: limit at the far edge against the pierce, stop 0.4 S, target 1.5x, 90 minutes at most.", rr=1.5, p="—",
      note="Prop rounds 31-38 and 53. Passed the research gates on 2023-26 (540 trades, +0.23R; moving the zones kills it), then failed the pre-set proof (round 38): 2011-22 is -0.13R a trade on 1,584 trades, and the result needs the exact ladder width (x0.8 or x1.2 gives about zero). Execution held (+0.21R with slippage). No real money: paper only."),
 dict(id="asiavxn", name="Asia VXN", market="NQ", status="WATCH", family="Volatility premium",
      rule="When the VXN closes above 67 % of its last year, long NQ from the 18:00 open to the 03:00 open.", rr=1.06, p="—",
      note="Loop round 56, grown from the overnight and Asia hold of prop rounds 55-62. Passes all 7 battery checks (t 3.06, 1,255 trades, +6.3 bp) and its stress tests; fails the book drawdown gate twice (56c, 56d). The plain Asia hold failed the execution gate at 2 points of cost (round 61). On paper (loop/r56_signal.py)."),
 dict(id="book8", name="The Algo v2 · 8-leg book", market="NQ · USDJPY · EURJPY · GBPJPY", status="WATCH", family="Portfolio",
      rule="RDM, Gotobi, Noise Band, Asia VXN, overnight fade, margin-call open, post-opex week and month-end night at fixed equal risk; the book scaled to 10 % a year.", rr=None, p="—",
      note="Prop rounds 70-74. Chosen from all 128 combinations on 2012-22; on 2023-26 Sharpe 2.04 against 1.54 for the old two-leg book, drawdown -8.0 % against -15.7 %. Passes 3 of 4 pre-set tests each time (NQ 2023-26, ES, walk-forward); at doubled costs on ES and walk-forward it only ties the old book. On paper from 1 Dec 2026; it replaces the old book only if it beats it over the same days to June 2027."),
 dict(id="loop58", name="Research loop · 58 NQ ideas", market="NQ", status="DEAD", family="Forced flows",
      rule="One pre-registered idea a round (value area, AVP, opening range, calendar and options flows, VXN regimes, overnight inventory), its version chosen on 2012-19, then the 7-check RDM battery with ES as the sister market.", rr=None, p="n.s.",
      note="Rounds 1-58, 8-9 Dec 2026: 57 dead, 1 candidate (Asia VXN, listed on its own). Closest misses: overnight exhaustion fade (5 of 7 checks, t 2.09), VXN-scaled overnight (5 of 7), margin-call open (4 of 7, t 2.11)."),
 dict(id="prophunt", name="Prop Hunt · entries against the coin", market="NQ", status="DEAD", family="Prop account",
      rule="Setups, edge maps, a London model, Alligator, breakouts, scalps and RDM itself, each run through the Lucid account rules and compared with a coin-flip entry under the same rules.", rr=None, p="n.s.",
      note="Prop rounds 1-30, 4 Dec 2026. Nothing beat a random-side entry (10 setups, an edge map of 253,470 samples, 51 scalp variants, 20 side predictors at 09:31). What a prop account pays comes from its rules, not from these entries."),
 dict(id="killzone", name="Kill-zone wall · Asia fib", market="NQ", status="DEAD", family="Session levels",
      rule="Lunch kill zone (12:00-12:45 New York) same-weekday levels as a wall, +20 / -100; Asia fib zones with an AVP filter, +20 / -60.", rr=None, p="n.s.",
      note="Prop rounds 13-17, 23, 50-51. The levels beat placebo levels on NQ and held in unseen NQ years, but not on ES and never reached t 2. More kill zones added trades, not edge; no tool (VWAP, FVG, SMT, fib, AVP) added a proven edge; with the signal side an account did no better than with a coin. A lead that was never proven."),
 dict(id="candle30", name="30-point candle rules", market="NQ", status="DEAD", family="Momentum",
      rule="A 1-minute candle that moves 30 points: go with it or fade it; target 10 and up, 13 stops, a trailing version, a 15:00-17:00 Israel version.", rr=None, p="n.s.",
      note="Prop rounds 45-49, each chosen on 2023-24 and judged once on 2025-26 with random-side twins. All dead (the rule itself -3.67 pts a trade, t -3.57). The tight-stop profit is a 1-minute-bar artefact: a random walk gives the same."),
 dict(id="eliav", name="BOT NQ · Eliav's breakouts", market="NQ", status="DEAD", family="Reverse engineering",
      rule="21 published trades of a signal bot rebuilt on 1-minute and 1-second data: fresh breaks of the prior 30 / 60-minute range; then the decoded entry with 14 context filters.", rr=None, p="n.s.",
      note="2-3 Dec 2026 and prop round 52. The break-of-range fingerprint is real (13 of 21 entries, p 2e-8), but 11 loops and 386 rules could not reproduce which breaks he takes (ceiling 10 of 21), and the decoded entry is dead with every one of the 14 filters."),
 dict(id="avpopenfail", name="AVP open-fail", market="NQ", status="DEAD", family="Volume profile",
      rule="The 1 Dec 2026 trade as a fixed rule: the open fails at an AVP zone. Then a 1,728-setting factory, entry and stop placement (972), and a quarterly-theory FVG trigger (2,916).", rr=None, p="0.20",
      note="5,626 settings in four families, each chosen on 2012-19 and judged on 2020-26 against a null over the whole search: no edge (family p 0.20 to 0.95; best in-sample t 1.40)."),
 dict(id="otedecode", name="Golden OTE · decoded and searched", market="NQ", status="DEAD", family="ICT / retracement",
      rule="Every rule from 12 transcripts made mechanical: news data-sweep OTE, Golden OTE v2, the NY-open draw, the CONG confluence chart; then 184,000 versions of the model ranked on 2012-19 and judged on 2020-26.", rr=None, p="n.s.",
      note="9 Dec 2026, 16 years of NQ. His claims counted: the 80 % news sweep is true and meaningless (94 % on quiet days), the 3-candle bias is false, win rates 17-25 % against the 37 % claimed. Every strategy dead; Golden OTE v2 is significantly negative (t -3.07). In the search the best of 184,000 versions reached only t 1.61 on 2012-19."),
 dict(id="ictlab", name="ICT 2022 model · six strategies", market="NQ", status="DEAD", family="ICT / SMT",
      rule="Ten ICT claims counted on data, and six strategies: the 2022 model, CISD, SMT, quarterly AMDX, weekly profile, the PM stop run. Chosen on 2012-19, then the RDM battery.", rr=None, p="n.s.",
      note="9 Dec 2026, 16 years of NQ. All six dead (the book of all six: 8,610 trades, -1.1 bp, t -2.64). The control without the ICT ingredient matched or beat it: FVG + shift with no liquidity run made +3.9 bp against +2.2 bp for the model."),
 dict(id="ictqt", name="ICT Quarterly Theory spec", market="NQ · ES", status="DEAD", family="Time & price",
      rule="The quarterly-theory spec as its own protocol: H-02 with a control, the 8.1 cells, gates, door, compass, PSP, H-01, liquidity targets, a random-ES null.", rr=None, p="n.s.",
      note="7 Dec 2026: H-02 and H-01 dead, baseline SMT negative, no book alive; G-01 has the right sign only."),
 dict(id="userideas", name="Session ideas · fib, 369, POC, wick ladder", market="NQ", status="DEAD", family="Time & price",
      rule="Ideas tested as fixed rules: the AVP zone at 01:00, the 09:30-candle magnet, VWAP x 369, the Asia wick ladder, manipulation into the value area, a POC touch with two confirming closes, AVP learn, the 10:42 fib leg and its 369 reading.", rr=None, p="n.s.",
      note="Prop rounds 12, 16, 18-21, 56-57, each with its control. None passed; 369 minutes do no better than any other minute. Two weak leads (the 09:30 magnet, the POC reversed) were never proven."),
 dict(id="anomalies", name="Documented anomalies · hour map", market="NQ · ES", status="DEAD", family="Calendar",
      rule="Six documented effects with fixed rules (overnight hold, turn of month, gap fade, the NQ / ES pair), and the data-mined 10:00 / 11:00 / 16:00 hours judged on ES.", rr=None, p="n.s.",
      note="Prop rounds 55, 58, 63. The overnight hold survived (t 2.96, positive in all four blocks) and became the Asia leg; the gap fade stayed a lead (t 1.55); turn of month, the NQ / ES pair and the hour map are dead."),
 dict(id="creative", name="Creative Lab · 12 time theories", market="NQ", status="DEAD", family="Time & price",
      rule="Twelve original time-based theories, each with its own null, in one run.", rr=None, p="n.s.", note="30 Nov 2026: all 12 dead, one kept on watch."),
 dict(id="turtle", name="C28 Donchian / Turtle", market="NQ · crypto", status="DEAD", family="Breakout",
      rule="The exact Donchian / Turtle rules from the reel.", rr=None, p="0.68", note="No edge on NQ against shuffled twins (p 0.68)."),
]
SPEC = {
 "gotobi": dict(entry="Long USDJPY, EURJPY and GBPJPY at 03:00 Tokyo on gotobi days (5th, 10th, 15th, 20th, 25th, last day; moved to the previous Japanese bank day).",
                exit="Close the long at 09:55 Tokyo and go short until 10:30 Tokyo.", params={"pairs": "USDJPY, EURJPY, GBPJPY", "size": "1 lot each", "calendar": "Japanese bank days"}),
 "rdm": dict(entry="At 09:45 New York: if (09:45 open - 09:00 open) has the opposite sign of yesterday's RTH candle (09:30 open to 16:00 close), enter in today's direction.",
             exit="Flat at 15:55 New York.", params={"skip": "FOMC days", "trades": "max 1 per day"}),
 "rdm10": dict(entry="RDM signal at 09:45 New York, entry at the 09:45 open.", exit="Stop 0.15 x ATR(14 sessions); target 10R; flat 15:55. Stop first when both touch in one bar.",
               params={"stop": "0.15 ATR", "target": "10R", "ATR": "14 futures sessions", "cost": "1 NQ point round trip"}),
 "rdmtrail": dict(entry="RDM signal at 09:45 New York.", exit="Stop 0.25 x ATR; break-even at +2R, then trail 2R behind the best price; flat 15:55.",
                  params={"stop": "0.25 ATR", "trail": "2R after +2R", "cost": "1 NQ point"}),
 "avpeq": dict(entry="AVP LVN rejection (close back out of a low-volume node of the 5-session composite profile), taken only if the ridge equation predicts E[R] > 0.",
               exit="Stop beyond the zone's far edge (2 points), target 2R, flat at the next session open.", params={"features": "9", "fit": "ridge, lambda 50, 2012-19 only", "cost": "1 NQ point"}),
 "sp": dict(entry="London range (00:00-06:00) swept, then a New York reversal setup (S1/S2/S3); limit entry at fib 0.5 or 0.588 chosen by the value-area position.",
            exit="Stop at fib 0.702 / 0.816, target at fib 0.267 / 0.36; flat 14:00.", params={"London": "00:00-06:00", "window": "09:30-14:00", "bars": "5-minute"}),
 "sp_B": dict(entry="Same rules as SP Model v8 with the London range 02:00-09:30.", exit="Stop at fib 0.702 / 0.816, target at fib 0.267 / 0.36; flat 14:00.",
              params={"London": "02:00-09:30", "window": "09:30-14:00", "bars": "5-minute"}),
 "avp": dict(entry="Close back above an LVN top after a wick into it (mirror for shorts); one signal per zone per side per session.",
             exit="Stop beyond the zone's far edge (2 points), target 2R, flat at the next session open.", params={"profile": "5 sessions, 150 rows", "LVN": "< 35% of local peak", "cost": "1 NQ point"}),
}
BOOK = dict(name="Gotobi + RDM book", sharpe=1.71, cagr=22.6, maxdd=-18.5, pos_years="10/11", prop_pass=74, prop_zero=1, window="OOS 2016–26")
import os, math as _m
TR = json.load(open("trades.json")) if os.path.exists("trades.json") else {}
def trade_stats(x):
    w=[v for v in x if v>0]; l=[v for v in x if v<0]; n=len(x); mu=sum(x)/n; sd=(sum((v-mu)**2 for v in x)/(n-1))**0.5
    st=cur=0
    for v in x: cur=cur+1 if v<0 else 0; st=max(st,cur)
    return dict(avg_win=round(sum(w)/len(w),3) if w else None, avg_loss=round(sum(l)/len(l),3) if l else None, sd=round(sd,3),
                t_all=round(mu/sd*n**0.5,2) if sd else None, worst_streak=st, n_trades=n)
for r in REG:
    if r.get("series") in S: r.update(S[r["series"]])
    if r["id"] in TR: r.update(trade_stats(TR[r["id"]]["r"]))
    elif r.get("series") in TR: r.update(trade_stats(TR[r["series"]]["r"]))
    r.update(SPEC.get(r["id"], {}))
SPD = json.load(open("sp.json"))
# Every variant that was actually run and scored. The first line is the Nov 2026 registry (the big factories); the rest are the
# December counts as written in the result files and commit messages. A study with no logged count adds nothing, so this is a floor.
THEORIES = [
    ("first registry: theory factory, layers, CRT, AVP grid and the rest", 2480000 + 1850000 + 31716 + 540 + 13271040 + 830),
    ("Creative Lab: 12 theories and 8 follow-up questions", 12 + 8),
    ("AVP open-fail: fixed rule, 1:2 only, factory, stops, QT FVG trigger", 9 + 1 + 1728 + 972 + 2916),
    ("BOT NQ: rule matcher v2 and the loop-1 grid", 224 + 162),
    ("Prop Hunt rounds 1-74, the variants with a logged count", 10 + 36 + 40 + 80 + 20 + 51 + 768 + 18 + 39 + 16 + 208 + 384 + 224 + 14 + 120 + 12 + 8 + 128),
    ("research loop: one idea a round", 58),
    ("OTE search: versions tested (ote_search.py run of 9 Dec 2026)", 184000),
    ("ICT lab and OTE decode: strategies", 6 + 3),
]
# Rounds are counted from the logs themselves, so this number moves when a round is written down.
import re
def _rounds():
    prop = max([int(x) for x in re.findall(r"^## Round (\d+)", open("../prop/RESULTS.md", encoding="utf-8").read(), re.M)] or [0])
    m = re.search(r"Rounds done: (\d+)", open("../loop/STATE.md", encoding="utf-8").read())
    return dict(prop=prop, loop=int(m.group(1)) if m else 0)
json.dump(dict(sp=SPD, updated=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), book=BOOK, strategies=REG,
               theories_tested=sum(n for _, n in THEORIES), rounds=_rounds()), open("data.json", "w"))
print("ok", len(REG))
