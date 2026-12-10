"""TAL VOL (v6) - the SSMT predicts VOLATILITY, not direction (v5: real SSMT reaches 3R more often AND holds less often than
random ES). So trade the expansion, not a side. Pre-registration: qt/TAL_DOOR.md "v6" (written before any real run).
EVENT: the first wick SSMT of a quarter on the day, session or 90-min cycle (definitions: qt/tal_events.py; door and compass
  ignored - v5 found they add nothing).
BRACKET at the next 5-min open: buy stop 1 tick above NQ's high of the last X minutes, sell stop 1 tick below its low; the
  first one filled inside 60 minutes is the trade (a minute that hits both = a loss of 1R); stop = the other side of the
  box (risk = the box), box >= 0.1 % of price. Exit: target 1R / 2R, or T60 = the close 60 minutes after the fill; always
  flat 15:55. Cost 0.5 pt.
GRID 27 = cycle (day / session / 90 min) x box X (15 / 30 / 60 min) x exit (1R / 2R / T60).
CONTROLS: (a) the SAME bracket at the same minute of the previous session, where no SSMT is required ("any time") - the
  SSMT must beat it by >= 0.05R in both periods; (b) 10 random-ES nulls, each picking its own best of the 27.
YEARS: CHOOSE 2023-24 (highest t, n >= 100), JUDGE 2025-26, 2016-22 information.
PASS (all): judge > 0 & t >= 2 | choose > 0 | costs x2 > 0 | beats the any-time control by 0.05R in both | beats >= 9 nulls.
    python qt\\tal_vol.py [--check]   -> qt\\tal_vol_results.txt
"""
import os, sys, math, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from tal_door import N, TICK, COST, FLAT, LAST, LV, build, path
from tal_factory import Mk, chain_of
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
CH, JU, CF = (2023, 2024), (2025, 2026), (2016, 2022)
GRID = list(itertools.product((2, 3, 4), (15, 30, 60), ("1R", "2R", "T60")))


