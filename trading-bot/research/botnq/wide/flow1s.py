"""One-second bars of the tick year with the bid / ask side of every trade: open, high, low, last, bought, sold, trades, volume in trades of 10+ lots.
    python flow1s.py -> BT_TMP/wide_1s.npy (day x second from 18:00 x 8), wide_1s_days.json"""
import os, glob, json, gc, numpy as np, pandas as pd
T = os.environ["BT_TMP"]; days = [d for d in json.load(open(os.path.join(T, "pay_ticks.json")))["days"]]; SEC = 22 * 3600; vol = {}; A = np.lib.format.open_memmap(os.path.join(T, "wide_1s.npy"), "w+", np.float32, (len(days), SEC, 8)); src = {}
for fi, fn in enumerate(sorted(glob.glob(os.path.join(os.path.expanduser("~/edge-data"), "ticks", "MNQ *.Last.npz")))):
    z = np.load(fn); t = z["t"]; p = z["p"].astype(np.float32); v = z["v"].astype(np.float32); buy = z["p"] >= z["a"]; gc.collect()
    for i, d in enumerate(days):
        a = (pd.Timestamp(d) - pd.Timedelta("6h")).tz_localize("America/New_York").value; x, y = np.searchsorted(t, [a, a + SEC * 10**9]); mid = np.searchsorted(t, pd.Timestamp(d).tz_localize("America/New_York").value)
        if y - mid < 20000 or v[x:y].sum() <= vol.get(i, 0): continue
        vol[i] = float(v[x:y].sum()); src[d] = fi; s = ((t[x:y] - a) // 10**9).astype(np.int64); q, w, b = p[x:y], v[x:y], buy[x:y]; f = np.flatnonzero(np.r_[True, s[1:] != s[:-1]]); k = s[f]; R = np.full((SEC, 8), np.nan, np.float32); R[:, 4:] = 0
        R[k, 0] = q[f]; R[k, 1] = np.maximum.reduceat(q, f); R[k, 2] = np.minimum.reduceat(q, f); R[k, 3] = q[np.r_[f[1:], len(q)] - 1]; R[k, 4] = np.add.reduceat(w * b, f); R[k, 5] = np.add.reduceat(w * ~b, f); R[k, 6] = np.diff(np.r_[f, len(q)]); R[k, 7] = np.add.reduceat(np.where(w >= 10, w * np.where(b, 1, -1), 0), f); A[i] = R
    print(os.path.basename(fn), len(vol), flush=True); del t, p, v, buy; gc.collect()
A.flush(); json.dump(dict(days=days, src=src), open(os.path.join(T, "wide_1s_days.json"), "w"))
