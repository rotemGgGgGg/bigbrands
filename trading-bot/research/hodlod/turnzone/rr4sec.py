"""rr4check.py's trades on 1-second bars against 1-minute bars, both out at 16:00, last year only; and what an exit at 16:00 / 15:30 does in all years.   python rr4sec.py"""
import rr4check as K; from rr4check import *
q = signals("NQ")[pr]; F = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz"), allow_pickle=True); fd = pd.to_datetime(F["day"].astype(np.int64), unit="D"); fo, fh, fl = (F[k] for k in "ohl")
def bars(day, g): i = fd.get_indexer([day])[0]; return None if i < 0 else tuple(np.asarray(a[i], float) * g for a in ((fh, fl, fo) if g == 1 else (fl, fh, fo)))
for e in (1365, 1320, 1290): K.END = e; print(f"out {(e // 60 + 18) % 24}:{e % 60:02d}: " + l3(one(q)))
K.END = 1320
for lag in (0, 1):
    b = one(q, bars=bars, delay=lag); a = one(q, delay=lag); a = a[a.d.isin(b.d)]; x = a.groupby("d").v.sum(); y = b.groupby("d").v.sum(); df = y - x; print(f"entry {lag} min late, {len(x)} days, out 16:00: minutes {a.v.mean():+.1f} a trade total {x.sum():+.0f} | seconds {b.v.mean():+.1f} total {y.sum():+.0f} | days that differ by 5+ pts: {(df.abs() > 5).sum()}, sum {df[df.abs() > 5].sum():+.0f}")
m = a.merge(b, on=["d", "k"], suffixes=("", "_s")); 
b = one(q, bars=bars); a = one(q); a = a[a.d.isin(b.d)]; m = a.merge(b, on=["d", "k"], suffixes=("", "_s")); w = m[(m.v - m.v_s).abs() > 5]; print("different trades:"); print(w[["day", "e", "e_s", "sn", "k", "v", "v_s", "how", "how_s"]].round(1).to_string(index=False))
