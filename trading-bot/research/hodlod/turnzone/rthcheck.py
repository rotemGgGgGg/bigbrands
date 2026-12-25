"""Checks: is the machine better than the map's odds alone, are its best zones better than random prices with the same score, and what the consistent levels pay.   python rthcheck.py -> rthcheck.txt"""
from zones import *; from sklearn.metrics import roc_auc_score as auc
E = pd.read_pickle(f"{TMP}/rthmix.pkl"); ms = ("NQ", "ES", "GOLD"); P3 = (("2017-19", "2017", "2020-01-01"),) + PER[1:]; c = "all0.2"; ft = lambda q, th: q[q[c] >= th].sort_values("min").groupby(["d", "side"]).head(1)
for i, m in enumerate(ms):
    for n, a, b in P3:
        q = E[(E.mk == i) & (E.day >= a) & (E.day < b)]; A, B = q[q.plc == 0], q[q.plc == 1]; ra, rb = ft(A, .5), ft(B, .5); nd = A.d.nunique() * 2
        print(f"{m:4} {n}: AUC map formula {auc(A['y0.2'], A['p0.2']):.3f}, machine {auc(A['y0.2'], A[c]):.3f} | 50%+: real levels {len(ra)} ({len(ra) / nd:.0%} of day-sides), median {int(ra['min'].median() // 60 + 18) % 24}:{int(ra['min'].median() % 60):02d}, held {ra['y0.2'].mean():.0%} | random prices {len(rb)}, held {rb['y0.2'].mean():.0%}")
F = pd.concat([pd.read_pickle(f"{TMP}/rth_{m}.pkl").assign(mk=i, co=lambda q, m=m: CO[m] / q.u) for i, m in enumerate(ms)]); F = F[F.plc == 0]
print("\nbuying the touch of the consistent levels, stop .2 sigma, 2R / to 16:00, % of sigma after costs (t), NQ and ES")
for nm in ("yesterday NY middle", "VWAP band 2", "VWAP band 2.5", "first 15 min + half", "first 30 min + full", "yesterday NY far end"):
    for i in (0, 1): print(f"  {nm:24} {ms[i]}: " + " | ".join(f"{n} n {len(r)} " + " / ".join(f"{(r[k] - r.co).mean() * 100:+.1f} (t {(r[k] - r.co).mean() / (r[k] - r.co).std() * len(r) ** .5:+.1f})" for k in ("g0.2_2", "g0.2_9")) for n, a, b in PER for r in [F[(F["name"] == nm) & (F.mk == i) & (F.day >= a) & (F.day < b)]]))
