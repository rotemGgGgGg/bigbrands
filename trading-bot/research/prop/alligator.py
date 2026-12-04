"""Alligator idea (user, 04.12.2026). Bill Williams' Alligator on the 5-min chart: Jaw (blue) SMMA13 of the median price
shifted 8 bars, Teeth (red) SMMA8 shifted 5, Lips (green) SMMA5 shifted 3. From 16:00 Israel = 09:00 New York, when two of
the three lines cross on a closed 5-min bar, FADE the way price came: the faster line crossing UP (price came from below)
-> short; crossing DOWN -> long. User's exit: target 10 pts, stop 100 pts (one loss = 10 wins, coin = 91%).
My additions so we learn more: which pair crosses (any / lips-teeth / teeth-jaw / lips-jaw), first signal only or up to 3
a day until 12:00 NY, the same signal traded WITH the move instead of against it, and targets 10/20 with stops 30-100.
2023-26 data: chosen nothing (rule fixed), shown 2023-24 and 2025-26 apart, next to the coin line and the random side.
    python prop\\alligator.py     (~3-5 min)  -> prop\\alligator_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
EXITS = ((10, 100), (10, 50), (10, 30), (20, 100), (20, 60))


def smma(x, n):
    out = np.empty_like(x); out[0] = x[0]
    for t in range(1, len(x)): out[t] = (out[t - 1] * (n - 1) + x[t]) / n
    return out


def signals(S, y0=2023):
    """-> {(pair, mode): [(i, k, side_fade, px, False)]}"""
    sel = [i for i, s in enumerate(S) if s["d"].year >= y0 - 1]
    bars = []                                                   # 5-min bars across sessions: (i, last minute k, h, l, c)
    for i in sel:
        s = S[i]
        for k in range(4, 1380, 5): bars.append((i, k, s["h"][k - 4:k + 1].max(), s["l"][k - 4:k + 1].min(), s["c"][k]))
    I, K, Hh, Ll, C = (np.array(z) for z in zip(*bars)); med = (Hh + Ll) / 2
    def sh(x, n): return np.r_[np.full(n, np.nan), x[:-n]]
    jaw, teeth, lips = sh(smma(med, 13), 8), sh(smma(med, 8), 5), sh(smma(med, 5), 3)
    pairs = {"lips-teeth": (lips, teeth), "teeth-jaw": (teeth, jaw), "lips-jaw": (lips, jaw)}
    out = {}
    for mode, last in (("first", 1), ("3/day", 3)):
        for pname in ("any",) + tuple(pairs):
            ev, cnt = [], {}
            for b in range(1, len(C)):
                i, k = int(I[b]), int(K[b])
                if S[i]["d"].year < y0 or not (J(9, 0) <= k < J(12, 0)) or cnt.get(i, 0) >= last: continue
                side = 0
                for pn, (f, s_) in pairs.items():
                    if pname != "any" and pn != pname: continue
                    d0, d1 = f[b - 1] - s_[b - 1], f[b] - s_[b]
                    if np.isnan(d0) or np.isnan(d1): continue
                    if d0 <= 0 < d1: side = -1; break               # fast line crossed UP: came from below -> short
                    if d0 >= 0 > d1: side = 1; break
                if side: ev.append((i, k, side, float(C[b]), False)); cnt[i] = cnt.get(i, 0) + 1
            out[(pname, mode)] = ev
    return out


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); E = signals(S)
    L_ = [f"Alligator fade - {SYMBOL} 5-min, from 09:00 NY (16:00 Israel), 2023-26", "",
          "win = target before stop (time exit after 120 min counts by its sign) | 1 loss = wins it erases after 0.5 pt cost a side", ""]
    for (pname, mode), ev in E.items():
        if len(ev) < 50: continue
        P = paths(S, ev); y = yr[[e[0] for e in ev]]
        L_.append(f"--- cross: {pname}, {mode} ({len(ev)} signals, {len(ev) / max(len(set(e[0] for e in ev)), 1):.1f}/day on days with one)")
        for tp, sl in EXITS:
            for per, m in (("2023-24", y <= 2024), ("2025-26", y >= 2025)):
                r = np.array([trade(P[j][0], tp, sl)[0] for j in range(len(ev)) if m[j] and P[j][0] is not None])
                w = np.array([trade(P[j][1], tp, sl)[0] for j in range(len(ev)) if m[j] and P[j][1] is not None])
                if len(r) < 20: continue
                L_.append(f"  T{tp:2d}/S{sl:3d} {per}: n {len(r):4d} | fade win {np.mean(r > 0):5.1%} avg {r.mean():+6.2f} pts | "
                          f"with-the-move win {np.mean(w > 0):5.1%} avg {w.mean():+6.2f} | coin {sl / (sl + tp):.0%} | 1 loss = {(sl + COST) / (tp - COST):.1f} wins")
        L_.append("")
    open(os.path.join(H, "alligator_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
