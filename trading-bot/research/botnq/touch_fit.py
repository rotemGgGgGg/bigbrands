"""16 Dec solved: his short was filled when price TOUCHED the 00-06 low (26,209.75 at 06:03) and stopped out in the 06:08-06:09 bar (high 26,272).
So the entry is a stop order AT the level. 1 = does 'touch' fit all his bars?  2 = which target / stop fits every known fact:
  16 Dec: 06:03 short loses in 06:08-06:09, 07:32 long and 11:02 short win | no loser 12 Nov - 15 Dec | "since July 25 the bot had not lost" |
  22 losers in 1,777 | net = 778 average wins.     python botnq/touch_fit.py -> botnq/touch_fit.md"""
import os, sys, io, contextlib, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
SRC = open(os.path.join(H, "exit_fit.py"), encoding="utf8").read().split('say(f"trades {T.d.min()')[0]
SRC = SRC.replace("(1, hh[w] > hi, hi), (-1, ll[w] < lo, lo)", "(1, hh[w] >= hi, hi), (-1, ll[w] <= lo, lo)").replace("max(lv + .25, oo[k])", "max(lv, oo[k])").replace("min(lv - .25, oo[k])", "min(lv, oo[k])")
G_ = {"__file__": os.path.join(H, "exit_fit.py"), "__name__": "x"}; exec(SRC, G_); T, FR, GR, F, G, q, n = (G_[k] for k in ("T", "FR", "GR", "F", "G", "q", "n")); OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
T["rng_"] = T.rng; TX = pd.concat([pd.read_csv(os.path.join(H, "trades_exact.csv")), pd.DataFrame([dict(date="2026-12-16", side=s, t0=a, t1=b) for s, a, b in (("short", "13:02", "13:03"), ("long", "14:32", "14:33"), ("short", "18:02", "18:03"))])]); mn = lambda s: int(s[:2]) * 60 + int(s[3:]) - 420
say(f"## 1 - touch entry: {n} trades on 38 months"); hit = 0; used = set()
for t in TX.itertuples():
    w = T[(T.d == pd.Timestamp(t.date)) & (T.s == (1 if t.side == "long" else -1)) & (T.m >= mn(t.t0)) & (T.m <= mn(t.t1))]; hit += len(w) > 0; used |= set(w.index)
    if not len(w): say(f"   not explained: {t.date} {t.t0} {t.side}")
ex = T[T.d.isin(pd.to_datetime(TX.date.unique())) & ~T.index.isin(used)]; say(f"   {hit}/{len(TX)} of his bars; extra signals on his days: " + ("; ".join(f"{r.d.date()} bot {r.bot} {r.m//60:02d}:{r.m%60:02d} {'long' if r.s>0 else 'short'}" for r in ex.itertuples()) or "none"))
HOL = pd.to_datetime(["2026-11-26", "2026-11-27"]); d16 = T.index[(T.d == pd.Timestamp("2026-12-16"))].tolist(); say("   16 Dec: " + "; ".join(f"{T.m[i]//60:02d}:{T.m[i]%60:02d} {'long' if T.s[i]>0 else 'short'} {T.px[i]:.2f} (range {T.rng[i]:.0f})" for i in d16))
one = np.ones(n); live = ((T.d >= "2026-11-12") & (T.d <= "2026-12-15") & ~T.d.isin(HOL)).values; j25 = ((T.d >= "2025-07-25") & (T.d <= "2026-12-15") & ~T.d.isin(HOL)).values
TPs = [(f"+{x} fixed", x * one) for x in (1, 2, 3, 4, 5, 6, 8)] + [(f"+{x} scaled", x * q) for x in (1, 2, 3, 4, 5, 6, 8)] + [(f"+{x:.1%} range", x * T.rng.values) for x in (.005, .01, .015, .02, .03, .05)] + [(f"+{x:.2%} 5d range", x * T.adr.values) for x in (.0025, .005, .0075, .01, .015)]
SLs = [(f"-{x} fixed", x * one) for x in (20, 25, 30, 35, 40, 45, 50, 55, 60)] + [(f"-{x} scaled", x * q) for x in (25, 30, 40, 50, 60)] + [(f"-{x:.0%} range", x * T.rng.values) for x in (.15, .2, .25, .3, .35, .4)] + [(f"-{x:.0%} 5d range", x * T.adr.values) for x in (.04, .06, .08, .1, .12)] + [("-95 fixed", 95 * one), ("-300 scaled", 300 * q)]
res = []
for tn, tp in TPs:
    for sn, sl in SLs:
        a = np.array([np.searchsorted(F[i], tp[i]) for i in range(n)]); b = np.array([np.searchsorted(G[i], sl[i]) for i in range(n)]); N = np.array([len(x) for x in F]); r = np.where(a < b, tp, np.where(b < N, -sl, T["last"].values)); L = r <= 0
        w16 = [("L" if L[i] else "W") for i in d16]; ok16 = w16 == ["L", "W", "W"] and 5 <= b[d16[0]] <= 6; aw = r[~L].mean()
        res.append(dict(tp=tn, sl=sn, losers=L.sum(), win=1 - L.mean(), july=L[j25].sum(), live=L[live].sum(), ok16=ok16, bar=b[d16[0]], sl16=sl[d16[0]], net=r.sum() / aw * 1777 / n, pts=r.sum()))
