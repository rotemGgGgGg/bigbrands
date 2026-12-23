"""Shared base of the big search: session x minute matrices, signals of any range window, and his 28 charted trades.
    python botnq/big_base.py -> which windows keep 27 of 28 and all three 16 Dec entries (big_windows.csv in BT_TMP)"""
import os, sys, pickle, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); TMP = os.environ["BT_TMP"]; CACHE = os.path.join(TMP, "big_base.pkl")
def build():
    src = open(os.path.join(H, "exit_fit.py"), encoding="utf8").read().split("rows, F, G, L")[0]; g = {"__file__": os.path.join(H, "exit_fit.py"), "__name__": "x"}; exec(src, g)
    X, m, sv, b0, b1, M = (g[k] for k in ("X", "m", "sv", "b0", "b1", "M")); days = []; Z = {k: [] for k in ("o", "h", "l", "c", "vw", "mss15m", "mss1h", "mss4h")}
    tpv = ((X.h + X.l + X.c) / 3 * X.v).values; v = X.v.values; cols = {k: X[k].values for k in "ohlc"}
    for a, b in zip(b0, b1):
        d = pd.Timestamp(sv[a])
        if b - a < 600 or d.weekday() >= 5: continue
        j = m[a:b] + 360; ok = (j >= 0) & (j < 1380); days.append(d)
        for k in "ohlc": r = np.full(1380, np.nan, np.float32); r[j[ok]] = cols[k][a:b][ok]; Z[k].append(r)
        r = np.full(1380, np.nan, np.float32); r[j[ok]] = (np.cumsum(tpv[a:b]) / np.maximum(np.cumsum(v[a:b]), 1))[ok]; Z["vw"].append(r)
        for k in ("mss15m", "mss1h", "mss4h"): r = np.zeros(1380, np.int8); r[j[ok]] = np.asarray(M[k])[a:b][ok]; Z[k].append(r)
    Z = {k: np.stack(q) for k, q in Z.items()}; Z["days"] = pd.DatetimeIndex(days); pickle.dump(Z, open(CACHE, "wb")); return Z
Z = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else build(); DAYS = Z["days"]; USE = np.flatnonzero(DAYS >= "2023-10-23")
TX = [(pd.Timestamp(a), 1 if s == "long" else -1, x, y) for a, s, x, y in pd.read_csv(os.path.join(H, "trades_exact.csv"))[["date", "side", "t0", "t1"]].values] + [(pd.Timestamp("2026-12-16"), s, a, b) for s, a, b in ((-1, "13:02", "13:03"), (1, "14:32", "14:33"), (-1, "18:02", "18:03"))]
mn = lambda s: int(s[:2]) * 60 + int(s[3:]) - 420
HIS = [(int(DAYS.get_loc(d)), s, mn(a), mn(b)) for d, s, a, b in TX]
def signals(r0, r1, t1, k):
    """first time each side is reached, k ticks beyond the range r0..r1 (minutes from midnight), until t1 -> arrays day index, side, minute, level, range"""
    A = slice(r0 + 360, r1 + 360); W = slice(r1 + 360, t1 + 360); out = []
    with np.errstate(all="ignore"):
        hi, lo = np.nanmax(Z["h"][USE, A], 1), np.nanmin(Z["l"][USE, A], 1)
    for s, x, lv in ((1, np.nan_to_num(Z["h"][USE, W], nan=-1e9), hi + k * .25), (-1, np.nan_to_num(-Z["l"][USE, W], nan=-1e9), -lo + k * .25)):
        hit = x >= lv[:, None]; ok = hit.any(1) & np.isfinite(hi) & np.isfinite(lo); mi = hit.argmax(1) + r1; q = np.flatnonzero(ok); o = Z["o"][USE[q], mi[q] + 360]; px = np.maximum(lv[q], o * s) * s
        out.append(np.stack([USE[q], np.full(len(q), s), mi[q], px, (hi - lo)[q]]))
    S = np.concatenate(out, 1).T; return S[np.lexsort((S[:, 2], S[:, 0]))]
def hits(S):
    D = {(int(a), int(b)): c for a, b, c in S[:, :3]}; return np.array([(d, s) in D and x <= D[(d, s)] <= y for d, s, x, y in HIS])
if __name__ == "__main__":
    print(len(DAYS), DAYS[0].date(), DAYS[-1].date()); out = []; tot = 0
    B1 = [(1, a, b, t, k) for a in range(-60, 61, 5) for b in range(330, 391, 5) for t in (510, 540, 570, 600, 630, 660) for k in (0, 1, 2, 4)]
    B2 = [(2, a, b, t, k) for a in range(525, 556, 5) for b in range(600, 611, 1) for t in (690, 720, 750, 780, 810, 840) for k in (0, 1, 2, 4)]
    H1, H2 = {}, {}
    for bot, a, b, t, k in B1 + B2: (H1 if bot == 1 else H2)[(a, b, t, k)] = hits(signals(a, b, t, k))
    best = 0; ok = []
    for k in (0, 1, 2, 4):
        u, v = [x for x in H1 if x[3] == k], [x for x in H2 if x[3] == k]; P = np.array([H1[x] for x in u]); Q = np.array([H2[x] for x in v]); n = (P[:, None] | Q[None]); c = n.sum(2); g = n[..., -3:].all(2)
        print(f"entry {k} ticks through: best {c.max()} of 28; pairs with 27+: {(c>=27).sum()}, and all three of 16 Dec: {((c>=27)&g).sum()} of {c.size}"); ok += [(*u[i], *v[j]) for i, j in np.argwhere((c >= 27) & g)]
    W = pd.DataFrame(ok, columns="a1 b1 t1 k a2 b2 t2 k2".split()); W.to_csv(os.path.join(TMP, "big_windows.csv"), index=False)
    for c in W.columns: print(c, W[c].value_counts().sort_index().to_dict())
    print("distinct trade lists: bot 1", len({signals(a, b, t, k).tobytes() for a, b, t, k in W[["a1", "b1", "t1", "k"]].drop_duplicates().values}), "bot 2", len({signals(a, b, t, k).tobytes() for a, b, t, k in W[["a2", "b2", "t2", "k2"]].drop_duplicates().values}))
