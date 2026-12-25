"""Version B, stop 200, on MFFU Rapid 150K: the old $1.34 a micro against MFFU's published $1.90 (+0.28 points a contract).   python fee_check.py"""
import numpy as np, target_search as T; F, R = T.F, T.R; C = (10, 200, 2, 20); X = T.get(C, "raw")
print("trades", len(X), X.day.min().date(), X.day.max().date(), "losers", int((X.pts < 0).sum()))
for cost in (0., .28):
    D = T.days(X, C, "raw", cost); print(f"fee ${1.34+2*cost:.2f}: points {sum(q[0] for d in D for q in d[1]):,.0f}")
    for n in (2, 3, 4, 5):
        E, L = F.evals(R, D, n), F.funds(R, D, n, 0); c = F.path(R, D, E, L, 0)[0]; z = [F.path(R, D, E, L, s)[0] for s in range(0, len(D) // 3, 4)]
        print(f"  {n} MNQ: bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} paid {c['paid']:,.0f} net {c['net']:,.0f} | start days: avg {np.mean([q['permonth'] for q in z]):,.0f}/mo, worst {min(q['permonth'] for q in z):,.0f}")