R = pd.DataFrame(res); say(f"\n## 2 - {len(R)} exits; {R.ok16.sum()} give 16 Dec exactly (loss in the 06:08-06:09 bar, two wins)")
fm = lambda r: f"   {r.tp:16s} {r.sl:16s} | losers {r.losers:4d} ({r.win:.2%} wins) | since 25 Jul 2025: {r.july:3d} | 12 Nov-15 Dec: {r.live} | net {r.net:+6.0f} wins ({r.pts:+.0f} pts) | 16 Dec {'ok' if r.ok16 else 'no'} (stop {r.sl16:.0f})"
say("   fewest losers among those that fit 16 Dec:"); [say(fm(r)) for r in R[R.ok16].sort_values(["losers", "live"]).head(8).itertuples()]
say("   fewest losers in his shown month among those:"); [say(fm(r)) for r in R[R.ok16].sort_values(["live", "losers"]).head(6).itertuples()]
say("   for comparison, stop 95 / 300 (no loss on 16 Dec if 'no'):"); [say(fm(r)) for r in R[R.sl.isin(["-95 fixed", "-300 scaled"]) & R.tp.isin(["+3 scaled", "+4 scaled"])].itertuples()]
say("\n## 3 - +3 and +4 with stops 50-60, and with the 1H-structure filter"); h1 = T.mss1h.values.astype(bool)
for tp0 in (3, 4):
    for sl0 in (50, 60):
        for nm, k in (("fixed", one), ("scaled", q)):
            tp, sl = tp0 * k, sl0 * k; a = np.array([np.searchsorted(F[i], tp[i]) for i in range(n)]); b = np.array([np.searchsorted(G[i], sl[i]) for i in range(n)]); N = np.array([len(x) for x in F]); r = np.where(a < b, tp, np.where(b < N, -sl, T["last"].values)); L = r <= 0
            say(f"   +{tp0}/-{sl0} {nm:6s}: all {n} trades, {L.sum()} losers, since 25 Jul 2025 {L[j25].sum()}, {r.sum():+.0f} pts | 1H: {h1.sum()} trades, {L[h1].sum()} losers, since 25 Jul 2025 {L[h1&j25].sum()}, {r[h1].sum():+.0f} pts")
say("   16 Dec trades that agree with the 1H structure: " + ", ".join(f"{T.m[i]//60:02d}:{T.m[i]%60:02d} {'yes' if h1[i] else 'NO'}" for i in d16))
u = 188 / 3; say(f"   dollars: $188 / 3 pts = ${u:.0f} a point = {u/2:.0f} MNQ; one 60-pt loss - two wins = -${60*u-376:.0f}, with $1.34 x {u/2:.0f} x 3 fees -${60*u-376+1.34*u/2*3:.0f} (he showed -$3,515.18)")
u4 = 188 / 4; say(f"   the same with +4: {u4/2:.0f} MNQ, stop needed for -$3,515 = {(3515.18+376-1.34*u4/2*3)/u4:.0f} pts (possible: 19-62)")
open(os.path.join(H, "touch_fit.md"), "w").write("\n".join(OUT) + "\n"); T.assign(i=range(n)).to_csv(os.path.join(os.environ["BT_TMP"], "touch_T.csv"), index=False)
