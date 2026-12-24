"""If the market goes back to 2018 - Oct 2023: what do the best version and 150K accounts do, at today's level and fee? And a kill switch: when would a drop from the peak have told us to stop?   python regime_risk.py"""
import numpy as np, pandas as pd, new_bar as N, his_profile as H, ideas as I, factory as FA
Z, f, g, bot, m = H.base("price"); d = Z["days"][g[:, 0].astype(int)]; X = N.feats(Z, g); X["long"] = g[:, 1]; X["bot"] = bot; X["dow"] = d.weekday.values; N.S["price"] = Z, f, g, d, X; R = FA.FIRM["MFFU Rapid 150K"]
def trades(how): v, ok, a, b = I.sim(how, I.BASE); D = I.data(how); k = ok & (D[13].from_open.values > 0); F = D[4][k] if how == "price" else 1.; v = v[k] + .95 / F - .95; return pd.DataFrame(dict(day=pd.DatetimeIndex(D[12])[k], v=v, a=np.clip(a[k], 0, None), b=np.clip(b[k], 0, None)))
O, W = trades("price"), trades("raw"); E = {"2011-17": O[O.day < "2018"], "2018-Oct 23": O[O.day >= "2018"], "Oct 23-Nov 26": W}
for n, z in E.items():
    D = [(q.toordinal(), [(x, max(y, -x), max(x, w)) for x, y, w in zip(r.v, r.a, r.b)]) for q, r in z.groupby("day")]; mo = (z.day.max() - z.day.min()).days / 30.4
    for k in (2, 3): e, l = FA.evals(R, D, k), FA.funds(R, D, k, 0); c = FA.path(R, D, e, l, 0)[0]; pm = [FA.path(R, D, e, l, s)[0]["permonth"] for s in range(0, len(D) // 3, 10)]; print(f"{n:14s} {k} MNQ, {mo:.0f} months: bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} net {c['net']:,.0f} | start days avg {np.mean(pm):,.0f}/mo, positive {np.mean(np.array(pm)>0):.0%}")
print("\nkill switch: stop for good after a drop of Y points from the peak; start on every 20th trade")
for Y in (500, 700, 900, 1200):
    for n, z in E.items():
        v = z.v.values; r = []
        for s in range(0, len(v) - 400, 20): c = v[s:].cumsum(); dd = np.maximum.accumulate(np.maximum(c, 0)) - c; h = dd >= Y; i = int(h.argmax()) if h.any() else None; r.append((i, c[i] if i is not None else c[-1]))
        hit = [i for i, _ in r if i is not None]; print(f"  Y {Y:4d} {n:14s} stopped {len(hit)/len(r):.0%} of starts, median after {np.median(hit)/33 if hit else float('nan'):.0f} months; points at the end, median {np.median([p for _, p in r]):+.0f}, worst {min(p for _, p in r):+.0f}")
