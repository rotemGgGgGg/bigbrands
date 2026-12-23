"""Compact ticks 00:00-16:01 NY of the tick year: only rows where price, bid or ask changed.
    python tickcache.py -> BT_TMP/wide_t.npy, wide_q.npy (price, bid, ask), wide_tick_index.json (day -> first,last row)"""
import os, glob, json, gc, numpy as np, pandas as pd
T = os.environ["BT_TMP"]; J = json.load(open(os.path.join(T, "wide_1s_days.json"))); ft, fq = open(os.path.join(T, "wide_t.bin"), "wb"), open(os.path.join(T, "wide_q.bin"), "wb"); ix = {}; n = 0
for fi, fn in enumerate(sorted(glob.glob(os.path.join(os.path.expanduser("~/edge-data"), "ticks", "MNQ *.Last.npz")))):
    z = np.load(fn); t = z["t"]; p = z["p"].astype(np.float32); b = z["b"].astype(np.float32); a = z["a"].astype(np.float32); gc.collect()
    for d in J["days"]:
        if J["src"].get(d) != fi: continue
        o = pd.Timestamp(d).tz_localize("America/New_York").value; x, y = np.searchsorted(t, [o, o + 57660 * 10**9]); q = np.stack([p[x:y], b[x:y], a[x:y]], 1)
        k = np.r_[True, (q[1:] != q[:-1]).any(1)]; k[-1] = True; ft.write(t[x:y][k].tobytes()); fq.write(q[k].tobytes()); ix[d] = (n, n + int(k.sum())); n += int(k.sum())
    print(os.path.basename(fn), len(ix), f"{n:,}", flush=True); del t, p, a, b; gc.collect()
json.dump(ix, open(os.path.join(T, "wide_tick_index.json"), "w"))
