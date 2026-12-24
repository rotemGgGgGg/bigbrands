"""Longest winning streaks of the range-edge breakout. Version A: target 3-5 points, version B: 6-10. Stops up to 400, adds of equal size against the move.
Chosen on 23 Oct 2023 - 15 Dec 2025 (26 months, 1-minute bars, realistic fill) by expected streak = 1 / loss rate, the loss rate of a filtered rule shrunk toward the unfiltered one; the tick year is not used here.
A trade is a win only if it is above zero after costs.      python streak_search.py -> picks.json"""
import os, sys, json, itertools, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "wide")); import base as B
O, END, N = B.O, B.END, B.N
WN = [(0, 360, 240), (540, 605, 175), (0, 570, 210), (180, 570, 210), (360, 570, 210), (-360, 570, 210), (570, 585, 195), (570, 600, 180), (570, 630, 150)]
TG = {"A": (3, 4, 5), "B": (6, 7, 8, 10), "B8": (8,), "B10": (10,)}; SL = (40, 60, 100, 150, 200, 300, 400); AD = [(0, 0), (1, 10), (1, 20), (1, 50), (1, 100), (2, 10), (2, 20), (2, 30), (2, 60)]
EX = [(t, s, n, x) for t in (3, 4, 5, 6, 7, 8, 10) for s in SL for n, x in AD if n * x < s]; BIG = 10**6
def path(sg):                                                                             # favourable, adverse, close per minute, from the real fill; same bar rules as wide/base.py
    di, e, m, lv = sg[:, 0].astype(int), sg[:, 1], sg[:, 2].astype(int), sg[:, 3]; T_ = END - m.min(); ix = (m + O)[:, None] + np.arange(T_); bad = ix >= END + O; ix = np.minimum(ix, END + O - 1)
    h, l, c, o = (np.where(bad, np.nan, N[k][di[:, None], ix]).astype(np.float32) for k in "hlco"); o0 = np.where(np.isfinite(o[:, 0]), o[:, 0], lv); px = np.where(e > 0, np.maximum(lv, o0), np.minimum(lv, o0)) + e * B.SLIP
    P, sc = px[:, None], e[:, None]; up, dn = np.where(sc > 0, h - P, P - l), np.where(sc > 0, P - l, h - P); cl = (c - P) * sc; near = np.where(e > 0, h[:, 0] - o0 < o0 - l[:, 0], o0 - l[:, 0] < h[:, 0] - o0)
    dn[:, 0] = np.where(near, dn[:, 0], -cl[:, 0]); od = np.nan_to_num(-(o - P) * sc, nan=-1e9); cl = pd.DataFrame(cl).ffill(axis=1).values
    return np.nan_to_num(up, nan=-1e9), np.nan_to_num(dn, nan=-1e9), cl, od
first = lambda M: np.where(M.any(1), M.argmax(1), BIG)
def results(sg):                                                                          # -> trades x exits, points summed over the units after costs
    up, dn, cl, od = path(sg); n, T = up.shape; r = np.arange(n); col = np.arange(T)[None]; last = END - 1 - sg[:, 2].astype(int); U, W = np.maximum.accumulate(up, 1), np.maximum.accumulate(dn, 1); out = np.empty((n, len(EX)), np.float32); C = {}
    ge = lambda x: C.setdefault(("w", x), first(W >= x))
    def tgt(t, a, at): k = (t, at); C[k] = C[k] if k in C else (first(U >= t + .25) if at is None else first((up >= t + .25) & (col > a[:, None]))); return C[k]
    for j, (t, s, na, x) in enumerate(EX):
        b = ge(s); done = np.zeros(n, bool); res = np.zeros(n)
        for q in range(na + 1):                                                           # q adds already filled; all units leave at the average + t
            avg = -x * q / 2; a = tgt(t + avg, ge(q * x + .25) if q else None, (q, x) if q else None); nx = ge((q + 1) * x + .25) if q < na else np.full(n, BIG)
            win = ~done & (a <= last) & ((a < np.minimum(b, nx)) | ((a == 0) & (q == 0))); res[win] = (q + 1) * (t - B.COMM); done |= win; go = ~done & (nx <= last) & (nx <= b); stop = ~done & ~go
            if stop.any():
                hit = stop & (b <= last); worst = -np.maximum(s, np.where(b > 0, od[r, np.minimum(b, T - 1)], 0)) - B.STOPSLIP; end = np.where(hit, worst, np.nan_to_num(cl[r, last]) - B.TIMESLIP); res[stop] = ((q + 1) * (end - avg - B.COMM))[stop]; done |= stop
        out[:, j] = res
    return out
def streaks(w):                                                                           # longest and all runs of wins
    c = np.flatnonzero(np.r_[True, ~w, True]); g = np.diff(c) - 1; return int(g.max()), g
