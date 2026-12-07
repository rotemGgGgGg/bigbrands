"""NOISE BAND - can it be improved? (round 41). Base = the paper rule of noise_engine.py (round 40).
Each FAMILY is changed alone against the base (variants fixed here, before the run):
  F1 band width    sigma x 1.0 (base) / 1.25 / 1.5                      - fewer false breaks?
  F2 trailing stop max(band, VWAP) (base) / VWAP only / band only
  F3 side          both (base) / long only                              - NQ drifts up
  F4 entries a day unlimited (base) / 1 / 2                             - less chop
  F5 last entry    15:30 (base) / 14:00 / 12:00
  F6 vol regime    all days (base) / skip the calmest third / skip the wildest third (14-day vol vs its own past year)
  F7 confirm       band only (base) / band AND VWAP on the same side at entry
  L  late leg      separate trade (Gao et al. 2018): the 16:00->10:00 return's sign, held 15:30 -> 15:55
Score = Sharpe of day returns at 1x. CHOOSE the best variant per family on 2023-24; JUDGE on 2025-26.
  ADOPT = beats base on 2025-26 AND is not worse on 2011-22 (information years, a consistency check only)
  MAYBE = beats base on 2025-26 only        NO = does not beat base on 2025-26
Then all ADOPT changes together, once. L is added only if its own 2025-26 Sharpe > 0 and 2011-22 > 0.
CONTROL (also required for ADOPT): 10 random walks with each day's real volatility. For the chosen variant, the Sharpe
gain over the base on 2011-26 must beat the 95th percentile of its gains on the random walks - on noise, 'trade less'
wins by saving costs; a change that does no better than that is COST-ONLY and not adopted.
    python prop\\noise_improve.py     (~15-30 min)  -> prop\\noise_improve_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1600, FLAT = J(9, 30), J(16, 0), J(15, 55)
BASE = dict(k=1.0, trail="max", side="both", maxn=0, last=J(15, 30), regime="all", confirm=False)
FAM = {"F1 band width": [("k", 1.25), ("k", 1.5)], "F2 trailing": [("trail", "vwap"), ("trail", "band")],
       "F3 side": [("side", "long")], "F4 entries": [("maxn", 1), ("maxn", 2)], "F5 last entry": [("last", J(14, 0)), ("last", J(12, 0))],
       "F6 vol regime": [("regime", "skiplow"), ("regime", "skiphigh")], "F7 confirm": [("confirm", True)]}
PER = [("2011-22", 2011, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def prep(S, lb=14):
    D = []; hist = []; prevc = None; rets = []; vols = []
    for s in S:
        o, h, l, c, v = (np.asarray(s[k][O930:C1600], float) for k in "ohlcv")
        op = o[0]; mv = np.abs(c / op - 1)
        if prevc is not None and len(hist) >= lb and len(rets) >= 14:
            dv = float(np.std(rets[-14:], ddof=1)); past = vols[-252:]
            vq = np.mean(np.array(past) < dv) if len(past) >= 60 else 0.5          # today's 14-day vol vs its past year
            vv = np.where(v > 0, v, 1.0); tp = (h + l + c) / 3
            D.append(dict(d=s["d"], y=s["d"].year, o=o, c=c, vw=np.cumsum(tp * vv) / np.cumsum(vv), sig=np.mean(hist[-lb:], axis=0),
                          ub=max(op, prevc), lb_=min(op, prevc), pc=prevc, vq=vq))
            vols.append(dv)
        if prevc is not None: rets.append(c[-1] / prevc - 1)
        hist.append(mv); prevc = c[-1]
    return D


def day(d, p, cost=0.5):
    """-> day return at 1x notional for the noise band under parameters p"""
    if p["regime"] == "skiplow" and d["vq"] < 1 / 3: return 0.0
    if p["regime"] == "skiphigh" and d["vq"] > 2 / 3: return 0.0
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + p["k"] * d["sig"]); lo = d["lb_"] * (1 - p["k"] * d["sig"])
    pos = 0; e = 0.0; tot = 0.0; n = 0
    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1; px, nxt = c[t], o[t + 1]
        if pos:
            stp = {"max": max(up[t], vw[t]), "vwap": vw[t], "band": up[t]}[p["trail"]] if pos == 1 else \
                  {"max": min(lo[t], vw[t]), "vwap": vw[t], "band": lo[t]}[p["trail"]]
            if (px < stp) if pos == 1 else (px > stp): tot += (nxt - e) * pos - cost; pos = 0
        if pos == 0 and mk <= p["last"] and (p["maxn"] == 0 or n < p["maxn"]):
            sd = 1 if px > up[t] else -1 if px < lo[t] else 0
            if sd and p["confirm"] and ((px <= vw[t]) if sd == 1 else (px >= vw[t])): sd = 0
            if sd == -1 and p["side"] == "long": sd = 0
            if sd: pos, e = sd, nxt; n += 1
    if pos: tot += (c[FLAT - O930 - 1] - e) * pos - cost
    return tot / o[0]


def late(d, cost=0.5):
    """Gao et al.: sign of (10:00 price / previous close - 1), long/short 15:30 open -> 15:55"""
    o, c = d["o"], d["c"]; r1 = c[J(10, 0) - O930 - 1] / d["pc"] - 1
    if r1 == 0: return 0.0
    sd = 1 if r1 > 0 else -1; e = o[J(15, 30) - O930]; x = c[FLAT - O930 - 1]
    return ((x - e) * sd - cost) / o[0]


def series(D, p): return pd.Series([day(d, p) for d in D], index=[d["y"] for d in D])


def sh(r, a, b):
    x = r[(r.index >= a) & (r.index <= b)].values
    return x.mean() / (x.std(ddof=1) + 1e-12) * np.sqrt(252) if len(x) > 20 else np.nan


def line(nm, r): return f"{nm:26} | " + " | ".join(f"{sh(r, a, b):+6.2f} ({r[(r.index >= a) & (r.index <= b)].mean() * 25200:+5.1f}%)" for _, a, b in PER)


def fmt(key, val): return f"{key}={val if key != 'last' else f'{(val + 18 * 60) // 60 % 24:02d}:{val % 60:02d}'}"


def select(D, quiet=False):
    """-> (base series, {family: (pick, verdict, series)})"""
    rb = series(D, BASE); out = {}
    if not quiet: say(line("BASE", rb))
    for fam, vs in FAM.items():
        if not quiet: say(f"-- {fam}")
        res = {}
        for key, val in vs:
            r = series(D, dict(BASE, **{key: val})); res[(key, val)] = r
            if not quiet: say(line(fmt(key, val), r))
        pick = max(res, key=lambda kv: sh(res[kv], 2023, 2024)); r = res[pick]
        j = sh(r, 2025, 2026) > sh(rb, 2025, 2026); o = sh(r, 2011, 2022) >= sh(rb, 2011, 2022)
        v = "NO (not better on 2023-24)" if not sh(r, 2023, 2024) > sh(rb, 2023, 2024) else "ADOPT" if j and o else "MAYBE" if j else "NO"
        out[fam] = (pick, v, r)
        if not quiet: say(f"   chosen on 2023-24: {fmt(*pick)} -> {v}")
    return rb, out


if __name__ == "__main__":
    import avp_engine2 as E2
    S = E2.load("NQ"); D = prep(S)
    say(f"NOISE BAND - improvements. NQ {D[0]['d']:%Y-%m-%d} .. {D[-1]['d']:%Y-%m-%d}. Cells: Sharpe at 1x (mean % a year at 1x).")
    say(f"{'variant':26} | " + " | ".join(f"{p:^16}" for p, _, _ in PER))
    rb, sel = select(D)
    say("\n-- CONTROL: Sharpe gain of the chosen variant over base, 2011-26, real vs 10 random walks")
    W = [prep(E2.walk(S, 40 + i)) for i in range(10)]; WB = [series(w, BASE) for w in W]
    adopt = {}
    for fam in FAM:
        pick, v, r = sel[fam]; p = dict(BASE, **{pick[0]: pick[1]})
        g = sh(r, 2011, 2026) - sh(rb, 2011, 2026)
        gw = np.array([sh(series(w, p), 2011, 2026) - sh(wb, 2011, 2026) for w, wb in zip(W, WB)]); q = np.percentile(gw, 95)
        ok = v == "ADOPT" and g > q
        say(f"   {fam:15} {fmt(*pick):16} {v:28} real gain {g:+.2f} | noise gain 95th {q:+.2f} -> {'ADOPT' if ok else 'COST-ONLY' if v == 'ADOPT' else '-'}")
        if ok: adopt[pick[0]] = pick[1]
    say("\n-- L late leg (separate trade)")
    rl = pd.Series([late(d) for d in D], index=[d["y"] for d in D]); say(line("late 15:30-15:55", rl))
    l_ok = sh(rl, 2025, 2026) > 0 and sh(rl, 2011, 2022) > 0
    say(f"   correlation with base {np.corrcoef(rb.values, rl.values)[0, 1]:+.2f} -> {'ADD' if l_ok else 'NO'}")
    say("\n######## RESULT")
    rc = series(D, dict(BASE, **adopt))
    say(f"adopted changes: {', '.join(fmt(k, v) for k, v in adopt.items()) if adopt else 'none'}")
    say(line("BASE", rb)); say(line("BASE + adopted", rc))
    if l_ok: say(line("BASE + adopted + late leg", rc + rl))
    say("Judge = 2025-26 column. Changes count only if that column improves; 2023-24 was used to choose.")
    open(os.path.join(H, "noise_improve_results.txt"), "w").write("\n".join(OUT) + "\n")
