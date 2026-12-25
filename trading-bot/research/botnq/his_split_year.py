"""The scale-out lead over the whole tick year (Dec 2025 - Dec 2026): both entries, one position at a time, fees $1.90 a micro. Points per contract, losers, 30 MNQ on MFFU Rapid 150K.   python his_split_year.py"""
import os, glob, sys, numpy as np, pandas as pd; from multiprocessing import Pool
RULE = {"all at +3": (3, 1., None, -60), "all at +4": (4, 1., None, -60), "75% +3, rest trail 12, stop entry": (3, .75, 12, 0), "67% +4, rest +10, stop entry+1": (4, .67, -10, 1), "50% +3, rest trail 12, stop entry": (3, .5, 12, 0), "75% +3, rest trail 30, stop entry": (3, .75, 30, 0)}; DL = (0, .05, .25)
def ns(d, m): return (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").value
def trade(t, p, n, s, lv, end, dl, rule):
    a, f, z, b = rule; k0 = int(np.searchsorted(t, t[n] + int(dl * 1e9), "right")) - 1; k0 = max(k0, n); en = p[k0]; e = min(int(np.searchsorted(t, end)), k0 + 6_000_000); mk = lambda k: (p[max(int(np.searchsorted(t, t[k] + 50_000_000, "right")) - 1, k)] - en) * s; T = en + s * (a + .25); S = en - s * 60; i = k0; k = None
    while i < e:                                                                          # in pieces, most trades end quickly
        g = p[i:min(i + 50000, e)]; u = (g - T) * s >= 0; d = (g - S) * s <= 0; x = int(u.argmax()) if u.any() else 10**9; y = int(d.argmax()) if d.any() else 10**9
        if min(x, y) < 10**9: k = i + min(x, y); break
        i += 50000
    if k is None: v = (p[e - 1] - en) * s; return v, v, t[e - 1]
    if y < x: v = mk(k); return v, v, t[k]
    if f == 1: return a, a, t[k]
    pk = -1e9; i = k
    while i < e:
        h = (p[i:min(i + 50000, e)] - en) * s; U = np.maximum(np.maximum.accumulate(h), pk); q = h <= (np.maximum(U - z, b) if z > 0 else b); r = h >= -z + .25 if z < 0 else np.zeros(len(h), bool); x = int(q.argmax()) if q.any() else 10**9; y = int(r.argmax()) if r.any() else 10**9
        if min(x, y) < 10**9: j = i + min(x, y); return a, (-z if y < x else mk(j)), t[j]
        pk = U[-1]; i += 50000
    return a, (p[e - 1] - en) * s, t[e - 1]
def one(fn):
    F = np.load(fn); t = F["t"]; p = F["p"].astype(np.float32); D = pd.date_range(pd.to_datetime(t[0]).normalize(), pd.to_datetime(t[-1]).normalize(), freq="B"); out = []
    for d in D:
        lo_, hi_ = np.searchsorted(t, [ns(d, 0), ns(d, 960)])
        if hi_ - lo_ < 50000: continue
        G = []
        for x, y, u in ((0, 360, 600), (540, 605, 780)):
            i, j, k = (int(np.searchsorted(t, ns(d, q))) for q in (x, y, u))
            if j - i < 1000: continue
            H, L = p[i:j].max(), p[i:j].min()
            for s, lv in ((1, H), (-1, L)):
                w = (p[j:k] - lv) * s >= 0
                if w.any(): G.append((j + int(w.argmax()), s, lv))
        for nm, r in RULE.items():
            for dl in DL:
                busy = 0
                for n, s, lv in sorted(G):
                    if t[n] <= busy: continue
                    A, B, busy = trade(t, p, n, s, lv, ns(d, 960), dl, r); out.append((d, hi_ - lo_, nm, dl, r[1] * A + (1 - r[1]) * B - .95, A))
    return out
if __name__ == "__main__":
    with Pool(2) as q: O = pd.DataFrame([x for r in q.imap_unordered(one, sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ *.Last.npz"))), 1) for x in r], columns="day ticks rule delay pts first".split())
    O = O[O.ticks == O.groupby("day").ticks.transform("max")]; O.to_csv(os.path.join(os.environ["BT_TMP"], "split_year.csv"), index=False); sys.path.insert(0, "streak"); import factory as FA; R = FA.FIRM["MFFU Rapid 150K"]
    print("days", O.day.nunique(), O.day.min().date(), O.day.max().date())
    for (nm, dl), g in O.groupby(["rule", "delay"], sort=False):
        w = g.pts > 0; big = (g.pts < -20).sum(); D = [(d.toordinal(), [(a, max(-a, 5.), max(a, 3.)) for a in z.pts]) for d, z in g.groupby("day")]; E, L = FA.evals(R, D, 30), FA.funds(R, D, 30, 0); c = FA.path(R, D, E, L, 0)[0]; mo = np.mean([FA.path(R, D, E, L, i)[0]["permonth"] for i in range(0, len(D) // 3, 4)])
        print(f"{nm:34s} delay {dl:4.2f} | {len(g)} trades, positive {w.mean():.1%}, big losers {big}, points a contract {g.pts.mean():+.2f} (t {g.pts.mean()/g.pts.std()*len(g)**.5:+.1f}) | 30 MNQ: ${g.pts.sum()*60/12:,.0f}/mo, accounts bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} net {c['net']:,.0f} avg {mo:,.0f}/mo | 23 Nov {[round(v,1) for v in g[g.day=='2026-11-23'].pts]}")
