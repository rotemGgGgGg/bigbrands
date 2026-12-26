"""Trade by trade: the old rule, the every-year choice of manage.py (stop 35, +1R locked after 3R, out 16:45), its 2020-23 pick, and each with the filter of skipdays.py (other end's odds in the lower two thirds, cut learned to Jun 2023).   python final40.py -> final40.txt"""
from manage import *; from rr4 import fall
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
W = world("NQ"); PP = (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("JUDGE", "2023-07-01", "2027-01-01"), ("last 12 months", "2025-12-15", "2027-01-01"))
def trades(sg, s, mg, t, filt=False, delay=0, extra=0.):
    q = signals("NQ")[SG.index(sg)].reset_index(drop=True)
    if filt: q = q[q.o < np.nanquantile(q.o[q.day < C1], 2 / 3)].reset_index(drop=True)
    _, log = runs(frame(q, W), q.e.values + delay, s, mg, keep=True); o = [pd.DataFrame(dict(day=q.day, sn=q.sn, k=k + 1, u=q.u, v=x - extra, how=h))[lv] for tg, k, lv, x, h in log if tg == t]; return pd.concat(o).sort_values(["day", "k"]).reset_index(drop=True)
A, B_ = (.9, .25, (930, 990)), (.9, .4, (930, 1080)); RULES = (("old: stop 40, 1:4", A, 40, ("fixed",), 4), ("stop 35, lock +1R after 3R, 16:45", A, 35, ("lock", 3, 1), 99), ("same, target 1:8", A, 35, ("lock", 3, 1), 8), ("grid pick: until 12:00, stop 40, lock +1R after 2R, 1:8", B_, 40, ("lock", 2, 1), 8))
def show(t):
    for n, a, b in PP:
        z = t[(t.day >= a) & (t.day < b)]; v = z.v.values; w = v > 0; dd = z.groupby("day").v.sum(); W_, L_ = v[w].mean(), -v[~w].mean(); be = L_ / (W_ + L_); yrs = max((z.day.max() - z.day.min()).days / 365, .1); print(f"    {n:15} trades {len(v):4d} ({len(v) / yrs / 12:.0f} a month) win {w.mean():.0%} (zero at {be:.0%}) avg win {W_:.0f} loss {L_:.0f} = 1:{W_ / L_:.1f} | {v.mean():+.1f} pts a trade (t {tt((z.v / z.u).groupby(z.day).sum()):+.1f}) | {v.sum() / yrs:+.0f} pts a year | fall {fall(dd.values):.0f} | losing run {max(np.diff(np.flatnonzero(np.r_[True, w, True]))) - 1}")
for n, sg, s, mg, t in RULES:
    for f in (False, True): print(f"\n{n}{' + FILTER' if f else ''}"); show(trades(sg, s, mg, t, f))
print("\nstop 35, lock, 16:45: points a trade 2016-19 | 2020-23 | judge | last 12 months"); L4 = lambda t: " | ".join(f"{t.v[(t.day >= a) & (t.day < b)].mean():+.1f}" for _, a, b in PP)
for f in (False, True):
    for d in (0, 1, 2, 3, 5, 10): print(f"  {'filter' if f else 'all   '} {d:2} min late " + L4(trades(A, 35, ("lock", 3, 1), 99, f, d)) + ("" if f else "      old rule " + L4(trades(A, 40, ("fixed",), 4, f, d))))
    print("  +1 pt cost    " + L4(trades(A, 35, ("lock", 3, 1), 99, f, 0, 1.))); t = trades(A, 35, ("lock", 3, 1), 99, f); print("  by year " + ", ".join(f"{y} {z.v.sum():+.0f}" for y, z in t.groupby(t.day.dt.year)) + "\n  buy " + L4(t[t.sn == -1]) + "   sell " + L4(t[t.sn == 1]) + f"\n  share of trades reaching 4R or more in the judge {np.mean(t.v[t.day >= C1] >= 4 * 30):.0%}; without the best 10 trades of the judge {np.sort(t.v[t.day >= C1])[:-10].mean():+.1f}")
