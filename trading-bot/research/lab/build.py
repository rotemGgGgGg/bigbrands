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
json.dump(dict(sp=SPD, updated=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), book=BOOK, strategies=REG,
               theories_tested=2480000 + 1850000 + 31716 + 540 + 13271040 + 830), open("data.json", "w"))
print("ok", len(REG))
