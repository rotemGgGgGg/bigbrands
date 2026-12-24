"""Fairness checks for oldyears.py: every cost scaled with the price (as if 2011 traded with today's cost per size), and the Thanksgiving-type short days.   python fair.py -> fair.json"""
import json, os, numpy as np, pandas as pd, oldyears as Y
out = {}; Z = Y.load("NQ"); E = Y.load("ES"); d = Z["days"]; ref = float(np.nanmean(Z["adr"][d >= Y.CUT])); re = float(np.nanmean(E["adr"][E["days"] >= Y.CUT]))
def add(n, p): out[n] = Y.stat(p); Y.show(n, out[n])
def prop(Z, how, r, comm=.67, **kw):                                                       # commission in scaled points for every year
    X = Y.trades(Z, how, r, comm=0, **kw); X["pts"] -= comm * (X.adds + 1); return X
for how in ("price", "adr"):
    X = prop(Z, how, ref); o = X[X.day < Y.CUT]; add(f"NQ {how} scaled costs, 2011 - Oct 2023", o.pts); add(f"NQ {how} scaled costs, 2018 - Oct 2023", o[o.day >= "2018"].pts); add(f"NQ {how} scaled costs, 2021 - Oct 2023", o[o.day >= "2021"].pts); add(f"NQ {how} scaled costs, since Oct 2023", X[X.day >= Y.CUT].pts); s = Z["short"][o.di]; add(f"NQ {how} old, full days only", o.pts[~s]); add(f"NQ {how} new, full days only", X[(X.day >= Y.CUT) & ~Z["short"][X.di]].pts)
    roll = [Y.stat(X.pts[i:i + 502]) for i in range(0, len(o) - 502, 25)]; b = np.array([(r["win"], r["mean"], r["longest"]) for r in roll]); out[f"best old stretch of 502 {how}"] = b.max(0).tolist(); print("   every run of 502 old trades:", len(b), "runs, best win", f"{b[:,0].max():.2%}", "best mean", round(b[:, 1].max(), 2), "longest streak", b[:, 2].max(), "share with a profit", f"{(b[:,1]>0).mean():.0%}")
X = prop(E, "adr", ref); add("ES adr scaled costs, 2011 - Oct 2023", X[X.day < Y.CUT].pts); add("ES adr scaled costs, since Oct 2023", X[X.day >= Y.CUT].pts)
# ES uses the NQ reference on purpose: the target is the same share of the average day
for n, how in (("price", "price"), ("adr", "adr")):
    X = prop(Z, how, ref)
    for m, q in (("old", X[X.day < Y.CUT]), ("new", X[X.day >= Y.CUT])): w = q.pts > 0; out[f"loss {n} {m}"] = dict(avg_win=float(q.pts[w].mean()), avg_loss=float(q.pts[~w].mean()), breakeven_loss_rate=float(q.pts[w].mean() / (q.pts[w].mean() - q.pts[~w].mean())), loss_rate=float((~w).mean()), full_stops=int((q.pts < -700).sum())); print(n, m, out[f"loss {n} {m}"])
json.dump(out, open("fair.json", "w"), indent=1)
