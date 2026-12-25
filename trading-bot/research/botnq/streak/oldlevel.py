"""The level's AGE instead of a fixed range end. 1) age ladder at every range end; 2) rolling version: the running high / low since a start time, touched after at least A quiet minutes, any time in a window, several a day, one position at a time; 3) the opposite (fresh levels) as a placebo; 4) the same rules on ES, which had no part in the choice (target, stop and gap scaled by the usual daily range).
NQ points per 1 MNQ first entry, minute bars, after fees; before / last year split on 16 Dec 2025.   python oldlevel.py -> oldlevel.txt"""
import sys, numpy as np, pandas as pd, more as M, oldyears as Y, robust as R; from multiprocessing import Pool
O = Y.O; ZZ = {}
def data(sym):
    if sym not in ZZ:
        if sym == "NQ": ZZ[sym] = M.Z()
        else: z = Y.load(sym); z["dow"] = z["days"].weekday.values; ZZ[sym] = z
    return ZZ[sym]
def dayrange(z): k = z["days"] >= Y.CUT; a = slice(570 + O, 960 + O); return np.nanmedian(np.nanmax(z["M"]["h"][k][:, a], 1) - np.nanmin(z["M"]["l"][k][:, a], 1))
def roll(z, start, A, B, t0, until):                                                      # touches of the running extreme whose age is A..B minutes
    out = []; q = np.flatnonzero(z["days"] >= Y.CUT)
    for s, X in ((1, z["M"]["h"][q]), (-1, -z["M"]["l"][q])):
        X = np.nan_to_num(X[:, start + O:until + O], nan=-1e9); run = np.maximum.accumulate(X, 1); prev = np.c_[np.full(len(X), -1e9), run[:, :-1]]; new = X >= prev; ix = np.where(new, np.arange(X.shape[1])[None], 0); last = np.maximum.accumulate(ix, 1); last = np.c_[np.zeros(len(X), int), last[:, :-1]]; age = np.arange(X.shape[1])[None] - last
        hit = new & (prev > -1e8) & (age >= A) & (age < B); hit[:, :t0 - start] = False; d, m = np.nonzero(hit); out.append(np.stack([q[d], np.full(len(d), s), m + start, prev[d, m] * s], 1))
    g = np.concatenate(out); return g[np.lexsort((g[:, 2], g[:, 0]))].astype(float)
def trades(sym, w, cfg, wed=False, dirn=1):
    z = data(sym); g = roll(z, *w); di = g[:, 0].astype(int); k = np.isfinite(z["op"][di]) & ~z["short"][di]
    if not wed: k &= z["dow"][di] != 2
    if dirn: k &= (g[:, 3] - z["op"][di]) * g[:, 1] > 0
    g = g[k]; f = np.ones(len(z["days"])) * (1. if sym == "NQ" else dayrange(z) / dayrange(data("NQ"))); p, ex, ad, wo = Y.sim(z, g, f, *cfg, comm=M.FEE if sym == "NQ" else 1.9 / 5, slip=1.25 if sym == "NQ" else .25 / f[0] + 0.); T = np.c_[g, p, ex, ad, wo]; return M.join(T)
def st(sym, T):
    p = T[:, 4]; d = data(sym)["days"][T[:, 0].astype(int)] >= M.MID; o = []
    for q in (p[~d], p[d]): k = np.flatnonzero(np.r_[True, q <= 0, True]); e = np.r_[0, q.cumsum()]; o.append((len(q), int((q <= 0).sum()), q.mean() if len(q) else 0., int((np.diff(k) - 1).max()), (np.maximum.accumulate(e) - e).max()))
    return o
def job(a): sym, w, c, wed = a; return a, st(sym, trades(sym, w, c, wed))
f = lambda o: " | ".join(f"n {x[0]:4d} los {x[1]:3d} win {1-x[1]/max(x[0],1):.1%} avg {x[2]:+6.2f} long {x[3]:3d} dd {x[4]:4.0f}" for x in o); h = lambda x: f"{x%1440//60:02d}:{x%60:02d}"
def ladder(a): lo, b = a; return lo, R.stat(R.tr(b, age=lo))
if __name__ == "__main__":
    C1, C2 = (10, 250, 1, 20), (15, 250, 1, 20)
    G = [("NQ", (s, A, 10**4, t0, u), c, wed) for s in (-360, 0, 525, 570) for A in (5, 10, 15, 20, 30, 45, 60, 90) for t0 in (590, 605, 630) for u in (720, 780, 840, 900) for c in (C1, C2) for wed in (False, True)]
    base = ("NQ", (525, 20, 10**4, 605, 720), C1, False)
    with Pool(12) as p:
        L = p.map(ladder, [(a, b) for a in (0, 5, 10, 15, 20, 30, 45) for b in range(590, 621)], 4); print("1) range from 08:45, all 31 ends 09:50-10:20, by the least age of the level")
        for a in (0, 5, 10, 15, 20, 30, 45): S = [s for x, s in L if x == a]; print(f"  age {a:2d}+: " + " | ".join(f"n {np.mean([s[i][0] for s in S]):4.0f} losers {np.mean([s[i][1] for s in S]):4.1f} avg {np.mean([s[i][2] for s in S]):+6.2f} worst end {min(s[i][2] for s in S):+6.2f}" for i in (0, 1)))
        Q = dict(p.map(job, G, 8)); print(f"\n2) rolling, {len(G)} versions; marginals of the average trade (before | last year), target 10, no Wednesday"); K = [k for k in Q if k[2] == C1 and not k[3]]
        for nm, i, F in (("start", 0, h), ("age", 1, str), ("first entry", 3, h), ("until", 4, h)):
            for v in sorted({k[1][i] for k in K}): S = [Q[k] for k in K if k[1][i] == v]; print(f"  {nm} {F(v)}: " + " | ".join(f"n {np.mean([s[j][0] for s in S]):4.0f} avg {np.sum([s[j][0]*s[j][2] for s in S])/np.sum([s[j][0] for s in S]):+6.2f} win {1-np.sum([s[j][1] for s in S])/np.sum([s[j][0] for s in S]):.1%}" for j in (0, 1)))
        q = pd.DataFrame([(Q[k][0][2], Q[k][1][2]) for k in K]); print("  rank correlation", round(q[0].corr(q[1], method="spearman"), 2)); nm = lambda k: f"since {h(k[1][0])}, age {k[1][1]}+, entries {h(k[1][3])}-{h(k[1][4])}, target {k[2][0]}{', with Wed' if k[3] else ''}"
        print("\nmost points before Dec 2025 with losers <= 2 %"); top = sorted([k for k in Q if Q[k][0][0] > 150 and Q[k][0][1] / Q[k][0][0] <= .02], key=lambda k: -Q[k][0][0] * Q[k][0][2])[:10]; [print("  " + nm(k), "::", f(Q[k])) for k in top]
        print("most points, any"); t2 = sorted(Q, key=lambda k: -Q[k][0][0] * Q[k][0][2])[:6]; [print("  " + nm(k), "::", f(Q[k])) for k in t2]
        P = [(sy, (s, a, b, 605, u), C1, False) for sy in ("NQ", "ES") for s, u in ((525, 720), (525, 840), (-360, 840)) for a, b in ((1, 5), (5, 10), (10, 20), (20, 40), (40, 80), (80, 10**4), (20, 10**4))]
        print("\n3+4) by age band, NQ and ES"); [print(f"  {a[0]} since {h(a[1][0])}, until {h(a[1][4])}, age {a[1][1]}-{a[1][2]}: {f(s)}") for a, s in p.map(job, P, 1)]
