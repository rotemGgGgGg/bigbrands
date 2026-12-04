"""AVP x 10:00 NY reversal (user idea): NQ tends to reverse around 10:00 NY (17:00 Israel). The trade: at that time
price touches an AVP ladder zone (even a wick) -> fade it, in the direction away from where price came from (open below
the zone -> short, open above -> long). AVP = the user's calibrated indicator: mu = yesterday's 18:00->16:00 VWAP,
S = 0.59 x mean VWAP sigma of the last 3 sessions, zones mu +- k S +- 0.10 S (k = 1..3), blue = previous close x (1 +- 0.0011).
Grid (every combination):
  zones   L1 | L1-3 | L1-3+blue | blue
  window  10:00 candle | 09:55-10:05 | 09:45-10:05 | 09:30-10:05            (first touch in the window)
  entry   lim_near (limit at the near edge, on the touch) | lim_mid | lim_far (limit at the far edge -1 pt, within 15 min)
          rej1 (1-min close back out of the zone) | rej5 (5-min close back out) | brk1 (1-min close through the
          previous 1-min bar) - the last three within 20-30 min of the touch
  stop    struct (far zone edge +3 pts, or the extreme since the touch +3) | fix20 (20 pts)
  target  1R | 2R | 3R | step (one ladder step S)             exit 12:00 NY at the latest; cost 0.5 pt
Limit fills are conservative: in the fill minute only the stop counts.
Edge = R of the fade minus the average of both sides at the same entry (what a coin gets there).
Choose on 2023-24, judge on 2025-26, check 2019-22. Then for the top 5: PLACEBO ZONES (every zone moved 0.3-0.7 S,
20 runs: is it the AVP level or any level?) and PLACEBO TIMES (same rule at 11:00 / 13:00 / 14:30: is it 10:00?).
    python prop\\avp10.py     (~10-30 min)  -> prop\\avp10_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
LAMR, EPS, HH, COST = 0.59 / 1.10, 0.0011, 0.10, 0.5
O930, END = J(9, 30), J(12, 0)
SETS = {"L1": ["L1+", "L1-"], "L1-3": ["L1+", "L1-", "L2+", "L2-", "L3+", "L3-"],
        "L1-3+B": ["L1+", "L1-", "L2+", "L2-", "L3+", "L3-", "B"], "B": ["B"]}
WINS = {"10:00": (J(10, 0), J(10, 5)), "09:55-10:05": (J(9, 55), J(10, 5)), "09:45-10:05": (J(9, 45), J(10, 5)), "09:30-10:05": (J(9, 30), J(10, 5))}
ENTRIES = ["lim_near", "lim_mid", "lim_far", "rej1", "rej5", "brk1"]
STOPS = ["struct", "fix20"]
TGTS = ["1R", "2R", "3R", "step"]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def zones(s, shift=None):
    S = float(s["Sx"]) * LAMR; M = float(s["M"]); C = float(s["C"]); h = HH * S; Z = {}
    for k in (1, 2, 3):
        Z[f"L{k}+"] = (M + k * S - h, M + k * S + h); Z[f"L{k}-"] = (M - k * S - h, M - k * S + h)
    Z["B"] = (C * (1 - EPS), C * (1 + EPS))
    if shift is not None: Z = {n: (a + d, b + d) for (n, (a, b)), d in zip(Z.items(), shift.choice([-1, 1], len(Z)) * shift.uniform(0.3, 0.7, len(Z)) * S)}
    return Z, S


def touch(s, Z, names, win):
    h, l = s["h"], s["l"]; o0 = float(s["o"][O930]); a, b = win
    for m in range(a, b):
        for n in names:
            lo, hi = Z[n]
            if h[m] >= lo and l[m] <= hi:
                if o0 < lo: return m, -1, lo, hi
                if o0 > hi: return m, 1, lo, hi
    return None


def entry(s, ev, kind):
    """-> (minute, price, is_limit, extreme since touch) or None"""
    h, l, c = s["h"], s["l"], s["c"]; m, sd, lo, hi = ev
    near, far = (lo, hi) if sd == -1 else (hi, lo); mid = (lo + hi) / 2
    ext = lambda j: (h[m:j + 1].max() if sd == -1 else l[m:j + 1].min())
    if kind in ("lim_near", "lim_mid", "lim_far"):
        px = {"lim_near": near, "lim_mid": mid, "lim_far": far + sd * 1.0}[kind]
        for j in range(m, min(m + 15, END)):
            if (h[j] >= px) if sd == -1 else (l[j] <= px): return j, px, True, ext(j)
        return None
    for j in range(m + 1, min(m + 30, END)):
        if kind == "rej1" and j <= m + 20 and ((c[j] < lo) if sd == -1 else (c[j] > hi)): return j, c[j], False, ext(j)
        if kind == "rej5" and (j - O930 + 1) % 5 == 0 and ((c[j] < lo) if sd == -1 else (c[j] > hi)): return j, c[j], False, ext(j)
        if kind == "brk1" and j <= m + 20 and ((c[j] < l[j - 1]) if sd == -1 else (c[j] > h[j - 1])): return j, c[j], False, ext(j)
    return None


def path(s, k, e, side, limit):
    st = k if limit else k + 1
    if st >= END: return None
    h, l = s["h"][st:END].astype(float), s["l"][st:END].astype(float)
    adv = (h - e) if side == -1 else (e - l); fav = (e - l) if side == -1 else (h - e)
    if limit: fav = fav.copy(); fav[0] = -1e9
    return np.maximum.accumulate(adv), np.maximum.accumulate(fav), float(s["c"][END - 1]) - e


def outcome(P, side, sl, tp):
    adv, fav, last = P; ia = np.argmax(adv >= sl) if (adv >= sl).any() else 10**9; ib = np.argmax(fav >= tp) if (fav >= tp).any() else 10**9
    if ia <= ib and ia < 10**9: return (-sl - COST) / sl
    if ib < 10**9: return (tp - COST) / sl
    return (last * side - COST) / sl


def day_results(s, Z, S, names, win):
    """-> {(entry, stop, tgt): (R fade, R other side)} for one day"""
    ev = touch(s, Z, names, win)
    if ev is None: return {}
    m, sd, lo, hi = ev; far = hi if sd == -1 else lo; res = {}
    for kind in ENTRIES:
        en = entry(s, ev, kind)
        if en is None: continue
        k, e, lim, ex = en
        Pf, Po = path(s, k, e, sd, lim), path(s, k, e, -sd, lim)
        if Pf is None: continue
        for stp in STOPS:
            if stp == "fix20": sl = 20.0
            else: sl = max(((far + 3) - e) if sd == -1 else (e - (far - 3)), ((ex + 3) - e) if sd == -1 else (e - (ex - 3)), 4.0) if not lim else max(((far + 3) - e) if sd == -1 else (e - (far - 3)), 4.0)
            for tg in TGTS:
                tp = S if tg == "step" else float(tg[0]) * sl
                res[(kind, stp, tg)] = (outcome(Pf, sd, sl, tp), outcome(Po, -sd, sl, tp))
    return res


def collect(S, days, zset, win, shift=None):
    out = {}
    for i in days:
        Z, Sd = zones(S[i], shift)
        for key, r in day_results(S[i], Z, Sd, SETS[zset], win).items(): out.setdefault(key, []).append((i,) + r)
    return out


def st(rows, yr, y0, y1):
    x = np.array([(r[1], r[2]) for r in rows if y0 <= yr[r[0]] <= y1])
    if len(x) < 15: return None
    e = (x[:, 0] - x[:, 1]) / 2
    return dict(n=len(x), win=np.mean(x[:, 0] > 0), R=x[:, 0].mean(), edge=e.mean(), t=e.mean() / (e.std(ddof=1) / np.sqrt(len(e)) + 1e-12),
                tR=x[:, 0].mean() / (x[:, 0].std(ddof=1) / np.sqrt(len(x)) + 1e-12))


def cell(r): return f"{r['n']:4d} {r['win']:4.0%} R {r['R']:+.2f} (t {r['tR']:+4.1f}) edge {r['edge']:+.2f}" if r else f"{'-':>36}"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S]); days = [i for i in range(N) if yr[i] >= 2019]
    say(f"AVP x 10:00 NY reversal. Days {N} ({S[0]['d']:%Y-%m-%d} .. {S[-1]['d']:%Y-%m-%d}); tested 2019-26: {len(days)}.")
    rows = []
    for zset, (wn, win) in itertools.product(SETS, WINS.items()):
        R = collect(S, days, zset, win)
        for key, rr in R.items(): rows.append(((zset, wn) + key, rr))
    say(f"{len(rows)} variants. Cells: trades, win, avg R (t), edge vs both sides. Cost 0.5 pt.\n")
    say(f"{'zones':7} {'window':12} {'entry':9} {'stop':6} {'tgt':4} | {'2023-24 (choose)':^36} | {'2025-26 (judge)':^36} | {'2019-22 (check)':^36}")
    for k, rr in rows:
        a, b, c = st(rr, yr, 2023, 2024), st(rr, yr, 2025, 2026), st(rr, yr, 2019, 2022)
        say(f"{k[0]:7} {k[1]:12} {k[2]:9} {k[3]:6} {k[4]:4} | {cell(a):36} | {cell(b):36} | {cell(c):36}")
    sc = [(k, rr, st(rr, yr, 2023, 2024), st(rr, yr, 2025, 2026), st(rr, yr, 2019, 2022)) for k, rr in rows]
    pos = [x for x in sc if x[2] and x[2]["R"] > 0]; stay = [x for x in pos if x[3] and x[3]["R"] > 0]
    say(f"\nPersistence: {len(pos)} variants with avg R > 0 on 2023-24; {len(stay)} stay > 0 on 2025-26 ({len(stay) / max(len(pos), 1):.0%}; noise ~50%).")
    top = sorted([x for x in sc if x[2] and x[2]["n"] >= 30], key=lambda x: -x[2]["tR"])[:15]
    say("\nTOP 15 by 2023-24 (t of avg R, n >= 30):")
    for k, rr, a, b, c in top:
        ok = b and b["R"] > 0 and b["tR"] >= 2 and c and c["R"] > 0
        say(f"   {' '.join(k):44} 2023-24 {cell(a)} | 2025-26 {cell(b)} | 2019-22 {cell(c)}  {'PASSES' if ok else ''}")
    say("\nPLACEBO for the top 5 (2023-26): zones moved 0.3-0.7 S (20 runs) and the same rule at other times")
    for k, rr, a, b, c in top[:5]:
        zset, wn, kind, stp, tg = k; real = st(rr, yr, 2023, 2026)
        pl = []
        for r in range(20):
            P = collect(S, [i for i in days if yr[i] >= 2023], zset, WINS[wn], np.random.default_rng(900 + r)).get((kind, stp, tg), [])
            x = st(P, yr, 2023, 2026); pl.append(x["R"] if x else np.nan)
        pl = np.array(pl); tline = []
        for hh, mm in ((11, 0), (13, 0), (14, 30)):
            a0, b0 = WINS[wn]; w2 = (J(hh, mm) - (J(10, 5) - a0), J(hh, mm) + (b0 - J(10, 5)) + 5)
            x = st(collect(S, [i for i in days if yr[i] >= 2023], zset, w2).get((kind, stp, tg), []), yr, 2023, 2026)
            tline.append(f"{hh:02d}:{mm:02d} {x['R']:+.2f}" if x else f"{hh:02d}:{mm:02d} -")
        say(f"   {' '.join(k):44} real {real['R'] if real else float('nan'):+.2f} | moved zones mean {np.nanmean(pl):+.2f}, real beats {np.mean(real['R'] > pl) if real else 0:.0%} | other times: " + ", ".join(tline))
    say("\nPASSES = avg R > 0 with t >= 2 on 2025-26 and > 0 on 2019-22. Real AVP must beat >= 95% of moved zones, and 10:00 must beat the other times.")
    open(os.path.join(H, "avp10_results.txt"), "w").write("\n".join(OUT) + "\n")
