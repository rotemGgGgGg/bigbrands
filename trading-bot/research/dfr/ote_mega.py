"""OTE MEGA TEST (NQ, 2020-2026): can any model we ever had make OTE better?

Base OTE (from ote_live.py): zigzag legs on 1-minute NQ (reversal 0.25%), entry limit at 0.705 of the leg filled only
if price trades 2 ticks through, stop 2 ticks beyond the leg origin A, target B + 0.27 x leg, entries 09:30-15:45 NY,
flat 15:45, 1 pt cost. A fill minute that also touches the stop is a loss.

PART A  OTE itself: entry 0.62 / 0.705 / 0.79 x stop (A / half-way to A) x target (B, +0.27, +0.618, +1.0) = 24.
PART B  every model as a filter on the base trades, both ways ("only when X" and "only when not X"): RDM, Noise Band,
        AVP blue / ladder, DFR, 369 bias, 4H EQ premium-discount, VXN regime, 10AM side, weekly bias, opening volume,
        gap, overnight range, yesterday's candle, VWAP side, open side, FVG inside the leg, ICT macro minutes, leg size,
        leg speed, retrace speed, after a win, first trade of the day, long/short, AM/PM, mid-week.
        CONTROL: 300 random filters that keep the same share of trades. A filter is BETTER only if it improves the
        2020-23 average AND the 2024-26 average AND beats the random filters on 2024-26 with p < 0.01.
PART C  pairs of the 6 best filters on 2020-23, judged on 2024-26.
PART D  the best combination on 2020-23, traded one position at a time: win rate, R, daily t, drawdown, years.
Trades in parts A-C are evaluated independently; t is always computed on DAILY sums (no inflation from same-day trades).

    python dfr/ote_mega.py        (~15-30 minutes)
"""
import itertools, os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "allo"))
from dfr_zones import load, zones as day_zones, HP
import ote_zones as OZ
import indicators as ind

TICK, COST, W0, W1, EOD = 0.25, 1.0, 930, 1305, 1305
LEVELS, STOPS, TGTS = (0.62, 0.705, 0.79), ("A", "half"), (0.0, 0.27, 0.618, 1.0)
BASE = (0.705, "A", 0.27)


# ------------------------------------------------------------------------------------------------ day context
def prep(S):
    vx = ind.vxn(); vxd = vx.index.values if len(vx) else np.array([], "datetime64[ns]")
    vxc = vx.values if len(vx) else np.array([]); vxm = pd.Series(vxc).rolling(252, min_periods=50).median().values if len(vx) else vxc
    wk = {}
    for k, s in enumerate(S): wk.setdefault(s["d"].isocalendar()[:2], []).append(k)
    keys = sorted(wk); wbias = {}
    for n, key in enumerate(keys):
        b = 0
        if n:
            ix = wk[keys[n - 1]]; b = int(np.sign(S[ix[-1]]["c"][1319] - S[ix[0]]["o"][930]))
        for k in wk[key]: wbias[k] = b
    rth_moves = [np.abs(s["c"][930:1320] / s["o"][930] - 1) for s in S]
    for k, s in enumerate(S):
        P = S[k - 1] if k else None
        s["wbias"] = wbias.get(k, 0)
        s["vwap"] = np.cumsum((s["h"] + s["l"] + s["c"]) / 3 * s["v"]) / np.maximum(np.cumsum(s["v"]), 1)
        s["onh"], s["onl"] = s["h"][:930].max(), s["l"][:930].min()
        s["aH"], s["aL"] = s["h"][180:360].max(), s["l"][180:360].min()
        if P is None: continue
        s["ydir"] = int(np.sign(P["c"][1319] - P["o"][930])); s["gap"] = int(np.sign(s["o"][930] - P["c"][1319]))
        td = int(np.sign(s["o"][975] - s["o"][900])); s["rdm"] = td if td and s["ydir"] and td != s["ydir"] else 0
        # 369 bias: yesterday's lunch high/low, last touch wins, tracked from 12:45 yesterday through today
        lh, ll = P["h"][1080:1125].max(), P["l"][1080:1125].min(); st = 0
        for m in range(1125, 1380):
            a_, b_ = P["l"][m] <= ll, P["h"][m] >= lh
            if a_ and not b_: st = 1
            elif b_ and not a_: st = -1
        a_ = s["l"] <= ll; b_ = s["h"] >= lh; bias = np.zeros(1380, int)
        for m in range(1380):
            if a_[m] and not b_[m]: st = 1
            elif b_[m] and not a_[m]: st = -1
            bias[m] = st
        s["bias369"] = bias
        if k >= 15:
            sig = np.mean(rth_moves[k - 14:k], 0); op, pc = s["o"][930], P["c"][1319]
            s["nb_up"], s["nb_lo"] = max(op, pc) * (1 + sig), min(op, pc) * (1 - sig)
        past = S[max(0, k - 20):k]; s["volhi"] = len(past) >= 10 and s["v"][930:960].sum() >= np.median([p["v"][930:960].sum() for p in past])
        q = np.searchsorted(vxd, np.datetime64(s["d"]), side="left") - 1
        s["vxhi"] = bool(q >= 0 and np.isfinite(vxm[q]) and vxc[q] >= vxm[q])
        s["eq"] = [(s["h"][x:y].max() + s["l"][x:y].min()) / 2 for x, y in ((480, 720), (720, 960), (960, 1200))]


