"""AVP touch-and-run (user idea, 04.12.2026). AVP zones = the LVNs of our AVP indicator (allo/avp_port.py, exact Pine
port): composite volume profile of the previous 5 sessions on 5-min bars, 150 rows, LVN < 35% of the local peak, runs
>= 3 rows. Here on real NQ futures volume (Databento), any hour, any day.
Rule: price touches a zone; from the touch, track the extreme price reached (the highest point while it was up there).
If price then falls D points below that high -> SHORT there, stop at that high (one loss = D), target +T. Mirror: falls
into the zone and rises D above the low -> LONG, stop at the low. One trade per zone per session, the first side to trigger.
User's numbers: D = 59, T = 15 (one loss = ~4 wins, coin 80%). Also tried: D 40 / 80, T 10 / 20, and the FADE
(the same trigger, traded back toward the zone).
2023-26, shown 2023-24 and 2025-26 apart, next to the coin line and the random side.
    python prop\\avp_touch.py     (~5 min)  -> prop\\avp_touch_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST


def zones(h, l, v, n_rows=150, thr=0.35, win=20, min_run=3):            # = allo/avp_port.zones
    lo, hi = l.min(), h.max(); rowH = (hi - lo) / n_rows
    if rowH <= 0: return []
    a = np.clip(((l - lo) / rowH).astype(int), 0, n_rows - 1); b = np.clip(((h - lo) / rowH).astype(int), 0, n_rows - 1)
    per = v / (b - a + 1); prof = np.zeros(n_rows + 1); np.add.at(prof, a, per); np.add.at(prof, b + 1, -per); prof = np.cumsum(prof)[:n_rows]
    s = prof.copy(); cnt = np.ones(n_rows); s[1:] += prof[:-1]; cnt[1:] += 1; s[:-1] += prof[1:]; cnt[:-1] += 1; sm = s / cnt
    pk = pd.Series(sm).rolling(2 * win + 1, center=True, min_periods=1).max().values
    idx = np.arange(n_rows); low = (sm < thr * pk) & (idx > 3) & (idx < n_rows - 4); Z = []; r = 0
    while r < n_rows:
        if low[r]:
            e = r
            while e + 1 < n_rows and low[e + 1]: e += 1
            if e - r + 1 >= min_run: Z.append((lo + r * rowH, lo + (e + 1) * rowH))
            r = e + 1
        else: r += 1
    return Z


def bars5(s):
    h, l, v = s["h"].reshape(-1, 5).max(1), s["l"].reshape(-1, 5).min(1), s["v"].reshape(-1, 5).sum(1); return h, l, v


def events(S, D, y0=2023):
    """-> list of (i, k, side, entry px, True) - entry minute k, stop distance = D"""
    ev = []
    for i in range(5, len(S)):
        if S[i]["d"].year < y0: continue
        B = [bars5(S[j]) for j in range(i - 5, i)]
        Z = zones(np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]), np.concatenate([b[2] for b in B]))
        h, l = S[i]["h"], S[i]["l"]
        for bot, top in Z:
            t = np.nonzero((l <= top) & (h >= bot))[0]
            if not len(t): continue
            t0 = t[0]; rmax = np.maximum.accumulate(h[t0:]); rmin = np.minimum.accumulate(l[t0:])
            sh = np.nonzero(l[t0:] <= rmax - D)[0]; lg = np.nonzero(h[t0:] >= rmin + D)[0]
            a = sh[0] if len(sh) else 10**9; b = lg[0] if len(lg) else 10**9
            if a == b == 10**9: continue
            if a == b:                                              # one 1-min bar did both: side by where it closed
                if S[i]["c"][t0 + a] <= rmax[a] - D: b = 10**9
                else: a = 10**9
            if a < b: k = t0 + a; ev.append((i, k, -1, float(rmax[a] - D), True))
            else: k = t0 + b; ev.append((i, k, 1, float(rmin[b] + D), True))
    return ev


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S])
    L_ = [f"AVP touch-and-run - {SYMBOL}, AVP zones on real futures volume, 2023-26", "",
          "run = trade in the direction of the D-point move (user's rule); fade = the other way | win = target before stop", ""]
    for D in (40, 59, 80):
        ev = events(S, D); P = paths(S, ev); y = yr[[e[0] for e in ev]]
        L_.append(f"--- D = {D} pts: {len(ev)} trades ({len(ev) / max(len(set(e[0] for e in ev)), 1):.1f} a day on days with one)")
        for T in (10, 15, 20):
            for per, m in (("2023-24", y <= 2024), ("2025-26", y >= 2025)):
                r = np.array([trade(P[j][0], T, D)[0] for j in range(len(ev)) if m[j] and P[j][0] is not None])
                f = np.array([trade(P[j][1], T, D)[0] for j in range(len(ev)) if m[j] and P[j][1] is not None])
                if len(r) < 20: continue
                L_.append(f"  T{T:2d} {per}: n {len(r):4d} | run win {np.mean(r > 0):5.1%} avg {r.mean():+6.2f} pts | fade win {np.mean(f > 0):5.1%} avg {f.mean():+6.2f} | "
                          f"random side {(np.mean(r > 0) + np.mean(f > 0)) / 2:5.1%} | coin {D / (D + T):.0%} | 1 loss = {(D + COST) / (T - COST):.1f} wins")
        L_.append("")
    open(os.path.join(H, "avp_touch_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
