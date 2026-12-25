"""Real ticks (Dec 2025 - Dec 2026; bars before): the current version at range ends 10:00-10:10, split by the age of the level at the range end.   python oldticks.py -> oldticks.txt"""
import numpy as np, pandas as pd, streak_search as Q, final as F, tick_engine as TT, base as B; from multiprocessing import Pool
def job(b):
    TT.swap(); Q.WN.append((525, b, 720 - b)); X = F.run((10, 250, 1, 20, "not Wednesday", "day direction with"), len(Q.WN) - 1); p = (X.pts - .28 * (X.adds + 1)).values; di = B.DAYS.get_indexer(pd.to_datetime(X.date)); S = slice(525 + B.O, b + B.O); s = (X.side == "long").values
    H, L = np.nan_to_num(np.asarray(B.N["h"])[di][:, S], nan=-1e9), np.nan_to_num(np.asarray(B.N["l"])[di][:, S], nan=1e9); a = b - 526 - np.where(s, H.argmax(1), L.argmin(1)); return b, p, a, (X.src == "ticks").values
def f(p): k = np.flatnonzero(np.r_[True, p <= 0, True]); return f"n {len(p):3d} losers {(p<=0).sum():2d} win {(p>0).mean():.1%} avg {p.mean():+6.2f} longest {(np.diff(k)-1).max():3d} worst {p.min():+.0f}"
if __name__ == "__main__":
    with Pool(6) as P:
        for b, p, a, t in P.imap(job, range(600, 611, 2) if False else (600, 603, 605, 607, 610)): print(f"end {b//60}:{b%60:02d}\n   old 10+  all {f(p[a>=10])} | tick year {f(p[(a>=10)&t])}\n   fresh    all {f(p[a<10])} | tick year {f(p[(a<10)&t])}")