def feats(s, d, j, A, B, jA, jB, size, th, band):
    c = s["c"][j]; Z = day_zones(s, 0.0)
    ov = lambda lo, hi: lo <= band[1] and hi >= band[0]
    R = s["aH"] - s["aL"]; dfr = [s["aH"], s["aL"]] + [s["aH"] + k * R for k in (1, 2, 2.5, 4)] + [s["aL"] - k * R for k in (1, 2, 2.5, 4)]
    eq = s["eq"][0] if j < 960 else (s["eq"][1] if j < 1200 else s["eq"][2])
    t = j - 930
    f = {
        "long trade": d == 1,
        "morning 09:30-12:00": j < 1080,
        "mid-week Tue-Thu": s["d"].weekday() in (1, 2, 3),
        "big leg (>1.5x min)": size > 1.5 * th,
        "fast leg (<30 min)": jB - jA < 30,
        "fast retrace (<15 min)": j - jB < 15,
        "with VWAP side": (c - s["vwap"][j]) * d > 0,
        "with the day since 09:30": (c - s["o"][930]) * d > 0,
        "Noise Band momentum agrees": "nb_up" in s and ((d == 1 and c > s["nb_up"][min(t, 389)]) or (d == -1 and c < s["nb_lo"][min(t, 389)])),
        "RDM day agrees": j >= 975 and s.get("rdm", 0) == d,
        "yesterday's candle agrees": s.get("ydir", 0) == d,
        "gap agrees": s.get("gap", 0) == d,
        "outside overnight range (with)": (d == 1 and c > s["onh"]) or (d == -1 and c < s["onl"]),
        "OTE band on AVP blue": ov(*Z["blue"][0]),
        "OTE band on AVP ladder": any(ov(lo, hi) for n in ("L1", "L2", "L3") for lo, hi in Z[n]),
        "OTE band on a DFR level": any(band[0] <= x <= band[1] for x in dfr),
        "369 bias agrees": "bias369" in s and s["bias369"][j] == d,
        "ICT discount/premium (4H EQ)": (d == 1 and c < eq) or (d == -1 and c > eq),
        "VXN above 1y median": bool(s.get("vxhi", False)),
        "with the 10:00 price": j >= 960 and (c - s["c"][959]) * d > 0,
        "weekly bias agrees": s.get("wbias", 0) == d,
        "opening volume high": bool(s.get("volhi", False)),
        "ICT macro minute (:50-:10)": (18 * 60 + j) % 60 >= 50 or (18 * 60 + j) % 60 <= 10,
    }
    h5 = s["h"]; l5 = s["l"]
    f["FVG inside the leg"] = any((h5[k - 2] < l5[k]) if d == 1 else (l5[k - 2] > h5[k]) for k in range(max(jA + 2, 2), jB + 1))
    return f


# ------------------------------------------------------------------------------------------------ events
def events(s, level):
    h, l, c = s["h"], s["l"], s["c"]; th = OZ.TH * s["C"]; out = []
    state, piv, pivT = 0, None, None; hi, lo, hiT, loT = h[OZ.T0], l[OZ.T0], OZ.T0, OZ.T0; legs = {1: None, -1: None}
    for j in range(OZ.T0, EOD):
        for d in (1, -1):
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * level * size
            if (d == 1 and l[j] <= e - 2 * TICK) or (d == -1 and h[j] >= e + 2 * TICK):
                g[2] = True
                if W0 <= j < W1:
                    res, ex = {}, None
                    for stn, tg in itertools.product(STOPS, TGTS):
                        st = A - d * 2 * TICK if stn == "A" else e - d * 0.5 * abs(e - A)
                        tp = B + d * tg * size; R = abs(e - st)
                        if (d == 1 and l[j] <= st) or (d == -1 and h[j] >= st): r, xm = -1.0, j
                        else:
                            sh, sl = h[j + 1:EOD], l[j + 1:EOD]
                            ks = np.flatnonzero(sl <= st if d == 1 else sh >= st); kt = np.flatnonzero(sh >= tp if d == 1 else sl <= tp)
                            ks = ks[0] if len(ks) else None; kt = kt[0] if len(kt) else None
                            if ks is not None and (kt is None or ks <= kt): r, xm = -1.0, j + 1 + ks
                            elif kt is not None: r, xm = (tp - e) * d / R, j + 1 + kt
                            else: r, xm = (c[EOD - 1] - e) * d / R, EOD - 1
                        res[(stn, tg)] = r - COST / R
                        if (stn, tg) == ("A", 0.27): ex = xm
                    band = sorted((B - d * 0.62 * size, B - d * 0.79 * size))
                    out.append(dict(j=j, d=d, res=res, xm=ex, A=A, B=B, jA=g[3], jB=g[4], size=size, th=th, band=band))
        if state == 1:
            if h[j] > hi: hi, hiT = h[j], j; legs[1] = [piv, hi, False, pivT, hiT]
            if l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        elif state == -1:
            if l[j] < lo: lo, loT = l[j], j; legs[-1] = [piv, lo, False, pivT, loT]
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
        else:
            if h[j] > hi: hi, hiT = h[j], j
            if l[j] < lo: lo, loT = l[j], j
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
            elif l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


