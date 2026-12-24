"""Ideas for fewer / smaller losses on 'leave at the first 5-minute candle that closes in profit' (bar_exit.py). 1-minute bars, 1.25 entry slip, $1.90 a micro, one position at a time.
Chosen on Oct 2023 - 15 Dec 2025, judged on the next year and 2018 - Oct 2023.   python ideas.py"""
import time, itertools, numpy as np, pandas as pd, bar_exit as B, new_bar as N, factory as FA; from multiprocessing import Pool; O, END, first = N.O, 960, B.first; R = FA.FIRM["MFFU Rapid 150K"]
SV = [60, 100, 150, 200, 300, ("w", .5), ("w", 1.), ("adr", .25), ("adr", .5)]; GR = [(S, tm, es, cs) for S in SV for tm in (0, 3, 6, 12, 24) for es in (0, 2, 4, 8, 16) for cs in (0, 30, 60, 100)]; BASE = (200, 0, 0, 0)
def data(how):
    if (how, "D") in N.S: return N.S[how, "D"]
    Z, f, g, d, X = N.prep(how); up, dn, cl, m, F = B.path(Z, f, g); di, e = g[:, 0].astype(int), g[:, 1]; ix = np.minimum((m + O)[:, None] + np.arange(up.shape[1]), END + O - 1); lv = g[:, 3]; o0 = Z["M"]["o"][di, m + O]; o0 = np.where(np.isfinite(o0), o0, lv); P = np.where(e > 0, np.maximum(lv, o0), np.minimum(lv, o0)) + e * 1.25 * F; raw = np.where(e[:, None] > 0, Z["M"]["h"][di[:, None], ix] - P[:, None], P[:, None] - Z["M"]["l"][di[:, None], ix]) / F[:, None]
    col = np.arange(up.shape[1])[None]; last = END - 1 - m; edge = ((m[:, None] + col + 1) % 5 == 0) & (col <= last[:, None]); N.S[how, "D"] = (up, dn, cl, m, F, np.nan_to_num(raw, nan=-1e9), edge, np.cumsum(edge, 1), last, X.width.values * Z["adr"][di] / F, Z["adr"][di] / F, g, d, X); return N.S[how, "D"]
def sim(how, c):
    up, dn, cl, m, F, raw, edge, ne, last, wd, adr, g, d, X = data(how); S, tm, es, cs = c; n = len(m); j = np.arange(n); s_ = np.full(n, float(S)) if not isinstance(S, tuple) else np.clip(S[1] * (wd if S[0] == "w" else adr), 40, 300)
    x = first(edge & (cl >= .95 / F[:, None] + .25)); x = np.minimum(x, last); st = first(dn >= s_[:, None])
    if tm: x = np.minimum(x, first(edge & (ne == tm)))
    if cs: x = np.minimum(x, first(edge & (cl <= -cs)))
    p = cl[j, x] - .25; ec = first((ne >= es) & ~(edge & (ne == es)) & (raw >= 1.5)) if es else np.full(n, 10**6); q = ec <= x; p = np.where(q, 1.25, p); t = np.minimum(x, ec); h = st <= t; p = np.where(h, -s_ - .75, p); t = np.minimum(t, st); v = p - .95 / F; ex = m + t; ok = np.ones(n, bool); la = (-1, -1)
    for i in range(n):
        if g[i, 0] == la[0] and g[i, 2] <= la[1]: ok[i] = False
        else: la = (g[i, 0], ex[i])
    return v, ok, np.minimum(dn[j, np.minimum(t, dn.shape[1] - 1)], s_ + .75), up[j, np.minimum(t, dn.shape[1] - 1)]
def st(v): q = np.r_[0, v.cumsum()]; return dict(n=len(v), avg=v.mean(), t=v.mean() / v.std() * len(v)**.5, win=np.mean(v > 0), big=int((v < -40).sum()), worst=v.min(), dd=(np.maximum.accumulate(q) - q).max(), tot=v.sum())
def job(c):
    v, ok, _, _ = sim("raw", c); d = data("raw")[12]; tr = np.asarray(d < N.T.SPLIT); o, ko, _, _ = sim("price", c); return c, st(v[tr & ok]), st(v[~tr & ok]), st(o[ko])
