"""The closest version to the new bot found by new_bar_paper.py, one position at a time, realistic fills: by period, on years it never saw, and on 150K accounts.   python new_bar_best.py"""
import numpy as np, new_bar as N, his_profile as H, target_search as T
X = N.prep("raw")[4]; al = np.ones(len(X), bool); C = N.cuts(X, al); C3 = (3, 150, 0, 0)
def near(a, how): return [c for c in C if c[:2] == a]
for A, B in ((("run_60", 1), ("prev_dir", 1)), (("run_60", 1), ("prev_range", -1)), (("run_60", 1), ("beyond", 1))):
    best = min(((abs(int((N.mask(X, a) & N.mask(X, b)).sum()) - {"prev_dir": 698}.get(B[0], 678)), int((N.pts(C3, "raw")[0][N.mask(X, a) & N.mask(X, b)] < 0).sum()), a, b) for a in near(A, 0) for b in near(B, 0)), key=lambda z: z[:2]); a, b = best[2:]; R, O = N.trades(C3, (a, b), "raw"), N.trades(C3, (a, b), "price"); print(f"\n{a[0]} >= {a[2]:.3f}, {b[0]} {'>=' if b[1]>0 else '<='} {b[2]:.3f} | {len(R)} trades, {len(R)/37.2:.0f}/mo, losers {list(R.day[R.pts<0].dt.date.astype(str))}, points {R.pts.sum():.0f}")
    print(f"  2018 - Oct 2023: {len(O)} trades, losers {int((O.pts<0).sum())} (1 in {len(O)/max(1,(O.pts<0).sum()):.0f}), points a trade {O.pts.mean():+.2f}")
    for n in (12, 14): q = H.acct(T.days(R, C3, "raw"), n); print(f"  {n} MNQ, stop ${n*2*152:,}: ${R.pts.sum()*2*n/37.2:,.0f}/mo before splits | accounts bought {q['bought']} burned {q['burned']} payouts {q['payouts']} net {q['net']:,.0f}, avg {q['mo']:,.0f}/mo")
print("\nMNQ needed for his $143,000 at +3 a trade, 762 trades:", round(143000 / 762 / (2 * (3 - .95))), "-> a 150-point stop would then cost $", round(143000 / 762 / (2 * (3 - .95)) * 2 * 151))
