"""Round 77: try to kill the round 76 setting (gates in RESULTS.md).  python prop/ftmo_verify.py <dir with nq/nq_old/spx/dax .pkl> <job>"""
import sys, os, numpy as np
import ftmo_lab as F
DIR, JOB = sys.argv[1], sys.argv[2]; BOOK = ("NB20", "RDM50"); POL = (2., .75, 2.); C, SL, D = 1e-4, .5e-4, 252; RU = F.FTMO2


def setup(f, S=None):
    S = S or F.sessions(os.path.join(DIR, f + ".pkl")); return S, np.array([s["d"].year for s in S]), tuple(np.array([s[k] for s in S]) for k in "ohl"), {k: np.array(v, float) for k, v in F.legs(S).items()}


def go(W, L, st, b=BOOK, p=POL, c=C, q=0., late=0, side=None, drop=None):
    T = {k: L[k] if drop is None else L[k][~np.isin(L[k][:, 0], drop)] for k in b}
    R, ptr = F.book(T, side or {k: T[k][:, 1] for k in b}, W, len(W[0]), c, c / 2, late); return F.many(R, ptr, st, *p, q, D, RU)


def coin(W, L, st, k=40):
    g = np.random.default_rng(3); return np.array([go(W, L, st, side={x: g.choice([-1., 1.], len(L[x])) for x in BOOK})[:, 0].mean() for _ in range(k)])


def legstat(S, yr, W, L, a=0, b=9999):
    for k in BOOK:
        T = L[k][(yr[L[k][:, 0].astype(int)] >= a) & (yr[L[k][:, 0].astype(int)] <= b)]; r = F.walk(*W, T, T[:, 1], C, SL)[:, 0]
        print(f"    {k}: {len(r)} trades, win {100 * np.mean(r > 0):.0f}%, avg {r.mean():+.3f} R, t {r.mean() / r.std() * len(r) ** .5:+.2f}")


if JOB == "market":
    for f, nm in (("nq_old", "V4 Nasdaq 2011-14"), ("spx", "V3 S&P 2015-26"), ("dax", "V3b DAX 2015-26")):
        S, yr, W, L = setup(f); st = np.arange(21, len(S) - D); z = go(W, L, st); c = coin(W, L, st); ok = z[:, 0].mean() > np.percentile(c, 95)
        print(f"{nm} ({len(S)} sessions): {F.desc(z)}\n    coin mean {c.mean():+,.0f}, 95th {np.percentile(c, 95):+,.0f} -> {'PASS' if ok else 'FAIL'}"); legstat(S, yr, W, L)
if JOB == "engine":
    S, yr, W, L = setup("nq"); rng = np.random.default_rng(1); bad = tot = 0
    for i in rng.choice(np.arange(30, len(S)), 250, replace=False):                     # V1: rewrite the future of one day
        i = int(i); m = int(rng.integers(960, 1290)); s = {k: (v.copy() if k != "d" else v) for k, v in S[i].items()}
        for k in "ohlc": s[k][m + 1:] *= 1 + rng.normal(0, .02)
        A = F.legs(S[i - 30:i + 1]); B = F.legs(S[i - 30:i] + [s])
        for k in BOOK:
            a = {(t[1], t[2]) for t in A[k] if t[0] == 30 and t[2] <= m + 1}; b = {(t[1], t[2]) for t in B[k] if t[0] == 30 and t[2] <= m + 1}; tot += len(a); bad += len(a ^ b)
    print(f"V1 look-ahead: {bad} differences in {tot} entries -> {'PASS' if bad == 0 else 'FAIL'}"); av = {k: [] for k in BOOK}
    for sd in range(12):                                                                # V2: random up / down for every candle
        g = np.random.default_rng(sd); SS = []; px = S[0]["o"][0]; prev = S[0]["o"][0]
        for s in S:
            pc = np.r_[prev, s["c"][:-1]]; e = g.choice([-1., 1.], 1380); r = {k: np.log(s[k] / pc) * e for k in "ohlc"}; prev = s["c"][-1]
            lc = np.r_[0, np.cumsum(r["c"])]; b = np.log(px) + lc[:-1]; n = {k: np.exp(b + r[k]) for k in "ohlc"}; hh = np.maximum(n["h"], n["l"]); n["l"] = np.minimum(n["h"], n["l"]); n["h"] = hh; n["d"] = s["d"]; px = n["c"][-1]; SS.append(n)
        _, y2, W2, L2 = setup("", SS)
        for k in BOOK: av[k].append(F.walk(*W2, L2[k], L2[k][:, 1], C, SL)[:, 0].mean())
    m = {k: float(np.mean(v)) for k, v in av.items()}; print("V2 fake market, avg R per trade:", {k: round(v, 3) for k, v in m.items()}, "->", "PASS" if max(m.values()) <= .02 else "FAIL")