def table(rows):
    out = []
    for a, b, u in WN: sg = B.signals(a, b, u, 1, "follow", rows); F = B.filters(sg, a, b, "follow"); out.append((sg, np.stack([F[i] & F[j] for i, j in B.COMBO]), results(sg)))
    return out
SETS = [(i,) for i in range(len(WN))] + [(0, 1), (0, 6), (0, 7), (0, 8)]                  # pairs only where the two bots do not trade the same hours, so no touch is counted twice
K = 300                                                                                   # a filter is pulled toward its unfiltered rule as if it had 300 more trades of it
def pull(TB, st, f, j):
    sg = np.concatenate([TB[i][0][TB[i][1][f]] for i in st]); x = np.concatenate([TB[i][2][TB[i][1][f], j] for i in st]); o = np.lexsort((sg[:, 2], sg[:, 0])); return sg[o], x[o]
hm = lambda x: f"{(x % 1440) // 60:02d}:{x % 60:02d}"
def name(p): t, s, n, x = EX[p["ex"]]; f = [B.FN[k] for k in B.COMBO[p["f"]] if k]; return " + ".join(f"{hm(WN[i][0])}-{hm(WN[i][1])} until {hm(WN[i][1] + WN[i][2])}" for i in SETS[p["set"]]) + f" | target {t} stop {s}" + (f" adds {n} x {x}" if n else "") + (" | " + ", ".join(f) if f else "")
def summary(x): w = x > 0; L, g = streaks(w); return dict(n=len(x), losers=int((~w).sum()), win=float(w.mean()), longest=L, avg=float(w.sum() / ((~w).sum() + 1)), median=float(np.median(g)), mean=float(x.mean()), avg_loss=float(x[~w].mean()) if (~w).any() else 0., total=float(x.sum()))
if __name__ == "__main__":
    t0 = time.time(); TB = table(B.rows(B.SEL0, B.SEL1)); print(f"{time.time()-t0:.0f}s, trades per window", [len(x[0]) for x in TB], "| combinations", f"{len(SETS)*len(EX)*len(B.COMBO):,}", flush=True)
    cnt = [M.sum(1) for _, M, _ in TB]; los = [M.astype(np.float32) @ (X <= 0).astype(np.float32) for _, M, X in TB]; tot = [M.astype(np.float32) @ X for _, M, X in TB]; ANY = {}
    for nm, tg in TG.items():
        ok = np.array([e[0] in tg for e in EX]); R = []
        for q, st in enumerate(SETS):
            n = sum(cnt[i] for i in st)[:, None]; l = sum(los[i] for i in st); s = sum(tot[i] for i in st); a = (n + K) / (l + K * l[:1] / n[:1] + 1); a = np.where((n >= 250) & (s > 0) & ok[None], a, 0); idx = np.argpartition(-a, 40, None)[:40]; R += [(float(a.flat[k]), q, *np.unravel_index(k, a.shape)) for k in idx if a.flat[k] > 0]
        R.sort(key=lambda r: -r[0]); print(f"\n{nm}: candidates with 250+ trades and a profit: {len(R)}"); out, seen = [], {}
        for a, q, f, j in R:
            k = (q, f)                                                                    # variety: one exit per window and filter, three per window set
            if k in seen or sum(1 for z in seen if z[0] == q) >= 3: continue
            seen[k] = 1; p = dict(set=int(q), f=int(f), ex=int(j)); p["name"] = name(p); p["score"] = a; p["sel"] = summary(pull(TB, SETS[q], f, j)[1]); out.append(p)
            if len(out) == (10 if len(tg) > 1 else 4): break
        for p in out: v = p["sel"]; print(f"  score {p['score']:.0f} avg {v['avg']:.0f} longest {v['longest']} | {v['n']} trades, {v['losers']} losers, win {v['win']:.1%}, mean {v['mean']:+.2f}, avg loss {v['avg_loss']:.0f} | {p['name']}")
        ANY[nm] = out
    base = dict(set=SETS.index((0, 1)), f=0)
    for t, s, n, x in ((4, 60, 0, 0), (4, 200, 0, 0), (4, 400, 0, 0), (8, 60, 0, 0), (8, 200, 0, 0), (10, 200, 0, 0), (10, 400, 0, 0), (8, 200, 2, 30), (10, 200, 2, 60)):
        p = dict(base, ex=EX.index((t, s, n, x))); v = summary(pull(TB, (0, 1), 0, p["ex"])[1]); print(f"  plain: avg {v['avg']:.0f} longest {v['longest']} | {v['n']} trades, {v['losers']} losers, win {v['win']:.1%}, mean {v['mean']:+.2f} | {name(p)}")
    json.dump(ANY, open(os.path.join(H, "picks.json"), "w"), indent=1); print(f"{time.time()-t0:.0f}s")
