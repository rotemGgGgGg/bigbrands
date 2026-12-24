"""What changed around October 2023 for the best version (with the day, first 5-minute close in profit, stop 200 at NQ 22,000)?  2011 - Nov 2026, distances scaled by price.
1 costs: the fee is fixed in points while NQ was 2,000-15,000. 2 is there a real change point? 3 which market measure known the day before separates good from bad times, in ALL eras?   python regime.py"""
import numpy as np, pandas as pd, new_bar as N, his_profile as H, ideas as I
Z, f, g, bot, m = H.base("price"); d = Z["days"][g[:, 0].astype(int)]; X = N.feats(Z, g); X["long"] = g[:, 1]; X["bot"] = bot; X["dow"] = d.weekday.values; N.S["price"] = Z, f, g, d, X; T = []
for how in ("price", "raw"):
    v, ok, a, b = I.sim(how, I.BASE); D = I.data(how); k = ok & (D[13].from_open.values > 0); G = D[11][k]; F = D[4][k]; F = np.full(len(G), 1.) if how == "raw" else F; T.append(pd.DataFrame(dict(day=pd.DatetimeIndex(D[12])[k], di=G[:, 0].astype(int), side=G[:, 1], v=v[k], fee=.95 / F, adr=D[10][k])))
T = pd.concat(T).sort_values(["day"]).reset_index(drop=True); lvl = Z["op"][T.di.values]; T["net"] = T.v; T["gross"] = T.v + T.fee; T["fee_now"] = T.gross - .95 * 1.0; T["nadr"] = T.gross / (T.adr) * 100
y = T.groupby(T.day.dt.year); print("points at NQ 22,000. net = with the fee of that time; fee_now = as if NQ had stood at today's level"); print(pd.DataFrame(dict(n=y.size(), NQ=pd.Series(lvl).groupby(T.day.dt.year).mean().round(0), adr=y.adr.mean().round(0), win=y.v.apply(lambda q: (q > 0).mean()).round(2), gross=y.gross.mean().round(2), fee=y.fee.mean().round(2), net=y.net.mean().round(2), fee_now=y.fee_now.mean().round(2), gross_pct_adr=y.nadr.mean().round(2))).to_string())
ERA = [("2011-17", "2011", "2018"), ("2018-Oct 23", "2018", "2023-10-23"), ("Oct 23-Dec 25", "2023-10-23", "2025-12-16"), ("last year", "2025-12-16", "2027")]; em = [((T.day >= a) & (T.day < b)).values for _, a, b in ERA]
for (n, _, _), e in zip(ERA, em): q = T.fee_now[e]; print(f"{n:14s} n {e.sum()} fee_now {q.mean():+.2f} (t {q.mean()/q.std()*len(q)**.5:+.1f}), longs {q[T.side[e]>0].mean():+.2f} shorts {q[T.side[e]<0].mean():+.2f}")
# 2 change point on monthly sums, against shuffled months
r = np.random.default_rng(0); M = T.groupby(T.day.dt.to_period("M")).fee_now.mean(); x = M.values; n = len(x); i = np.arange(12, n - 12)
def cp(x): c = np.cumsum(x - x.mean()); s = np.abs(c[i - 1]) / np.sqrt(i * (n - i) / n) / x.std(); return s.max(), i[s.argmax()]
s, k = cp(x); print(f"\nbest change point {M.index[k]}, before {x[:k].mean():+.2f} after {x[k:].mean():+.2f}; shuffled months give as strong a change {np.mean([cp(r.permutation(x))[0] >= s for _ in range(4000)]):.1%}"); q = pd.Series(x); w = q.rolling(37).mean(); print("rolling 37 months, best windows ending", {str(M.index[j]): round(w[j], 2) for j in w.nlargest(3).index}, "| best before Oct 2023:", {str(M.index[j]): round(w[j], 2) for j in w[M.index < pd.Period("2023-10")].nlargest(1).index})
# 3 measures known before the day (all shifted one day)
C = pd.DataFrame(Z["M"]["c"]).ffill(axis=1).values[:, -1]; hi, lo = np.nanmax(Z["M"]["h"], 1), np.nanmin(Z["M"]["l"], 1); op = Z["op"]; c = pd.Series(C); rg = pd.Series((hi - lo) / op); body = pd.Series(np.abs(C - op) / (hi - lo)); dr = pd.Series(np.sign(C - op)); ret = c.pct_change(); O = N.O; on = pd.Series((np.nanmax(Z["M"]["h"][:, :O + 540], 1) - np.nanmin(Z["M"]["l"][:, :O + 540], 1)) / (hi - lo)); mid = pd.DataFrame(Z["M"]["c"]).ffill(axis=1).values; am = pd.Series((mid[:, O + 600] - op) / op); pm = pd.Series((C - mid[:, O + 600]) / op); cont = np.sign(am) * pm / rg
R = pd.DataFrame({"range 20d": rg.rolling(20).mean(), "range 60d": rg.rolling(60).mean(), "range 20 / 100": rg.rolling(20).mean() / rg.rolling(100).mean(), "trend days 20": body.rolling(20).mean(), "trend days 60": body.rolling(60).mean(), "night share 20": on.rolling(20).mean(), "night share 60": on.rolling(60).mean(), "return 20d": c.pct_change(20), "return 60d": c.pct_change(60), "above 200d": c / c.rolling(200).mean() - 1, "drop from high": c / c.rolling(250).max() - 1, "day follows day 60": (dr * dr.shift(1)).rolling(60).mean(), "return autocorr 60": ret.rolling(60).corr(ret.shift(1)), "afternoon goes on 20": cont.rolling(20).mean(), "afternoon goes on 60": cont.rolling(60).mean(), "afternoon goes on 120": cont.rolling(120).mean()})
dd = T.groupby("di").fee_now.sum().reindex(range(len(C))).fillna(0); nn = T.groupby("di").size().reindex(range(len(C))).fillna(0)
for w in (20, 60, 120, 250): R[f"bot's own last {w} days"] = dd.rolling(w).sum()
R = R.shift(1); y_ = T.fee_now.values; di = T.di.values; ok0 = R.notna().all(1).values[di]
def score(S, detail=False):
    o = []
    for nm in S:
        s = S[nm]; hist = {q: s.expanding(250).quantile(q).shift(1) for q in (.33, .5, .67)}                         # the cut is the measure's own past, never the future
        for q in hist:
            for sg in (1, -1): k = ((s - hist[q]) * sg > 0).values[di] & ok0; e = [y_[k & z].mean() if (k & z).sum() > 60 else np.nan for z in em]; o.append((nm, q, sg, *e, k.sum() / ok0.sum()))
    return pd.DataFrame(o, columns=["measure", "cut", "side", *[z[0] for z in ERA], "kept"])
A = score(R); er = [z[0] for z in ERA]; A["worst"] = A[er].min(axis=1); print("\nall trades with measures", [round(float(y_[ok0 & z].mean()), 2) for z in em]); print("best by the WORST era (side 1 = trade when high)"); print(A.sort_values("worst", ascending=False).head(12).round(2).to_string(index=False)); print("versions positive in all four eras:", int((A.worst > 0).sum()), "of", len(A))
P = []
for _ in range(60): k = int(r.integers(300, len(R) - 300)); S = pd.DataFrame(np.roll(R.bfill().values, k, 0), columns=R.columns); B = score(S)[er].min(axis=1); P.append((B.max(), (B > 0).sum()))
P = np.array(P); print(f"measures shifted in time: best worst-era {np.median(P[:,0]):+.2f} (as good as ours {np.mean(P[:,0] >= A.worst.max()):.0%}), positive in all eras {np.median(P[:,1]):.0f} (as many {np.mean(P[:,1] >= (A.worst > 0).sum()):.0%})")
print("\nthe market by era", pd.DataFrame({n: R[R.columns[:16]].iloc[np.unique(di[e])].mean() for (n, _, _), e in zip(ERA, em)}).round(4).to_string(), sep="\n")
