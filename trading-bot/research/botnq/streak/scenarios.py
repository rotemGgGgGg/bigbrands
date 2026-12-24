"""One year with the best version on MFFU Rapid 150K: every start (each 8th trading day), 12 months, by size and by market.   python scenarios.py [account price, default 463]"""
import sys, json, numpy as np, pandas as pd, new_bar as N, his_profile as H, ideas as I, factory as FA; from multiprocessing import Pool; R = dict(FA.FIRM["MFFU Rapid 150K"], price=float(sys.argv[1]) if len(sys.argv) > 1 else 463)
def load():
    Z, f, g, bot, m = H.base("price"); d = Z["days"][g[:, 0].astype(int)]; X = N.feats(Z, g); X["long"] = g[:, 1]; X["bot"] = bot; X["dow"] = d.weekday.values; N.S["price"] = Z, f, g, d, X; o = {}
    for how in ("raw", "price"): v, ok, a, b = I.sim(how, I.BASE); D = I.data(how); k = ok & (D[13].from_open.values > 0); F = D[4][k] if how == "price" else 1.; o[how] = pd.DataFrame(dict(day=pd.DatetimeIndex(D[12])[k], v=v[k] + .95 / F - .95, a=np.clip(a[k], 0, None), b=np.clip(b[k], 0, None)))
    W = o["raw"]; h = W.copy(); h["v"] -= W.v.mean() / 2; return {"like the last 3 years": W, "half the edge": h, "old market 2018 - Oct 23": o["price"][o["price"].day >= "2018"]}
def job(a):
    nm, z, n = a; D = [(q.toordinal(), [(x, max(y, -x), max(x, w)) for x, y, w in zip(r.v, r.a, r.b)]) for q, r in z.groupby("day")]; o = []
    for s in range(0, len(D), 8):
        if D[s][0] + 365 > D[-1][0]: break
        w = [x for x in D[s:] if x[0] < D[s][0] + 365]; c = FA.path(R, w, FA.evals(R, w, n), FA.funds(R, w, n, 0), 0)[0]; o.append((c["net"], c["bought"], c["failed"] + c["funded_lost"], c["payouts"], c["paid"], c["first"] if c["first"] is not None else np.nan))
    q = np.array(o, float); return nm, n, len(q), q
if __name__ == "__main__":
    S = load(); print({k: (len(v), round(v.v.mean(), 2)) for k, v in S.items()})
    with Pool(6) as p: Q = p.map(job, [(k, v, n) for k, v in S.items() for n in (2, 3, 4, 5, 6, 8, 10)], 1)
    for nm, n, c, q in Q: l, m, h = np.percentile(q[:, 0], [10, 50, 90]); print(f"{nm:25s} {n:2d} MNQ ({c} starts) | net year: bad {l:,.0f} median {m:,.0f} good {h:,.0f} mean {q[:,0].mean():,.0f} worst {q[:,0].min():,.0f} | losing years {np.mean(q[:,0]<0):.0%} | bought median {np.median(q[:,1]):.0f} mean {q[:,1].mean():.1f} max {q[:,1].max():.0f} burned {q[:,2].mean():.1f} | payouts median {np.median(q[:,3]):.0f}, none {np.mean(q[:,3]==0):.0%} | first payout days median {np.nanmedian(q[:,5]) if np.isfinite(q[:,5]).any() else float('nan'):.0f}")
    W = S["like the last 3 years"]; D = [(q.toordinal(), [(x, max(y, -x), max(x, w)) for x, y, w in zip(r.v, r.a, r.b)]) for q, r in W.groupby("day")]
    for n in (2, 3, 4, 5, 6, 10): c = FA.path(R, D, FA.evals(R, D, n), FA.funds(R, D, n, 0), 0)[0]; print(f"37 months {n} MNQ: bought {c['bought']} payouts {c['payouts']} net {c['net']:,.0f}")
    print("one full stop $", {n: round(200.95 * 2 * n + 1.5 * n) for n in (2, 3, 4, 5, 6)}, "| largest drop $", {n: round(694 * 2 * n) for n in (2, 3, 4, 5, 6)})