if JOB == "plateau":
    S, yr, W, L = setup("nq"); B = np.array([i for i in range(21, len(S) - D) if yr[i] >= 2021]); N = {}
    X = {k: np.array(v, float) for k, v in F.legs(S, (.0015, .0025)).items()}; L.update({k: X[k] for k in ("NB15", "NB25")})
    for v in (.003, .004, .006, .0075): t = L["RDM50"].copy(); t[:, 4] = v; L[f"RDM{int(v * 1e4)}"] = t
    for a in ("NB15", "NB20", "NB25", "NB30"):
        for b in ("RDM30", "RDM40", "RDM50", "RDM60", "RDM75"): N[a + b] = go(W, L, B, (a, b))
    for re in (1, 1.5, 2, 2.5):
        for rf in (.5, .75, 1, 1.25):
            for ds in (1.5, 2, 3): N[f"{re}/{rf}/{ds}"] = go(W, L, B, p=(re, rf, ds))
    import pandas as pd
    raw = pd.read_pickle(os.path.join(DIR, "nq.pkl"))
    for m in (-2, -1, 1, 2):
        q = raw.copy(); q.index = q.index + pd.Timedelta(minutes=m); q.to_pickle(os.path.join(DIR, "_sh.pkl")); S2, y2, W2, L2 = setup("_sh"); z = go(W2, L2, np.array([i for i in range(21, len(S2) - D) if y2[i] >= 2021])); N[f"clock {m:+d}"] = z; print(f"   whole clock {m:+d} min: {F.desc(z)}")
    os.remove(os.path.join(DIR, "_sh.pkl")); md = np.array([np.median(z[:, 0]) for z in N.values()]); ok = np.mean(md > 0) >= .8
    print(f"V5 neighbours: {len(md)} settings, {100 * np.mean(md > 0):.0f}% with a median year > 0; medians {md.min():+,.0f} .. {np.median(md):+,.0f} .. {md.max():+,.0f} -> {'PASS' if ok else 'FAIL'}")
    base = go(W, L, B); R, ptr = F.book({k: L[k] for k in BOOK}, {k: L[k][:, 1] for k in BOOK}, W, len(S), C, SL); dr = np.array([R[ptr[i]:ptr[i + 1], 0].sum() for i in range(len(S))]); dr[yr < 2021] = 0
    for k in (10, 20): z = go(W, L, B, drop=np.argsort(-dr)[:k]); print(f"V6 without the {k} best days: {F.desc(z)}", ("-> PASS" if np.median(z[:, 0]) > 0 else "-> FAIL") if k == 10 else "")
    for c in (1.5, 2, 3, 4): print(f"   cost {c} bp: {F.desc(go(W, L, B, c=c * 1e-4))}")
    g = np.random.default_rng(9); LL = {k: L[k].copy() for k in BOOK}; h = []
    for s in range(8):
        for k in BOOK: LL[k] = L[k].copy(); d = g.random(len(L[k])) < .5; LL[k][d, 2] += 1
        h.append(go(W, LL, B, c=1.5e-4, q=.1))
    h = np.vstack(h); print(f"REALISTIC (half late 1 min, 1.5 bp, 10% refused): {F.desc(h)}; p25 {np.percentile(h[:, 0], 25):+,.0f} p75 {np.percentile(h[:, 0], 75):+,.0f}"); legstat(S, yr, W, L, 2021)
if JOB == "select":
    from itertools import combinations, product
    S, yr, W, L = setup("nq"); n = len(S); A = np.array([i for i in range(21, n - D) if yr[i] <= 2019 and yr[i + D] <= 2020]); B = np.array([i for i in range(21, n - D) if yr[i] >= 2021])
    fam = {"NB": ["NB20", "NB30", "NB40"], "RDM": ["RDM50", "RDM100", "RDM10"], "R31": ["R31_50", "R31_100"], "LATE": ["LATE"]}; res = []
    for m in (1, 2, 3):
        for fs in combinations(fam, m):
            for b in product(*[fam[f] for f in fs]):
                R, ptr = F.book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, C, SL)
                for p in product((.5, .75, 1, 1.5, 2), (.25, .5, .75, 1, 1.5, 2), (2., 99.)):
                    u, v = (F.many(R, ptr, x[::3], *p, 0., D, RU) for x in (A, B)); res.append((b, p, np.mean(u[:, 0] > 0), np.median(u[:, 0]), u[:, 2].mean(), np.mean(v[:, 0] > 0), np.median(v[:, 0]), v[:, 2].mean()))
    g = max((r for r in res if r[7] <= 4), key=lambda r: (round(r[5], 2), r[6])); print(f"V7 chosen on 2021-26: {g[0]} {g[1]} there {100 * g[5]:.0f}% {g[6]:+,.0f} -> on 2015-20: {100 * g[2]:.0f}% {g[3]:+,.0f} -> {'PASS' if g[3] > 0 else 'FAIL'}")
    me = next(r for r in res if r[0] == BOOK and r[1] == POL); a, b = np.array([r[3] for r in res]), np.array([r[6] for r in res])
    print(f"V8 our median 2021-26 beats {100 * np.mean(b < me[6]):.0f}% of {len(res)} settings; best after the fact {b.max():+,.0f} ({res[int(b.argmax())][:2]}, which made {a[int(b.argmax())]:+,.0f} in 2015-20); rank correlation between the two periods {np.corrcoef(a.argsort().argsort(), b.argsort().argsort())[0, 1]:+.2f}")
