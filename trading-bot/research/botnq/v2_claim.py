"""NQ SYSTEM v2 claim (story 23 Dec 2026): 1,777 -> 762 trades, 98.76% -> 100% wins, 22 -> 0 losers, ~$146k -> ~$143k.
 A  what the published numbers imply about the size of a loss (arithmetic only)
 B  filter placebo: NO-EDGE trades (random minute, coin side, his windows, small target / far stop) over the last 38 months,
    then the best AND of up to 4 filters (best triple + one more) that keeps 35-50% of them (he kept 43%). How often does it reach 0 losers,
    and what is its loss rate on 2018 -> the start of those 38 months, which the filter never saw?
    python botnq/v2_claim.py 1|2|3|4   (parts of the grid, run side by side, ~30 s)  -> botnq/v2_claim_results_<part>.txt"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr"))
from dfr_zones import load
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)

n1, n2, L1, p1, p2 = 1777, 762, 22, 146000., 143000.
say("## A - implied loss size")
w = p2 / n2; rem = n1 - n2 - L1; loss = (rem * w - (p1 - p2)) / L1
say(f"v2 average win ${w:.0f}; removed: {rem} winners + {L1} losers, together worth only ${p1-p2:,.0f}")
for r in (1, .75, .5, .25):
    a = r * w; x = (rem * a - (p1 - p2)) / L1
    say(f"  if the removed winners averaged ${a:4.0f} ({r:.0%} of v2's): average loser ${x:7,.0f} = {x/w:.0f} v2 wins")
say(f"chance that dropping {n1-n2} of {n1} trades at random drops all {L1} losers: {np.prod([(n1-n2-i)/(n1-i) for i in range(L1)]):.1e}")

J = lambda m: m + 360
ENT = np.r_[J(345):J(430), J(570):J(750)]; END = J(960); REF = 27000.
S = load(); S = [s for s in S if s["d"] >= pd.Timestamp("2017-12-15")]
GRID = {"1": [(5, 120), (5, 300), (5, 600)], "2": [(10, 300), (10, 600), (15, 600)], "3": [(1.5, 600), (2, 600)], "4": [(3, 600), (2, 300)]}
PART = sys.argv[1] if len(sys.argv) > 1 else "3"; CFG = GRID[PART]
ds, feats, res = [], [], {c: [] for c in CFG}
for i in range(6, len(S)):
    s, p = S[i], S[i-1]; h, l, c, v = (s[k].astype(float) for k in "hlcv"); o0 = float(s["o"][0]); e = c[ENT]; q = e / REF
    fut = np.arange(1380)[None, :]; ok = (fut > ENT[:, None]) & (fut < END)
    hh = np.where(ok, h, -1e9); ll = np.where(ok, l, 1e9); cx = c[END-1]
    def first(m): return np.where(m.any(1), m.argmax(1), 9999)
    lev = {}
    for x in {x for t in CFG for x in t}:
        d = (x * q)[:, None]; lev[x] = first(hh >= e[:, None] + d), first(ll <= e[:, None] - d)
    for tp, sl in CFG:
        both = []
        for sd in (0, 1):
            t, st = lev[tp][sd], lev[sl][1-sd]; tm = (cx - e) * (1 if sd == 0 else -1) / q
            both.append(np.where((t < st), tp, np.where(st < 9999, -sl, tm)) - .5 / q)      # both in one bar = loss
        res[tp, sl].append(np.stack(both, 1))
    cv = np.r_[0, np.cumsum(v)]; mom = lambda n: (e - c[ENT-n]) / e
    r = lambda n: np.array([h[k-n+1:k+1].max() - l[k-n+1:k+1].min() for k in ENT]) / e
    one = np.ones(len(ENT))
    F = np.stack([ENT, one*s["d"].weekday(), r(10), r(30), r(60), (np.maximum.accumulate(h)[ENT]-np.minimum.accumulate(l)[ENT])/e,
        one*(p["h"].max()-p["l"].min())/o0, (cv[ENT+1]-cv[ENT-9])/np.maximum(cv[ENT+1]-cv[ENT-59], 1),
        mom(5), mom(10), mom(30), mom(60), (e-o0)/e, (e-S[i-5]["c"][-1])/e, (e-p["h"].max())/e, (e-p["l"].min())/e], 1)   # 8 unsigned + 8 signed
    feats.append(F); ds.append(s["d"])
ds = pd.DatetimeIndex(ds); F = np.stack(feats); R = {k: np.stack(x) for k, x in res.items()}
cut = ds[-1] - pd.DateOffset(months=38); IS = ds >= cut
say(f"\n## B - filter placebo | choose {cut.date()} -> {ds[-1].date()} ({IS.sum()} days), unseen {ds[0].date()} -> ({(~IS).sum()} days)")
say("target/stop in points at NQ 27,000, else out at 16:00 NY, cost 0.5 pt; 40 no-edge bots per row, ~2.24 trades a day")
say(" tp/sl    | win% all | avg pts all | filtered: 0 losers in | median losers before->after | unseen loss rate: all -> filtered | unseen avg pts filtered")
QS = (.15, .3, .5, .7, .85)
def lits(X, Q): return np.concatenate([X[:, :, None] <= Q[None], X[:, :, None] > Q[None]], 2).reshape(len(X), -1)
for cfg in CFG:
    a = []
    for seed in range(40):
        g = np.random.default_rng(seed); D = len(ds); n = 2 + (g.random(D) < .24)
        di = np.repeat(np.arange(D), n); k = g.integers(0, len(ENT), len(di)); sd = g.integers(0, 2, len(di))
        x = R[cfg][di, k, sd]; X = F[di, k].copy(); X[:, 8:] *= np.where(sd == 0, 1, -1)[:, None]
        m = IS[di]; Q = np.quantile(X[m], QS, axis=0).T; L = lits(X[m], Q).astype(np.float32); bad = x[m] <= 0
        ii, jj = np.triu_indices(L.shape[1]); P = L[:, ii] * L[:, jj]
        kept = P.T @ L; lose = P[bad].T @ L[bad]; fr = kept / m.sum(); good = (fr >= .35) & (fr <= .5)
        sc = np.where(good, lose - kept * 1e-6, 1e9); 
        pick = []                                                     # 4th filter on the 200 best triples that keep enough
        s3 = np.where(fr >= .35, lose - kept * 1e-6, 1e9).ravel()
        for z in np.argpartition(s3, 200)[:200]:
            u, w3 = np.unravel_index(z, sc.shape); T = P[:, u] * L[:, w3]; k4 = T @ L; l4 = T[bad] @ L[bad]
            s4 = np.where((k4 / m.sum() >= .35) & (k4 / m.sum() <= .5), l4 - k4 * 1e-6, 1e9); w4 = s4.argmin(); pick.append((s4[w4], l4[w4], u, w3, w4))
        _, lz, u, w3, w4 = min(pick)
        U = lits(X[~m], Q); f = U[:, ii[u]] & U[:, jj[u]] & U[:, w3] & U[:, w4]; y = x[~m]
        a.append((np.mean(x > 0), x.mean(), bad.sum(), lz, np.mean(y <= 0), np.mean(y[f] <= 0), y[f].mean()))
    a = np.array(a); md = np.median(a, 0)
    say(f" +{cfg[0]:>3}/-{cfg[1]:3d} | {a[:,0].mean():7.2%} | {a[:,1].mean():+10.2f}  | {np.mean(a[:,3]==0):6.0%} of bots       | {md[2]:4.0f} -> {md[3]:3.0f}                | {a[:,4].mean():6.2%} -> {a[:,5].mean():6.2%}                  | {a[:,6].mean():+.2f}")
open(os.path.join(H, f"v2_claim_results_{PART}.txt"), "w").write("\n".join(OUT) + "\n")
