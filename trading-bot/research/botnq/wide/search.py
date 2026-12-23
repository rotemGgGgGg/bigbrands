"""The search, on the selection days only (23 Oct 2023 - 15 Dec 2025). For every entry x exit x filter: trades, mean, t, mean of each half.
    python search.py -> BT_TMP/wide_stats.npy (set, filter combo, exit, 5)"""
import os, sys, time, numpy as np
from multiprocessing import Pool
import base as B
OUT = os.path.join(B.TMP, "wide_stats.npy")
def one(i):
    a, b, u, k, w = B.SETS[i]; r = B.rows(B.SEL0, B.SEL1); sg = B.signals(a, b, u, k, w, r); M = np.load(OUT, mmap_mode="r+")
    if len(sg) < 60: M[i] = 0; return i, len(sg)
    x = B.outcomes(sg, w, B.stops(sg, w)).astype(np.float64); F = B.filters(sg, a, b, w); C = np.stack([F[p] & F[q] for p, q in B.COMBO]).astype(np.float64); n = C.sum(1)[:, None]; s, s2 = C @ x, C @ (x * x)
    h = sg[:, 0] <= np.median(r); C1, C2 = C * h, C * ~h; n1, n2 = C1.sum(1)[:, None], C2.sum(1)[:, None]
    with np.errstate(all="ignore"): m = s / n; sd = np.sqrt(np.maximum(s2 / n - m * m, 1e-9)); M[i] = np.nan_to_num(np.stack([np.broadcast_to(n, m.shape), m, m / sd * np.sqrt(n), (C1 @ x) / n1, (C2 @ x) / n2], -1)).astype(np.float32)
    M.flush(); return i, len(sg)
if __name__ == "__main__":
    t = time.time(); np.lib.format.open_memmap(OUT, "w+", np.float32, (len(B.SETS), len(B.COMBO), len(B.EX), 5)).flush(); L = {}
    with Pool(6) as p:
        for i, n in p.imap_unordered(one, range(len(B.SETS)), 4): L[i] = n
    M = np.load(OUT, mmap_mode="r"); print(f"{time.time()-t:.0f}s | signals per set {min(L.values())}-{max(L.values())}")
    for w in ("follow", "fade"):
        q = [i for i, s in enumerate(B.SETS) if s[4] == w]; m = M[q][:, 0, :, 1]; tt = M[q][:, 0, :, 2]; print(w, "no filter: median mean", round(float(np.median(m)), 2), "share positive", round(float((m > 0).mean()), 3), "best t", round(float(tt.max()), 2))
