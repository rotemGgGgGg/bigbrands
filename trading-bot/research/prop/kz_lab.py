"""KZ LAB - the Kill-zone wall (best lead, kz_validate.py) x every tool we have. Fixed BEFORE the run.
Base: levels = high / low / mid of the NY-lunch box (12:00-12:45 NY) on the same weekday, last 4 weeks. At 12:00 the level
nearest to price (5-80 pts). First touch until 16:00 -> fade it with a limit at the level, +20 / -100, 120 min max.

A. FILTERS on the base trade (all known before the touch minute; ES = PSP/SMT market):
   hour       touch 12-13 / 13-14 / 14-15 / 15-16 NY             dist     5-20 / 20-40 / 40-80 pts at 12:00
   ltype      the level is a box high / low / middle               vwapE    the level is on the far side of the ETH VWAP (fade = back to VWAP) yes/no
   vwapR      same with the RTH VWAP                               smt      SMT vs ES before the touch (NQ new 15-min extreme, ES not) yes/no
   fvg        a live 1-min FVG of the fade side overlaps the level yes/no      qtfvg   the same + QT quarter rule yes/no
   vaprev     the level within 5 pts of yesterday's RTH VAH / VAL / POC yes/no  vaout  the level outside yesterday's value area yes/no
   poc        within 5 pts of today's RTH POC so far yes/no        fib      within 5 pts of a 0.5 / 0.618 / 0.705 / 0.786 retrace of 09:30-12:00 yes/no
   avp        inside an AVP zone (+-3 pts) yes/no                  round    within 5 pts of a 100-pt number yes/no
   Per filter the value with the best 2023-24 avg (n >= 25, and better than the base) is chosen; judged ONCE on 2025-26
   against the base and against 200 random subsets of the same size (must beat their 95th pct). 2020-22 = never seen
   by the kill-zone work -> second judge.
B. ENTRIES instead of the limit at the touch (enter at the close of the confirming 1-min candle, same +20 / -100 from there):
   close  a 1-min close back on the fade side within 5 min      ifvg  a 1-min iFVG in the fade direction within 5 / 15 / 30 min
   psp    a 1-min PSP (NQ candle in the fade direction, ES candle the other colour) within 5 / 15 min
C. EXITS: target 10 / 15 / 20 / 25 / 30 / 40 x stop 40 / 60 / 80 / 100 / 120 / 150, and ATR-scaled (14-day RTH range):
   target 0.05 / 0.1 / 0.15 x ATR, stop 0.25 / 0.4 / 0.6 x ATR. Stops < 40 are not allowed (1-min bars cannot judge them).
D. COMBO: A-filters chosen on 2023-24, added in order of their 2023-24 gain while >= 60 trades remain on 2023-24, + the
   best B entry and C exit on 2023-24 -> judged once on 2025-26 and 2020-22.
    python prop\\kz_lab.py      (~5-15 min, loads NQ and ES) -> prop\\kz_lab_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from avp_engine import gaps, fvg_flags
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
KZ, CHECK, END, R0 = (J(12, 0), J(12, 45)), J(12, 0), J(16, 0), J(9, 30)
TP, SL = 20, 100
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def profile(h, l, c, v, a, b):
    """1-pt volume profile of minutes a..b-1 -> (POC, VAL, VAH), 70 % value area"""
    if b <= a: return np.nan, np.nan, np.nan
    tp = np.round((h[a:b] + l[a:b] + c[a:b]) / 3); vv = np.maximum(v[a:b], 1e-9)
    p = pd.Series(vv).groupby(tp).sum().sort_index(); px, vol = p.index.values, p.values; i = int(np.argmax(vol)); lo = hi = i; tot = vol[i]
    while tot < 0.7 * vol.sum() and (lo > 0 or hi < len(vol) - 1):
        up = vol[hi + 1] if hi < len(vol) - 1 else -1; dn = vol[lo - 1] if lo > 0 else -1
        if up >= dn: hi += 1; tot += up
        else: lo -= 1; tot += dn
    return px[i], px[lo], px[hi]


def vwap(h, l, c, v, a, b):
    tp = (h[a:b] + l[a:b] + c[a:b]) / 3; vv = v[a:b]
    return (tp * vv).sum() / vv.sum() if vv.sum() > 0 else tp.mean()


def events(S, SE):
    """-> list of event dicts (base trade + features + confirmation entries), 2020-26"""
    wd = [s["d"].weekday() for s in S]; byd = {s["d"]: s for s in SE}; out = []
    rng_atr = np.array([s["h"][R0:J(16, 0)].max() - s["l"][R0:J(16, 0)].min() for s in S])
    import dfr_zones
    for i in range(30, len(S)):
        s = S[i]
        if s["d"].year < 2020: continue
        src = [j for j in range(i - 1, i - 30, -1) if wd[j] == wd[i]][:4]
        if len(src) < 4: continue
        L = []
        for j in src:
            hh, ll = S[j]["h"][KZ[0]:KZ[1]].max(), S[j]["l"][KZ[0]:KZ[1]].min(); L += [(hh, "high"), (ll, "low"), ((hh + ll) / 2, "mid")]
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]; px = c[CHECK - 1]
        lv, lt = min(L, key=lambda x: abs(x[0] - px)); d = abs(lv - px)
        if not 5 <= d <= 80: continue
        up = int(np.sign(lv - px)); sd = -up                                   # fade side
        hit = np.nonzero((h[CHECK:END] >= lv) if up == 1 else (l[CHECK:END] <= lv))[0]
        if not len(hit): continue
        k = CHECK + int(hit[0]); f = dict(year=s["d"].year)
        f["hour"] = f"{(k + 18 * 60) % 1440 // 60}"; f["dist"] = "5-20" if d <= 20 else "20-40" if d <= 40 else "40-80"; f["ltype"] = lt
        f["vwapE"] = (lv - vwap(h, l, c, v, 0, k)) * up > 0; f["vwapR"] = (lv - vwap(h, l, c, v, R0, k)) * up > 0
        e = byd.get(s["d"]); f["smt"] = None
        if e is not None:
            if up == 1: f["smt"] = bool(h[k - 15:k].max() > h[k - 60:k - 15].max() and not e["h"][k - 15:k].max() > e["h"][k - 60:k - 15].max())
            else: f["smt"] = bool(l[k - 15:k].min() < l[k - 60:k - 15].min() and not e["l"][k - 15:k].min() < e["l"][k - 60:k - 15].min())
        G = gaps(s); a1, q1 = fvg_flags(G, sd, lv - 1, lv + 1, k); f["fvg"], f["qtfvg"] = bool(a1), bool(q1)
        p = S[i - 1]; poc, val, vah = profile(p["h"], p["l"], p["c"], p["v"], R0, J(16, 0))
        f["vaprev"] = min(abs(lv - poc), abs(lv - val), abs(lv - vah)) <= 5; f["vaout"] = (lv > vah) if up == 1 else (lv < val)
        f["poc"] = abs(lv - profile(h, l, c, v, R0, k)[0]) <= 5
        mh, ml = h[R0:CHECK].max(), l[R0:CHECK].min(); fibs = [ml + r * (mh - ml) for r in (0.5, 0.618, 0.705, 0.786, 0.382, 0.295, 0.214)]
        f["fib"] = min(abs(lv - x) for x in fibs) <= 5
        Z = dfr_zones.zones(s, 0.0); f["avp"] = any(a - 3 <= lv <= b + 3 for zz in Z.values() for a, b in zz)
        f["round"] = abs(lv - round(lv / 100) * 100) <= 5
        # confirmation entries: (minute, price) or None
        ent = {}
        x = np.nonzero((c[k:k + 6] < lv) if up == 1 else (c[k:k + 6] > lv))[0]; ent["close"] = (k + int(x[0]), float(c[k + int(x[0])])) if len(x) else None
        gk, glo, ghi, ginv = G[up]                                              # gaps of the approach side; their inversion = fade signal
        for W in (5, 15, 30):
            m = (gk < k) & (gk >= k - 60) & (ginv >= k) & (ginv <= k + W)
            ent[f"ifvg{W}"] = (int(ginv[m].min()), float(c[int(ginv[m].min())])) if m.any() else None
        for W in (5, 15):
            ent[f"psp{W}"] = None
            if e is not None:
                for j in range(k, k + W + 1):
                    if np.sign(c[j] - o[j]) == sd and np.sign(e["c"][j] - e["o"][j]) == -sd: ent[f"psp{W}"] = (j, float(c[j])); break
        out.append(dict(i=i, k=k, sd=sd, lv=float(lv), atr=float(np.mean(rng_atr[i - 14:i])), f=f, ent=ent))
    return out


def pnl(S, E, entry="base", tp=TP, sl=SL, atr=None):
    """-> arrays (year, pts after cost, opposite-side pts) for the events that have this entry"""
    ev, keep = [], []
    for n, x in enumerate(E):
        if entry == "base": ev.append((x["i"], x["k"], x["sd"], x["lv"], True)); keep.append(n)
        elif x["ent"].get(entry): j, p = x["ent"][entry]; ev.append((x["i"], j, x["sd"], p, False)); keep.append(n)
    P = paths(S, ev); y, r, o = [], [], []
    for n, pp in zip(keep, P):
        if pp[0] is None: continue
        t_, s_ = (atr[0] * E[n]["atr"], atr[1] * E[n]["atr"]) if atr else (tp, sl)
        y.append(E[n]["f"]["year"]); r.append(trade(pp[0], t_, s_)[0]); o.append(trade(pp[1], t_, s_)[0])
    return np.array(y), np.array(r), np.array(o), np.array(keep)


def st(r):
    if len(r) < 2: return dict(n=len(r), win=np.nan, avg=np.nan, t=np.nan)
    return dict(n=len(r), win=100 * np.mean(r > 0), avg=r.mean(), t=r.mean() / r.std(ddof=1) * np.sqrt(len(r)))


def fm(x): return f"n {x['n']:4d} win {x['win']:5.1f}% avg {x['avg']:+6.2f} (MNQ ${2 * x['avg']:+6.2f}) t {x['t']:+5.2f}" if x["n"] > 1 else f"n {x['n']}"


PER = {"23-24": (2023, 2024), "25-26": (2025, 2026), "20-22": (2020, 2022)}


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); dfr_zones.SYMBOL = "NQ"
    E = events(S, SE); say(f"KZ LAB: {len(E)} kill-zone wall touches 2020-26 (base: fade the touch, +{TP} / -{SL})\n")
    y, r, o, keep = pnl(S, E); per = {p: (y >= a) & (y <= b) for p, (a, b) in PER.items()}
    for p in PER: say(f"BASE {p}: {fm(st(r[per[p]]))} | opposite side {st(o[per[p]])['avg']:+.2f}")
    rng = np.random.default_rng(9); chosen = {}; imp = []
    say("\n== A. FILTERS (value chosen on 2023-24; judged on 2025-26 vs base and 200 random subsets; 2020-22 second judge)")
    FEAT = {k: sorted({str(x["f"][k]) for x in E if x["f"][k] is not None}) for k in E[0]["f"] if k != "year"}
    for fe, vals in FEAT.items():
        col = np.array([str(E[n]["f"][fe]) for n in keep]); best = None
        for vv in vals:
            m = (col == vv) & per["23-24"]
            if m.sum() >= 25 and (best is None or r[m].mean() > best[1]): best = (vv, r[m].mean())
        if best is None or best[1] <= r[per["23-24"]].mean(): say(f"  {fe:7} no value beats the base on 2023-24"); continue
        vv = best[0]; m = col == vv; chosen[fe] = (vv, best[1])
        b = r[m & per["25-26"]]; frac = (m & per["25-26"]).sum() / max(per["25-26"].sum(), 1); base_b = r[per["25-26"]]
        rs = [rng.choice(base_b, max(int(round(frac * len(base_b))), 2), replace=False).mean() for _ in range(200)] if len(base_b) > 2 else [np.nan]
        p95 = np.nanpercentile(rs, 95); ok = len(b) >= 10 and b.mean() > p95; imp.append(b.mean() > base_b.mean() if len(b) else False)
        c22 = r[m & per["20-22"]]
        say(f"  {fe:7} = {vv:6} | 23-24 {fm(st(r[m & per['23-24']]))}")
        say(f"  {'':7}          | 25-26 {fm(st(b))} | random subsets 95th {p95:+.2f} -> {'PASS' if ok else 'fail'}")
        say(f"  {'':7}          | 20-22 {fm(st(c22))} | base 20-22 {r[per['20-22']].mean():+.2f} -> {'better' if len(c22) > 1 and c22.mean() > r[per['20-22']].mean() else 'not better'}")
    if imp: say(f"  -> {sum(imp)} of {len(imp)} filters chosen on 2023-24 also beat the base on 2025-26 (noise ~50 %)")
    say("\n== B. ENTRIES (confirmation candle instead of the limit at the touch), +20 / -100 from the entry")
    bestE = None
    for en in ("close", "ifvg5", "ifvg15", "ifvg30", "psp5", "psp15"):
        y2, r2, o2, _ = pnl(S, E, en); a = st(r2[(y2 >= 2023) & (y2 <= 2024)])
        say(f"  {en:7} 23-24 {fm(a)}\n  {'':7} 25-26 {fm(st(r2[y2 >= 2025]))} | opposite {st(o2[y2 >= 2025])['avg']:+.2f}\n  {'':7} 20-22 {fm(st(r2[y2 <= 2022]))}")
        if a["n"] >= 25 and a["avg"] > r[per["23-24"]].mean() and (bestE is None or a["avg"] > bestE[1]): bestE = (en, a["avg"])
    say(f"  chosen on 2023-24: {bestE[0] if bestE else 'base (no entry beats it)'}")
    say("\n== C. EXITS (chosen on 2023-24 by avg; stops >= 40 only)")
    grid = [("fix", t_, s_) for t_, s_ in itertools.product((10, 15, 20, 25, 30, 40), (40, 60, 80, 100, 120, 150))] + \
           [("atr", t_, s_) for t_, s_ in itertools.product((0.05, 0.1, 0.15), (0.25, 0.4, 0.6))]
    res = []
    for kind, t_, s_ in grid:
        y3, r3, _, _ = pnl(S, E, "base", t_, s_, (t_, s_) if kind == "atr" else None); res.append((kind, t_, s_, st(r3[(y3 >= 2023) & (y3 <= 2024)]), st(r3[y3 >= 2025]), st(r3[y3 <= 2022])))
    pos = [x for x in res if x[3]["avg"] > 0]; keep_ = sum(1 for x in pos if x[4]["avg"] > 0)
    say(f"  {len(pos)} of {len(res)} exits positive on 2023-24; {keep_} of them positive on 2025-26")
    for x in sorted(res, key=lambda z: -z[3]["avg"])[:8]:
        say(f"  {x[0]} +{x[1]} / -{x[2]}: 23-24 avg {x[3]['avg']:+.2f} win {x[3]['win']:.0f}% | 25-26 avg {x[4]['avg']:+.2f} win {x[4]['win']:.0f}% | 20-22 avg {x[5]['avg']:+.2f}")
    bx = max(res, key=lambda z: z[3]["avg"])
    say("\n== D. COMBO (all filters chosen on 2023-24 + entry + exit chosen on 2023-24) - judged once")
    say(f"  entry {bestE[0] if bestE else 'base'} | exit {bx[0]} +{bx[1]} / -{bx[2]}")
    en = bestE[0] if bestE else "base"
    y4, r4, o4, k4 = pnl(S, E, en, bx[1], bx[2], (bx[1], bx[2]) if bx[0] == "atr" else None)
    m = np.ones(len(r4), bool); used = []; a_ = (y4 >= 2023) & (y4 <= 2024)
    for fe, (vv, _) in sorted(chosen.items(), key=lambda z: -z[1][1]):          # most 2023-24 gain first
        mm = m & np.array([str(E[n]["f"][fe]) == vv for n in k4])
        if (mm & a_).sum() < 60: continue                                          # keep >= 60 trades on 2023-24
        m = mm; used.append(f"{fe}={vv}")
    say(f"  filters stacked (by 2023-24 gain, while >= 60 trades remain): {used or 'none'}")
    for p, (a, b) in PER.items():
        mm = m & (y4 >= a) & (y4 <= b); say(f"  COMBO {p}: {fm(st(r4[mm]))} | opposite side {st(o4[mm])['avg']:+.2f}")
    say("  (few filters at once can leave very few trades: read n first)")
    open(os.path.join(H, "kz_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
