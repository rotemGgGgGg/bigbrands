"""Risk profile of the survivor (frozen rule: 09:45, today vs 09:00 open disagrees with yesterday's RTH candle ->
go with today, exit 15:45). Nothing is chosen here - it only measures.
  1. avg win / avg loss / payoff ratio / expectancy (bp and NQ points), worst day, longest losing streak, max drawdown
     (1 contract: NQ $20/pt, MNQ $2/pt).
  2. How far price goes AGAINST the trade before 15:45 (MAE) and in favour (MFE): median / 75% / 90%.
  3. What a fixed stop does (25 ... 150 bp): win%, payoff, expectancy in bp and in R (R = the stop).

    python creative\\d_risk.py
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "dfr"))
import crazy_lab as L

STOPS = (None, 25, 50, 75, 100, 150)


def trades(D):
    ys, ts = L._ys(D), L._ts(D, 945, "0900"); E = L.EOD
    rows = []
    for i in np.flatnonzero((ts != 0) & (ys != 0) & (ts != ys)):
        d, e, px = ts[i], D.c[i, 944], D.px[i]
        lo, hi = D.l[i, 945:E + 1], D.h[i, 945:E + 1]
        adv = ((e - lo) if d > 0 else (hi - e)) / px * 1e4                 # running adverse excursion per minute (bp)
        fav = ((hi - e) if d > 0 else (e - lo)) / px * 1e4
        fin = d * (D.c[i, E] - e) / px * 1e4
        rows.append(dict(day=D.d[i], yr=D.yr[i], px=px, cost=D.costb[i], fin=fin, mae=float(adv.max()), mfe=float(fav.max()),
                         first_hit={X: (int(np.argmax(adv >= X)) if (adv >= X).any() else None) for X in STOPS if X}))
    return rows


def stats(v, px):
    v = np.asarray(v); w, l = v[v > 0], v[v <= 0]
    eq = np.cumsum(v * px / 1e4); dd = float((np.maximum.accumulate(eq) - eq).max())
    s = 0; mx = 0
    for x in v:
        s = s + 1 if x <= 0 else 0; mx = max(mx, s)
    return dict(n=len(v), win=100 * len(w) / len(v), aw=w.mean(), al=-l.mean(), pay=w.mean() / -l.mean() if len(l) and l.mean() < 0 else np.nan,
                exp=v.mean(), t=v.mean() / v.std(ddof=1) * np.sqrt(len(v)), worst=v.min(), streak=mx, dd_pts=dd,
                pts=float((v * px / 1e4).mean()))


if __name__ == "__main__":
    import dfr_zones as DZ, tb_pda as TB
    S = DZ.load(); TB.prep(S); D = L.Data(S); R = [r for r in trades(D) if r["yr"] >= 2012]
    px = np.array([r["px"] for r in R]); cost = np.array([r["cost"] for r in R])
    print(f"NQ 2012-2026: {len(R)} trades ({len(R) / 15:.0f}/yr), 1 pt cost. 1 bp ~ {np.median(px) / 1e4:.1f} pt at the median price.\n")
    mae = np.array([r["mae"] for r in R]); mfe = np.array([r["mfe"] for r in R])
    print("How far price goes before 15:45 (bp):      median    75%     90%")
    print(f"   against the trade (MAE)                 {np.median(mae):7.1f} {np.percentile(mae, 75):7.1f} {np.percentile(mae, 90):7.1f}")
    print(f"   in favour (MFE)                         {np.median(mfe):7.1f} {np.percentile(mfe, 75):7.1f} {np.percentile(mfe, 90):7.1f}\n")
    print(" stop    |    n   win%   avg win   avg loss   payoff  | expect bp   pts/trade   in R   |  t    | worst  | lose streak | max DD pts ($ NQ / MNQ)")
    for X in STOPS:
        v = []
        for r in R:
            hit = r["first_hit"].get(X) if X else None
            v.append((-X if hit is not None else r["fin"]) - r["cost"])
        s = stats(v, px); er = f"{s['exp'] / X:+.3f}R" if X else "   -   "
        print(f" {('none' if X is None else f'{X} bp'):7} | {s['n']:5d} {s['win']:5.1f}   {s['aw']:+7.1f}   {-s['al']:+8.1f}   {s['pay']:5.2f}  |"
              f"  {s['exp']:+6.2f}     {s['pts']:+7.2f}   {er} | {s['t']:5.2f} | {s['worst']:+6.0f} | {s['streak']:6d}      | {s['dd_pts']:7.0f} (${20 * s['dd_pts']:,.0f} / ${2 * s['dd_pts']:,.0f})")
    print("\nPer year (no stop): " + "  ".join(f"{y}:{np.mean([r['fin'] - r['cost'] for r in R if r['yr'] == y]):+.1f}" for y in sorted({r['yr'] for r in R})))