# ------------------------------------------------------------------------------------------------ stats
def dstat(days, r):
    if len(r) < 20: return len(r), np.nan, np.nan
    df = pd.Series(r).groupby(np.asarray(days)).sum()
    return len(r), float(np.mean(r)), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


def live(evs):
    """one position at a time, in time order within each day"""
    out = []
    for day, g in itertools.groupby(sorted(evs, key=lambda e: (e["day"], e["j"])), key=lambda e: e["day"]):
        free = -1
        for e in g:
            if e["j"] > free: out.append(e); free = e["xm"]
    return out


if __name__ == "__main__":
    S = load(); prep(S); idx = [k for k, s in enumerate(S) if s["d"].year >= 2020 and k >= 20]
    print(f"{len(idx)} sessions {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}\n", flush=True)
    EV = {}
    for lv in LEVELS:
        EV[lv] = []
        for k in idx:
            for e in events(S[k], lv): e["day"] = S[k]["d"]; e["k"] = k; EV[lv].append(e)
        print(f"  entry {lv}: {len(EV[lv])} OTE trades found", flush=True)
    isa = lambda e: e["day"].year <= 2023

    print("\nPART A - OTE itself (all trades, independent)     | 2020-23: n    avgR  t(d) | 2024-26: n    avgR  t(d)")
    A_rows = []
    for lv, stn, tg in itertools.product(LEVELS, STOPS, TGTS):
        E = EV[lv]; a = dstat([e["day"] for e in E if isa(e)], [e["res"][(stn, tg)] for e in E if isa(e)])
        b = dstat([e["day"] for e in E if not isa(e)], [e["res"][(stn, tg)] for e in E if not isa(e)])
        A_rows.append(((lv, stn, tg), a, b))
        print(f"  entry {lv:5} stop {stn:4} target B+{tg:<5}{' <- base' if (lv, stn, tg) == BASE else '        '}  |  {a[0]:6d} {a[1]:+.3f} {a[2]:5.2f} |  {b[0]:6d} {b[1]:+.3f} {b[2]:5.2f}", flush=True)
    bestA = max(A_rows, key=lambda x: x[1][1])
    print(f"  best on 2020-23: {bestA[0]} -> 2024-26 {bestA[2][1]:+.3f}R t {bestA[2][2]:.2f}")

    print("\nPART B - every model as a filter on the base OTE (entry 0.705, stop A, target +0.27)", flush=True)
    E = EV[0.705]; key = ("A", 0.27)
    for e in E: e["f"] = feats(S[e["k"]], e["d"], e["j"], e["A"], e["B"], e["jA"], e["jB"], e["size"], e["th"], e["band"])
    byday = {}
    for e in sorted(E, key=lambda e: (e["day"], e["j"])): byday.setdefault(e["day"], []).append(e)
    for evs in byday.values():
        prev = None
        for n, e in enumerate(evs):
            e["f"]["first trade of the day"] = n == 0
            e["f"]["after a winning trade today"] = prev is not None and prev["xm"] < e["j"] and prev["res"][key] > 0
            prev = e
    r = np.array([e["res"][key] for e in E]); IS = np.array([isa(e) for e in E]); days = np.array([e["day"] for e in E])
    base_a, base_b = dstat(days[IS], r[IS]), dstat(days[~IS], r[~IS])
    print(f"  BASE: 2020-23 {base_a[1]:+.3f}R t {base_a[2]:.2f} (n {base_a[0]}) | 2024-26 {base_b[1]:+.3f}R t {base_b[2]:.2f} (n {base_b[0]})")
    print("  filter                                    keep | 2020-23 avgR  delta  t(d) | 2024-26 avgR  delta  t(d) | random p | verdict")
    rng = np.random.default_rng(42); B_rows = []
    names = list(E[0]["f"].keys())
    for nm, neg in itertools.product(names, (False, True)):
        m = np.array([bool(e["f"][nm]) != neg for e in E])
        if m.sum() < 200 or (~m).sum() < 50: continue
        a, b = dstat(days[IS & m], r[IS & m]), dstat(days[~IS & m], r[~IS & m])
        q = m[~IS].mean(); rb = r[~IS]
        pl = np.array([rb[rng.random(len(rb)) < q].mean() for _ in range(300)]); p = (np.sum(pl >= b[1]) + 1) / 301
        better = a[1] > base_a[1] and b[1] > base_b[1] and p < 0.01
        label = ("NOT " if neg else "") + nm
        B_rows.append((label, m, a, b, p, better))
        print(f"  {label:40} {100 * m.mean():3.0f}% | {a[1]:+.3f} {a[1] - base_a[1]:+.3f} {a[2]:5.2f} | {b[1]:+.3f} {b[1] - base_b[1]:+.3f} {b[2]:5.2f} |  {p:.3f}  | {'BETTER' if better else ''}", flush=True)
    print(f"  {sum(x[5] for x in B_rows)} of {len(B_rows)} filters BETTER (by chance alone about {len(B_rows) * 0.01:.1f})")

    print("\nPART C - pairs of the 6 best filters on 2020-23", flush=True)
    top = sorted(B_rows, key=lambda x: -x[2][1])[:6]; C_rows = []
    for (n1, m1, *_), (n2, m2, *_) in itertools.combinations(top, 2):
        m = m1 & m2
        if m.sum() < 200: continue
        a, b = dstat(days[IS & m], r[IS & m]), dstat(days[~IS & m], r[~IS & m]); C_rows.append((f"{n1} + {n2}", m, a, b))
        print(f"  {n1[:30]:30} + {n2[:30]:30} {100 * m.mean():3.0f}% | 2020-23 {a[1]:+.3f} t {a[2]:5.2f} | 2024-26 {b[1]:+.3f} t {b[2]:5.2f}", flush=True)

    print("\nPART D - the best on 2020-23 (single filter or pair), traded ONE position at a time", flush=True)
    cands = [("base (no filter)", np.ones(len(E), bool))] + [(x[0], x[1]) for x in B_rows] + [(x[0], x[1]) for x in C_rows]
    def lv_stats(mask):
        L = live([e for e, k in zip(E, mask) if k])
        out = {}
        for lo, hi in ((2020, 2023), (2024, 2026)):
            x = [e for e in L if lo <= e["day"].year <= hi]; rr = np.array([e["res"][key] for e in x])
            if len(rr) < 20: out[lo] = None; continue
            dd_ = pd.Series(rr).groupby(np.array([e["day"] for e in x])).sum(); eq = np.cumsum(rr)
            out[lo] = (len(rr), len(rr) / len(dd_), 100 * (rr > 0).mean(), rr.mean(), dd_.mean() / dd_.std(ddof=1) * np.sqrt(len(dd_)),
                       (eq - np.maximum.accumulate(eq)).min(), {y: rr[[e["day"].year == y for e in x]].sum() for y in range(lo, hi + 1)})
        return out
    scored = []
    for nm, mask in cands:
        st_ = lv_stats(mask)
        if st_[2020] is not None and st_[2024] is not None: scored.append((nm, st_))
    if not scored: raise SystemExit("not enough trades for part D")
    base = scored[0]; best = max(scored, key=lambda x: x[1][2020][4])
    for nm, st_ in (base, best):
        a, b = st_[2020], st_[2024]
        print(f"  {nm}")
        print(f"    2020-23: {a[0]} trades, {a[1]:.1f}/day, win {a[2]:.1f}%, {a[3]:+.3f}R/trade, daily t {a[4]:.2f}, maxDD {a[5]:.0f}R")
        print(f"    2024-26: {b[0]} trades, {b[1]:.1f}/day, win {b[2]:.1f}%, {b[3]:+.3f}R/trade, daily t {b[4]:.2f}, maxDD {b[5]:.0f}R")
        print("    by year R: " + "  ".join(f"{y}:{v:+.0f}" for y, v in {**a[6], **b[6]}.items()))
    imp = best[1][2024][3] > base[1][2024][3] and best[1][2024][4] >= 3.0
    print(f"\nVERDICT: {'IMPROVED - ' + best[0] if imp and best[0] != base[0] else 'no filter beats plain OTE on 2024-26'}")