def days(c, keep=None, how="raw"):
    v, ok, a, b = sim(how, c); d = data(how)[12]; k = ok if keep is None else ok & keep; z = pd.DataFrame(dict(day=d, v=v, a=np.clip(a, 0, None), b=np.clip(b, 0, None)))[k]; return [(q.toordinal(), [(x, max(y, -x), max(x, w)) for x, y, w in zip(r.v, r.a, r.b)]) for q, r in z.groupby("day")]
def acct(D, n): E, L = FA.evals(R, D, n), FA.funds(R, D, n, 0); c = FA.path(R, D, E, L, 0)[0]; mo = np.mean([FA.path(R, D, E, L, s)[0]["permonth"] for s in range(0, max(1, len(D) // 3), 12)]); return dict(n=n, b=c["bought"], f=c["failed"] + c["funded_lost"], p=c["payouts"], net=c["net"], mo=mo)
def best_acct(c, keep=None): # size picked on the choosing period
    D = days(c, keep); cut = N.T.SPLIT.toordinal(); A = [x for x in D if x[0] < cut]; n = max((acct(A, n) for n in (2, 3, 4, 6, 8, 10, 15)), key=lambda q: q["mo"])["n"]; return acct(D, n), acct([x for x in D if x[0] >= cut], n)
line = lambda a, b, o: f"choose {a['avg']:+.2f} t{a['t']:+.1f} win {a['win']:.0%} big losers {a['big']/25.8:.1f}/mo dd {a['dd']:.0f} | next year {b['avg']:+.2f} t{b['t']:+.1f} win {b['win']:.0%} big {b['big']/11.4:.1f}/mo dd {b['dd']:.0f} | 2018-23 {o['avg']:+.2f}"
if __name__ == "__main__":
    t0 = time.time(); data("raw"); data("price")
    with Pool(6) as p:
        Q = {r[0]: r[1:] for r in p.imap_unordered(job, GR, 10)}; print(f"{len(GR)} ways, {time.time()-t0:.0f}s   (stop, out after n candles, escape at 0 after n candles, stop on a candle close at -x)"); print("BASE", BASE, line(*Q[BASE]))
        print("\none idea at a time, on stop 200")
        for c in [(200, k, 0, 0) for k in (3, 6, 12, 24)] + [(200, 0, k, 0) for k in (2, 4, 8, 16)] + [(200, 0, 0, k) for k in (30, 60, 100)] + [(S, 0, 0, 0) for S in SV if S != 200]: print("  ", c, line(*Q[c]))
        fin = [BASE]
        for nm, k in (("highest t", lambda c: -Q[c][0]["t"]), ("most points per drawdown", lambda c: -Q[c][0]["tot"] / Q[c][0]["dd"])):
            top = sorted(GR, key=k)[:6]; fin += top[:4]; print(f"\nbest by {nm}, chosen to Dec 2025"); [print("  ", c, line(*Q[c])) for c in top]
        both = [c for c in GR if Q[c][0]["avg"] > 0 and Q[c][2]["avg"] > 0]; print(f"\npositive in the choosing period AND 2018-23: {len(both)} of {len(GR)}; of those positive next year {sum(Q[c][1]['avg'] > 0 for c in both)}"); tb = sorted(both, key=lambda c: -min(Q[c][0]["t"], Q[c][2]["t"]))[:5]; [print("  ", c, line(*Q[c])) for c in tb]; fin = list(dict.fromkeys(fin + tb[:2])); print("\naccounts, size chosen to Dec 2025")
        for c, (w, l) in zip(fin, p.map(best_acct, fin)): print(f"   {c} {w['n']} MNQ | 38 months: bought {w['b']} burned {w['f']} payouts {w['p']} net {w['net']:,.0f}, {w['mo']:,.0f}/mo | next year {l['mo']:,.0f}/mo bought {l['b']}")
    print(f"{time.time()-t0:.0f}s")