def run(days, NQ, ES, y0):
    n = len(days); wd, mon, wom, wq, roll = build(days)
    wto = np.full(n, np.nan); mto = np.full(n, np.nan); last_w = last_m = np.nan; cur_mo = None; seen2 = False
    for i, d in enumerate(days):
        if wd[i] == 1: last_w = NQ.o[i * N]
        wto[i] = last_w
        if (d.year, d.month) != cur_mo: cur_mo = (d.year, d.month); seen2 = False
        if wom[i] == 2 and not seen2 and wd[i] <= 1: last_m = NQ.o[i * N]; seen2 = True
        mto[i] = last_m
    wgroups = {}; mgroups = {}
    for i in range(n):
        if wq[i]: wgroups.setdefault((mon[i], wq[i]), []).append(i)
        if wom[i]: mgroups.setdefault((mon[i].year, mon[i].month, wom[i]), []).append(i)
    wkeys = sorted(wgroups); mkeys = sorted(mgroups); wpos = {k: j for j, k in enumerate(wkeys)}; mpos = {k: j for j, k in enumerate(mkeys)}
    ev = []; seenb = set()
    for i in range(1, n):
        if days[i].year < y0: continue
        g0 = i * N; done = set(); dayto = NQ.o[g0 + 360]; pdayto = NQ.o[(i - 1) * N + 360]; end = g0 + FLAT
        for b in range(0, LAST // 5):
            m = 5 * b; g = g0 + m
            q = [wom[i], wq[i], min(m // 360, 3) + 1, (m % 360) // 90 + 1, int((m % 90) // 22.5) + 1]
            CA = chain_of(q, "A")
            t90 = g0 + (m // 90) * 90 + 23; t90 = t90 if g >= t90 else t90 - 90
            tse = g0 + (m // 360) * 360 + 90; tse = tse if g >= tse else tse - 360
            tos = np.array([mto[i], wto[i], dayto if m >= 360 else pdayto, NQ.o[tse] if tse >= 0 else np.nan, NQ.o[t90] if t90 >= 0 else np.nan])
            tos = tos[np.isfinite(tos)]; px = NQ.c[g + 4]
            for k, lv in enumerate(LV):
                if q[k] is None: continue
                if lv in ("m90", "session", "day"):
                    Lq = {"m90": 22.5, "session": 90.0, "day": 360.0}[lv]; qi = int(m // Lq)
                    if lv == "day" and qi > 3: continue
                    cs = g0 + math.ceil(qi * Lq) if lv != "day" else g0 + qi * 360
                    if qi >= 1: ps, pe = g0 + math.ceil((qi - 1) * Lq), cs
                    else: ps, pe = (g0 - math.ceil(Lq) if lv != "day" else g0 - (N - 1080)), g0
                    qid = (lv, cs)
                    PN = (NQ.h[ps:pe].max(), NQ.l[ps:pe].min()); PE = (ES.h[ps:pe].max(), ES.l[ps:pe].min())
                    cur = lambda M, a=cs, e=g + 5: (M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min())
                else:
                    if roll[i]: continue
                    if lv == "week":
                        key = (mon[i], wq[i]); j = wpos[key]
                        if j == 0: continue
                        prev = wgroups[wkeys[j - 1]]; grp = wgroups[key]
                    else:
                        key = (mon[i].year, mon[i].month, wom[i]); j = mpos[key]
                        if j == 0: continue
                        prev = mgroups[mkeys[j - 1]]; grp = mgroups[key]
                    if any(roll[x] for x in prev) or i - prev[-1] > 10: continue
                    before = [x for x in grp if x < i]; qid = (lv, key)
                    PN = (NQ.dh[prev].max(), NQ.dl[prev].min()); PE = (ES.dh[prev].max(), ES.dl[prev].min())
                    def cur(M, Bf=before, a=g0, e=g + 5):
                        r = [M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min()]
                        if Bf: r = [max(r[0], M.dh[Bf].max()), min(r[1], M.dl[Bf].min()), max(r[2], M.dch[Bf].max()), min(r[3], M.dcl[Bf].min())]
                        return r
                CN, CE = cur(NQ), cur(ES)
                bN = (NQ.H5[g // 5], NQ.L5[g // 5], NQ.C5[g // 5], NQ.C5[g // 5]); bE = (ES.H5[g // 5], ES.L5[g // 5], ES.C5[g // 5], ES.C5[g // 5])
                for mode, (ih, il) in (("wick", (0, 1)), ("close", (2, 3))):
                    for side in (-1, 1):
                        if (qid, side, mode) in done: continue
                        x = ih if side == -1 else il
                        bey = (lambda a_, p_: a_ > p_) if side == -1 else (lambda a_, p_: a_ < p_)
                        pN, pE = (PN[0], PE[0]) if side == -1 else (PN[1], PE[1])
                        tn, te = bey(CN[x], pN), bey(CE[x], pE)
                        if tn == te or not ((bey(bN[x], pN) and tn) or (bey(bE[x], pE) and te)): continue
                        done.add((qid, side, mode))
                        if mode == "wick" and k >= 2 and (i, g, k) not in seenb:
                            seenb.add((i, g, k)); ev.append((days[i].year, i, g, k))
    return ev




def bracket(NQ, g, box, ex, end):
    a = g + 5
    if a - box < 0 or a >= end - 5: return None
    hi = NQ.h[a - box:a].max() + TICK; lo = NQ.l[a - box:a].min() - TICK; w = hi - lo
    if w < 0.001 * NQ.o[a] or NQ.o[a] >= hi or NQ.o[a] <= lo: return None
    lim = min(a + 60, end - 1)
    up = np.where(NQ.h[a:lim] >= hi)[0]; dn = np.where(NQ.l[a:lim] <= lo)[0]
    tu = up[0] if len(up) else 10 ** 9; td = dn[0] if len(dn) else 10 ** 9
    if tu == td == 10 ** 9: return None
    if tu == td: return (-1.0, COST / w)
    side, e, sp, f = (1, hi, lo, a + tu) if tu < td else (-1, lo, hi, a + td)
    if ex == "T60":
        stop_end = min(f + 60, end)
        hs = np.where((NQ.l[f:stop_end] <= sp) if side == 1 else (NQ.h[f:stop_end] >= sp))[0]
        if len(hs): return (-1.0, COST / w)
        return ((NQ.c[stop_end - 1] - e) * side / w, COST / w)
    r, _ = path(NQ, f, end, side, e, sp, e + side * (1 if ex == "1R" else 2) * w)
    return (r, COST / w)


def table(ev, NQ, days, shift=0):
    out = {}
    for v in GRID:
        k, box, ex = v; a, b, b2, c = [], [], [], []
        for (y, i, g, kk) in ev:
            if kk != k: continue
            ii = i - shift
            if ii < 1: continue
            gg = g - shift * N
            r = bracket(NQ, gg, box, ex, ii * N + FLAT)
            if r is None: continue
            x = r[0] - r[1]
            if CH[0] <= y <= CH[1]: a.append(x)
            elif JU[0] <= y <= JU[1]: b.append(x); b2.append(r[0] - 2 * r[1])
            elif CF[0] <= y <= CF[1]: c.append(x)
        out[v] = tuple(np.array(z) for z in (a, b, b2, c))
    return out


def st(x):
    if len(x) < 3 or x.std(ddof=1) == 0: return (len(x), float(x.mean()) if len(x) else 0.0, 0.0)
    return (len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def pick(tb):
    best = None
    for v, (a, b, b2, c) in tb.items():
        s = st(a)
        if s[0] >= 100 and (best is None or s[2] > best[1]): best = (v, s[2])
    return best[0] if best else None


def name(v): return f"{LV[v[0]]:7} box {v[1]:2d} min exit {v[2]}"


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    Aa = {s["d"].normalize(): s for s in SN}; Bb = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(Aa) & set(Bb)) if d >= pd.Timestamp("2015-09-01")]
    NQ, ES = Mk([Aa[d] for d in days]), Mk([Bb[d] for d in days])
    say(f"TAL VOL - SSMT then a breakout bracket, {len(GRID)} variants, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d}")
    if "--check" in sys.argv:
        ev = run(days[:120], NQ, ES, days[0].year)
        say(f"check: {len(ev)} SSMT events (day / session / 90 min: {sum(e[3] == 2 for e in ev)} / {sum(e[3] == 3 for e in ev)} / {sum(e[3] == 4 for e in ev)})")
        for e in ev[:5]:
            say(f"  {days[e[1]]:%Y-%m-%d} m {e[2] - e[1] * N:4d} {LV[e[3]]:7} -> " + " ".join(f"{x}: {bracket(NQ, e[2], 30, x, e[1] * N + FLAT)}" for x in ("1R", "2R", "T60")))
        sys.exit()
    ev = run(days, NQ, ES, 2016); tb = table(ev, NQ, days); ct = table(ev, NQ, days, shift=1)
    say(f"{len(ev)} SSMT events 2016-26\n\n## every variant   SSMT: 2016-22 | 2023-24 | 2025-26      || ANY-TIME control: 2023-24 | 2025-26")
    for v in GRID:
        a, b, b2, c = (st(x) for x in tb[v]); ca, cb = st(ct[v][0]), st(ct[v][1])
        say(f"  {name(v):24} {c[1]:+.3f} | n {a[0]:4d} {a[1]:+.3f}R t {a[2]:+5.2f} | n {b[0]:4d} {b[1]:+.3f}R t {b[2]:+5.2f} || {ca[1]:+.3f} | {cb[1]:+.3f}")
    v = pick(tb)
    if v is None: say("VERDICT: DEAD (no variant with 100 trades)"); sys.exit()
    a, b, b2, c = (st(x) for x in tb[v]); ca, cb = st(ct[v][0]), st(ct[v][1])
    say(f"\nCHOSEN: {name(v)} | choose {a[1]:+.3f}R t {a[2]:+.2f} | judge {b[1]:+.3f}R t {b[2]:+.2f} n {b[0]} | x2 {b2[1]:+.3f}R | 2016-22 {c[1]:+.3f}R | any-time {ca[1]:+.3f} / {cb[1]:+.3f}")
    rng_ = np.random.default_rng(19); npk = []
    for k in range(10):
        perm = rng_.permutation(len(days)); evn = run(days, NQ, Mk([Bb[days[j]] for j in perm]), 2023)
        tn = table(evn, NQ, days); vn = pick(tn); npk.append(st(tn[vn][1])[1] if vn else -9.0)
        say(f"  null {k + 1}: picks {name(vn) if vn else '-'} -> judge {npk[-1]:+.3f}R")
    P = {"judge 2025-26 > 0, t >= 2": b[1] > 0 and b[2] >= 2, "choose 2023-24 > 0": a[1] > 0, "costs x2 > 0": b2[1] > 0,
         "beats the any-time control by 0.05R in both": a[1] - ca[1] >= 0.05 and b[1] - cb[1] >= 0.05,
         "beats >= 9 of 10 null picks": sum(b[1] > x for x in npk) >= 9}
    say("\n## PASS / FAIL (fixed before the run)")
    for k2, x in P.items(): say(f"  {'PASS' if x else 'fail'}  {k2}")
    say(f"\nVERDICT: {'ALIVE' if all(P.values()) else 'DEAD'}")
    open(os.path.join(H, "tal_vol_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
