"""What the picks of spikebag.py look like (stop 40, 1:10, top 5 %), late entry, best trades out, by year, other exits, overlap with section 15's direction."""
from spikeseq import *
Q = np.load(f"{TMP}/spikeml.npz"); E = pd.read_pickle(f"{TMP}/spikeml.pkl"); W = world("NQ"); yr = E.day.dt.year.values; P = np.load(f"{TMP}/spikeB_3_2_real.npy"); ex = exits(E, W, 3, 2); V, Y = Q["V"], Q["Y"]; per = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); thr = np.full(len(E), np.inf)
for Y0 in range(2019, 2027): pv = P[(yr < Y0) & (yr >= Y0 - 2) & np.isfinite(P)]; thr[yr == Y0] = np.quantile(pv, .95)
T = seq(E, P >= thr, ex); t = E.iloc[T].copy(); t["v"] = V[T, 3, 2]; t["per"] = per[T]; t["yr"] = yr[T]; t["fam"] = [str(fam()[f][:3]) for f in t.f]; t["hr"] = ((t.m // 60) + 18) % 24
for nm, c in (("year", "yr"), ("hour", "hr"), ("side", "g"), ("family", "fam"), ("weekday", t.day.dt.weekday)): print(nm, t.groupby(c).v.agg(["size", "mean"]).round(1).T.to_string())
for c in ("k", "yd", "d5", "this", "oth", "wild", "lag", "h4", "u"): print(f"{c}: picked median {t[c].median():.2f} [{t[c].quantile(.2):.2f}..{t[c].quantile(.8):.2f}], all {E[c][yr >= 2019].median():.2f}")
o = np.sort(t.v[t.per == 2])[::-1]; print("judge mean", o.mean(), "without best 5/10/20", o[5:].mean(), o[10:].mean(), o[20:].mean(), "n", len(o)); L = t.v[t.per >= 0].values; run = b = 0
for x in L: run = run + 1 if x < 0 else 0; b = max(b, run)
print("losing run", b, "fall", (np.maximum.accumulate(np.cumsum(L)) - np.cumsum(L)).max())
for a in range(4):
    for q in range(5): print(f"stop {STP[a]} 1:{TGT[q]}: " + " | ".join(f"{Y[T, a, q][per[T] == b].mean():.0%} {V[T, a, q][per[T] == b].mean():+.1f}" for b in range(3)))
for dl in (1, 3, 5, 10):
    v = np.zeros(len(T))
    for s in (1, -1): j = np.flatnonzero(t.g.values == s); H, L_, C, O = fr2(W["X"], s); d, m = t.d.values[j], np.minimum(t.m.values[j] + dl, END - 2); v[j] = outcomes(H, L_, C, O, d, m, O[d, m], W["u"][d], False, "NQ")[0][:, 3, 2]
    print(f"{dl} min late, at market: " + " | ".join(f"{v[per[T] == b].mean():+.1f}" for b in range(3)))
