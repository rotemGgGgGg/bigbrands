"""Second, separate code for 'stop 35, +1R locked after 3R, out 16:45', bar by bar; then the last year on 1-second bars; then its gain over the old rule day by day.   python lockcheck.py -> lockcheck.txt"""
from final40 import *
import contextlib, io
q = signals("NQ")[SG.index(A)].reset_index(drop=True); X = W["X"]; tt = lambda x: x.mean() / x.std() * len(x) ** .5
F_ = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz"), allow_pickle=True); fd = pd.to_datetime(F_["day"].astype(np.int64), unit="D"); fo, fh, fl = (F_[k] for k in "ohl")
def walk(sec, end, stop=35., delay=0, lock=True, tgt=None):
    T = []
    for d, e, sn, day in zip(q.d, q.e, q.sn, q.day):
        g = -sn; s = min(stop, .2 * W["u"][d]); o, h, l, c = (X[k][d].astype(float) for k in "ohlc"); (h, l) = (h, l) if g == 1 else (-l, -h); o, c = o * g, c * g
        if sec:
            i = fd.get_indexer([day])[0]
            if i < 0: continue
            so, sh, sl = (np.asarray(a[i], float) * g for a in ((fo, fh, fl) if g == 1 else (fo, fl, fh)))
        j = e + delay; p0 = o[j]
        for k in range(3):
            if sec: a = (j - 660) * 60; ok = np.flatnonzero(np.isfinite(so[a:(end - 660) * 60])) + a; bo, bh, bl, mn = so[ok], sh[ok], sl[ok], ok // 60 + 660
            else: bo, bh, bl, mn = o[j:end], h[j:end], l[j:end], np.arange(j, end)
            p = bo[0]; st = p - s; res = None
            for n in range(len(bo)):
                if bl[n] <= st: res = (min(st, bo[n]) if n else st) - p; ex = mn[n]; break
                if tgt and bh[n] >= p + tgt * s + .25: res = tgt * s; ex = None; break
                if lock and bh[n] >= p + 3 * s: st = max(st, p + s)
            if res is None: res = (bo[-1] if sec else c[end - 1]) - p; ex = None
            T.append((day, k + 1, res - 1.45, W["u"][d]))
            if ex is None or res >= s - 1e-3: break
            nx = next((b * 5 + 5 for b in range(ex // 5, 240) if b * 5 + 5 > ex + 1 and c[b * 5 + 4] > p0), None)
            if nx is None or nx >= 1200: break
            j = nx
    return pd.DataFrame(T, columns=["day", "k", "v", "u"])
a = walk(False, END); b = trades(A, 35, ("lock", 3, 1), 99); print("separate code: " + L4(a) + f" ({len(a)} trades) | manage.py " + L4(b) + f" ({len(b)} trades)")
for dl in (0, 1, 2, 5):
    s = walk(True, 1320, delay=dl); m = walk(False, 1320, delay=dl); m = m[m.day.isin(s.day)]; os_ = walk(True, 1320, 40., dl, False, 4); print(f"last year, {s.day.nunique()} days, out 16:00, {dl} min late: minutes {m.v.mean():+.1f}, seconds {s.v.mean():+.1f} pts a trade (total {s.v.sum():+.0f}, {len(s)} trades) | old rule on seconds {os_.v.mean():+.1f} (total {os_.v.sum():+.0f})")
o = trades(A, 40, ("fixed",), 4); f = lambda t: (t.v / t.u).groupby(t.day).sum(); D = (f(b) - f(o)) * 100
print("gain over the old rule, % of sigma a day: " + " | ".join(f"{n} {z.mean():+.1f} (t {tt(z):+.1f})" for n, x, y in PP for z in [D[(D.index >= x) & (D.index < y)]]))
print("t of the rule after dropping its best days of the judge: " + ", ".join(f"best {n}: {z.mean() * 100:+.1f}%" for n in (0, 3, 5, 10) for z in [np.sort(f(b)[lambda v: v.index >= C1])[:-n or None]]))
