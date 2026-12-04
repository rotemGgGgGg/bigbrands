"""Kill zone levels (user idea, 05.12.2026). Kill zone = NY lunch 12:00-12:45 New York (the yellow one, used before in
bias369). For today, take the kill-zone box (high / low / middle) of the SAME weekday in each of the last 4 weeks ->
12 levels. At the check time (09:30 or 12:00 NY) take the level nearest to price (5-80 pts away).
  magnet : trade toward it at the check, target = the level, stop = k x the distance (one loss = k wins)
  wall   : wait for the first touch of that level (until 16:00), fade it: target T, stop S (fixed points)
Control: the same with 4 RANDOM earlier sessions of the last 20 (is 'same weekday' special?). 2023-26, split 23-24 / 25-26,
next to the same minutes with a random side.
    python prop\\killzone.py     (~3-5 min)  -> prop\\killzone_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
KZ = (J(12, 0), J(12, 45)); Y0 = 2023


def levels(S, src):
    out = []
    for j in src:
        h, l = S[j]["h"][KZ[0]:KZ[1]].max(), S[j]["l"][KZ[0]:KZ[1]].min(); out += [h, l, (h + l) / 2]
    return out


def build(S, check, ctrl, rng):
    M, W = [], []
    wd = [s["d"].weekday() for s in S]
    for i in range(25, len(S)):
        s = S[i]
        if s["d"].year < Y0: continue
        if ctrl: src = list(rng.choice(np.arange(i - 20, i), 4, replace=False))
        else:
            src = [j for j in range(i - 1, i - 25, -1) if wd[j] == wd[i]][:4]
            if len(src) < 4: continue
        h, l, c = s["h"], s["l"], s["c"]; px = c[check - 1]; L = levels(S, src)
        lv = min(L, key=lambda x: abs(x - px)); d = abs(lv - px)
        if not 5 <= d <= 80: continue
        sd = int(np.sign(lv - px)); M.append((i, check - 1, sd, float(px), False, d))
        hit = np.nonzero((h[check:J(16, 0)] >= lv) if sd == 1 else (l[check:J(16, 0)] <= lv))[0]
        if len(hit): W.append((i, check + hit[0], -sd, float(lv), True, d))
    return M, W


def score(S, ev, yr, tp_sl, rel):
    P = paths(S, [e[:5] for e in ev]); y = yr[[e[0] for e in ev]]; res = {}
    for per, m in (("23-24", y <= 2024), ("25-26", y >= 2025)):
        r, o = [], []
        for j, e in enumerate(ev):
            if not m[j] or P[j][0] is None: continue
            T, Sl = ((e[5], tp_sl * e[5]) if rel else tp_sl)
            r.append(trade(P[j][0], T, Sl)[0]); o.append(trade(P[j][1], T, Sl)[0])
        r, o = np.array(r), np.array(o); res[per] = (len(r), np.mean(r > 0) if len(r) else np.nan, r.mean() if len(r) else np.nan, (r.mean() + o.mean()) / 2 if len(r) else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); rng = np.random.default_rng(4)
    L_ = [f"Kill zone (NY lunch 12:00-12:45) levels, same weekday x 4 weeks - {SYMBOL} 2023-26", "",
          f"{'strategy':52} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rand 25-26':>10}"]
    for cname, check in (("09:30", J(9, 30)), ("12:00", J(12, 0))):
        for ctrl in (False, True):
            M, W = build(S, check, ctrl, rng); tag = "4 random days" if ctrl else "same weekday"
            for k in (1, 2, 3, 4, 5):
                r = score(S, M, yr, k, True)
                L_.append(f"{'magnet ' + cname + ', ' + tag + f', stop {k}x':52} {r['23-24'][1]:9.1%} {r['25-26'][1]:9.1%} {f'~{k} wins':>9} {r['23-24'][2]:+9.2f} {r['25-26'][2]:+9.2f} {r['25-26'][3]:+10.2f}")
            for tp, sl in ((10, 20), (10, 40), (20, 40), (20, 60), (20, 100)):
                r = score(S, W, yr, (tp, sl), False)
                L_.append(f"{'wall ' + cname + ', ' + tag + f', +{tp}/-{sl}':52} {r['23-24'][1]:9.1%} {r['25-26'][1]:9.1%} {f'{(sl + COST) / (tp - COST):.1f} wins':>9} {r['23-24'][2]:+9.2f} {r['25-26'][2]:+9.2f} {r['25-26'][3]:+10.2f}")
            L_.append(f"  ({len(M)} magnet days, {len(W)} wall touches)")
        L_.append("")
    open(os.path.join(H, "killzone_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
