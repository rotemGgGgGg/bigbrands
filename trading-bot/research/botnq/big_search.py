"""BIG SEARCH for one bot that fits BOTH published sets, with fake targets searched in exactly the same way.
Mandatory: 27 of 28 charted trades kept, 16 Dec = loss in the 06:08-06:09 bar + two wins (big_base.py found the windows that allow it).
Old version: 1,777 trades, 22 losers, no loser 25 Jul 2025 - 15 Dec 2026, $146,000 at the one size that makes 16 Dec -$3,515, November days correlated.
New version: same windows, target and stop, any filter / management: 762 trades, 0 losers, $143,000 at the same size.
    python botnq/big_search.py -> botnq/big_search.md, big_best.csv      (1-minute bars, stop first in a bar)"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2"); os.environ.setdefault("OMP_NUM_THREADS", "2")
import sys, itertools, pickle, time, numpy as np, pandas as pd
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import big_base as B
from big_base import Z, DAYS, HIS, TMP
A1 = [(a, 360, t) for a in (-45, -30, -15, 0, 15) for t in (600, 630, 660)]; A2 = [(a, b, t) for a in (530, 540, 550) for b in (602, 605, 608) for t in (750, 780, 810, 840)]
LISTS = [(1, *x) for x in A1] + [(2, *x) for x in A2]
TPS = [("p", x) for x in (2, 2.5, 3, 3.5, 4, 5, 6)] + [("r", x) for x in (.01, .015, .02, .03, .04)]
SLS = [("p", x) for x in (30, 40, 50, 60, 70, 80, 100)] + [("r", x) for x in (.3, .4, .5, .75, 1, 1.5, 2)]
MG = ["none"] + [f"out after {x} min" for x in (5, 10, 15, 30, 60)] + [f"stop to +{o} after +{t}" for t in (1, 2) for o in (0, .5)] + [f"double at -{x}" for x in (10, 20, 30)]
NE = len(TPS) * len(SLS) * len(MG); EXN = [(i, j, k) for i in range(len(TPS)) for j in range(len(SLS)) for k in range(len(MG))]
from gap_dates import NFP, CPI, PPI, RET, JOL, FOMC, HOL, ISM
DIR = ["mss15m", "mss1h", "mss4h", "day open", "vwap", "yesterday"]; DIRS = [()] + [(a,) for a in DIR] + list(itertools.combinations(DIR, 2))
NEWS = ["all days", "no CPI", "no CPI/NFP", "no 08:30 release", "no release day", "not within 15 min of a release"]; WD = ["", "no Mon", "no Fri", "no Mon/Fri"]; HO = ["", "no holidays"]; RG = [(a, b) for a in (0, .1, .2) for b in (0, .1, .2)]; MX = [2, 1]
MASKS = list(itertools.product(DIRS, range(6), range(4), range(2), range(9), MX))
E830, E10 = NFP | CPI | PPI | RET, JOL | ISM
def feats(S, bot):
    di, s, m = S[:, 0].astype(int), S[:, 1], S[:, 2].astype(int); px, rg = S[:, 3], S[:, 4]; d = DAYS[di]; c = m + 360; f = {}
    for k in ("mss15m", "mss1h", "mss4h"): f[k] = Z[k][di, c - 1] == s
    op = np.array([Z["o"][i][np.isfinite(Z["o"][i])][0] for i in di]); f["day open"] = (px - op) * s > 0; vw = np.array([Z["vw"][i, :q][np.isfinite(Z["vw"][i, :q])][-1] for i, q in zip(di, c)]); f["vwap"] = (px - vw) * s > 0
    cl = np.array([r[np.isfinite(r)][-1] for r in Z["c"]]); f["yesterday"] = (cl[di - 1] - cl[di - 2]) * s > 0
    I = lambda S_: np.asarray(d.isin(list(S_))); near = (I(E830) & (abs(m - 510) <= 15)) | (I(E10) & (abs(m - 600) <= 15)) | (I(FOMC) & False)
    nw = [np.ones(len(S), bool), ~I(CPI), ~I(CPI | NFP), ~I(E830), ~I(E830 | E10 | FOMC), ~near]; w = d.weekday.values; wd = [np.ones(len(S), bool), w != 0, w != 4, (w != 0) & (w != 4)]; ho = [np.ones(len(S), bool), ~I(HOL)]
    u, ix = np.unique(di, return_index=True); r = rg[ix] / px[ix]; pc = np.array([np.mean(r[max(0, i - 60):i] <= r[i]) if i >= 20 else .5 for i in range(len(u))])[np.searchsorted(u, di)]
    rr = [(pc >= a) & (pc <= 1 - b) for a, b in RG]; first = np.r_[True, di[1:] != di[:-1]]; mx = [np.ones(len(S), bool), first]
    a = np.stack([np.logical_and.reduce([f[k] for k in q]) if q else np.ones(len(S), bool) for q in DIRS]); b = np.stack([x & y & z_ for x in nw for y in wd for z_ in ho]); c_ = np.stack([x & y for x in rr for y in mx])
    return (a[:, None, None] & b[None, :, None] & c_[None, None]).reshape(len(MASKS), -1)
def outcomes(S):
    """points per trade for every exit: (NE, n), and minutes to exit"""
    n = len(S); di, s, m = S[:, 0].astype(int), S[:, 1:2], S[:, 2].astype(int); px, rg = S[:, 3:4], S[:, 4]; W = 960 + 360 - (m + 360); T_ = W.max(); idx = (m + 360)[:, None] + np.arange(T_); bad = idx >= 1320; idx = np.minimum(idx, 1319)
    g = lambda k: np.where(bad, np.nan, Z[k][di[:, None], idx]); h, l, c = g("h"), g("l"), g("c"); f = np.nan_to_num(np.where(s > 0, h - px, px - l), nan=-1e9); a = np.nan_to_num(np.where(s > 0, px - l, h - px), nan=-1e9); cl = (c - px) * s
    a[:, 0] = np.maximum(0, -cl[:, 0]); cl = pd.DataFrame(cl).ffill(axis=1).values; F, G = np.maximum.accumulate(f, 1), np.maximum.accumulate(a, 1); INF = 10**6; col = np.arange(T_)[None]
    first = lambda M: np.where(M.any(1), M.argmax(1), INF); val = lambda q: [v * rg if t == "r" else np.full(n, float(v)) for t, v in q]; tp, sl = val(TPS), val(SLS)
    ti = [first(F >= x[:, None]) for x in tp]; si = [first(G >= x[:, None]) for x in sl]; end = cl[:, -1]; be = {}
    for t in (1, 2):
        b = first(F >= t)
        for o in (0, .5): be[(t, o)] = first((a >= -o) & (col > b[:, None]))
    ad = {}
    for X in (10, 20, 30):
        q = first(G >= X); after = col > q[:, None]
        for i, x in enumerate(tp): ad[(X, i)] = first((f >= (x - 2 * X / 3)[:, None]) & after)
        ad[X] = q
    V, Q = np.empty((NE, n), np.float32), np.empty((NE, n), np.int32); e = 0
    for i, x in enumerate(tp):
        for j, y in enumerate(sl):
            a_, b_ = ti[i], si[j]; base = np.where(a_ < b_, x, np.where(b_ < INF, -y, end)); bq = np.minimum(a_, b_)
            for k, nm in enumerate(MG):
                v, q = base, bq
                if k and k <= 5: N = int(nm.split()[2]); late = bq > N; v = np.where(late, cl[:, min(N, T_ - 1)], base); q = np.where(late, N, bq)
                elif 6 <= k <= 9: t, o = ((1, 0), (1, .5), (2, 0), (2, .5))[k - 6]; z = be[(t, o)]; w = z <= bq; w &= ~((b_ <= z)); v = np.where(w, float(o), base); q = np.where(w, z, bq)
                elif k >= 10:
                    X = (10, 20, 30)[k - 10]; z = ad[X]; act = (z < a_) & (y > X); t3 = ad[(X, i)]; win = t3 < b_; v = np.where(act, np.where(win, 3 * x, np.where(b_ < INF, -y - 2 * (y - X), 3 * end + 2 * X)), base); q = np.where(act, np.minimum(t3, b_), bq)
                V[e], Q[e] = v, q; e += 1
    return V, Q
WST = [pd.Timestamp("2025-07-25")] + list(pd.date_range("2023-10-25", "2025-07-01", freq="MS")); WLEN = pd.Timestamp("2026-12-15") - pd.Timestamp("2025-07-25")
CAL = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640}; Y0 = np.array(list(CAL.values())); CD = [int(DAYS.get_loc(pd.Timestamp(2026, 11, k))) for k in CAL]; D16 = int(DAYS.get_loc(pd.Timestamp("2026-12-16")))
def prep(li):
    bot, a, b, t = LISTS[li]; S = B.signals(a, b, t, 0); M = feats(S, bot); V, Q = outcomes(S); D = {(int(x), int(y)): i for i, (x, y) in enumerate(S[:, :2])}
    hs = [D[(d, s)] for d, s, x, y in HIS if (d, s) in D and x <= S[D[(d, s)], 2] <= y]; keep = np.flatnonzero(M[:, hs].all(1)); Mo = M[keep].astype(np.float32).T; L = (V <= 0).astype(np.float32); d = DAYS[S[:, 0].astype(int)]
    Lw = np.stack([(L[:, w] @ Mo[w]).astype(np.int16) for st in WST for w in [np.asarray((d >= st) & (d <= st + WLEN))]])
    return li, dict(S=S, M=np.packbits(M, 1), V=V, Q=Q, keep=keep, nh=len(hs), N=Mo.sum(0), L=(L @ Mo).astype(np.int16), P=V @ Mo, Lw=Lw)
def zc(x): return np.minimum(np.abs(x), 4) ** 2
def corr(P, y): P = P - P.mean(-1, keepdims=True); y = y - y.mean(); s = np.sqrt((P**2).sum(-1) * (y**2).sum()); return np.where(s > 0, (P * y).sum(-1) / np.maximum(s, 1e-9), 0)
def targets():
    r = np.random.default_rng(7); T = [dict(kind="REAL", N=1777, L=22, R=3515.18 / 146000, w=0, day=D16, y=Y0, N2=762, R2=143 / 146)]
    for i in range(16): n = r.integers(1450, 1870); T.append(dict(kind="fake numbers", N=int(n), L=int(r.integers(8, 60)), R=3515.18 / 146000 * np.exp(r.uniform(-.7, .7)), w=0, day=D16, y=Y0, N2=int(n * r.uniform(.3, .65)), R2=r.uniform(.6, 1.0)))
    LD = pickle.load(open(os.path.join(TMP, "big_ld.pkl"), "rb"))
    for i in range(16):
        w = int(r.integers(1, len(WST))); c = [x for x in LD if not WST[w] <= DAYS[x] <= WST[w] + WLEN]; T.append({**T[0], "kind": "fake dates", "w": w, "day": int(r.choice(c)), "y": r.permutation(Y0)})
    return T
def stage1(b2):
    p = np.load; load = lambda i: pickle.load(open(os.path.join(TMP, f"big_{i}.pkl"), "rb")); two = load(b2); TG = targets(); out = {i: [] for i in range(len(TG))}; cnt = np.zeros(4, np.int64); lowest = np.full(3, 999); seen = set()
    def day(q, d): return np.flatnonzero(q["S"][:, 0] == d)
    for b1 in range(len(A1)):
        one = load(b1); common = np.intersect1d(one["keep"], two["keep"])
        if one["nh"] + two["nh"] < 27 or not len(common): continue
        k1, k2 = np.searchsorted(one["keep"], common), np.searchsorted(two["keep"], common); N = one["N"][k1] + two["N"][k2]
        for ti, t in enumerate(TG):
            pr = [(q, day(q, t["day"])) for q in (one, two)]; v = np.concatenate([q["V"][:, w] for q, w in pr], 1); los = v <= 0
            if ti <= 16: mins = pr[0][0]["Q"][:, pr[0][1]]; o = np.argsort(pr[0][0]["S"][pr[0][1], 2]); f = pr[0][1][o[0]]; e_ok = (los.sum(1) == 1) & (one["V"][:, f] <= 0) & (one["Q"][:, f] >= 5) & (one["Q"][:, f] <= 6)
            else: e_ok = los.sum(1) == 1
            E = np.flatnonzero(e_ok)
            if not len(E): continue
            P = one["P"][np.ix_(E, k1)] + two["P"][np.ix_(E, k2)]; L = one["L"][np.ix_(E, k1)] + two["L"][np.ix_(E, k2)]; Lw = one["Lw"][t["w"]][np.ix_(E, k1)] + two["Lw"][t["w"]][np.ix_(E, k2)]
            if ti > 16:                                                         # a fake loss day must also survive the filter
                kd = np.stack([np.unpackbits(q["M"][q["keep"][k]], axis=1)[:, w].all(1) if len(w) else np.ones(len(k), bool) for (q, w), k in zip(pr, (k1, k2))]).all(0)
            else: kd = np.ones(len(common), bool)
            r = -v[E].sum(1)[:, None] / np.where(P > 0, P, np.nan); mz = np.log(np.where(r > 0, r, np.nan) / t["R"]) / .2; z = zc((N / t["N"] - 1) / .05)[None] + zc((L - t["L"]) / 4) + zc(Lw) + np.nan_to_num(zc(mz), nan=16.) + np.where(kd, 0, 1e3)[None]
            if ti == 0: cnt[0] += z.size
            q = np.argpartition(z.ravel(), min(2500, z.size - 1))[:2500]; ei, mi = np.unravel_index(q, z.shape); g = z[ei, mi] < 900; ei, mi = ei[g], mi[g]
            if not len(ei): continue
            C = np.zeros((len(ei), 15))
            for b_, qd, k in ((0, one, k1), (1, two, k2)):
                mk = qd["M"][common]
                for c, dd in enumerate(CD):
                    for w in day(qd, dd): C[:, c] += qd["V"][E[ei], w] * ((mk[mi, w >> 3] >> (7 - (w & 7))) & 1)
            co = corr(C, t["y"]); tot = z[ei, mi] + zc((1 - co) / .5); order = np.argsort(tot); got = {}
            ps = (abs(N[mi] / t["N"] - 1) <= .05) & (abs(L[ei, mi] - t["L"]) <= 4) & (Lw[ei, mi] == 0) & (abs(mz[ei, mi]) <= 1)
            if ti == 0:
                full = (abs(N / t["N"] - 1) <= .05)[None] & (abs(L - t["L"]) <= 4); mo = np.nan_to_num(abs(mz), nan=9) <= 1
                for q_, u_ in enumerate((np.ones_like(full), (abs(N / t['N'] - 1) <= .05)[None] & np.ones_like(full), full)):
                    if u_.any(): lowest[q_] = min(lowest[q_], Lw[u_].min())
                cnt[1] += full.sum(); cnt[2] += (full & mo).sum(); cnt[3] += (full & mo & (Lw == 0)).sum()
            for j in order:
                e = E[ei[j]]; key = e // len(MG)
                if key in got: continue
                got[key] = 1; out[ti].append((tot[j], b1, b2, int(e), int(common[mi[j]]), int(N[mi[j]]), int(L[ei[j], mi[j]]), int(Lw[ei[j], mi[j]]), float(P[ei[j], mi[j]]), float(v[e].sum()), float(co[j]), bool(ps[j])))
                if len(got) >= 6: break
    return {k: sorted(v)[:60] for k, v in out.items()}, cnt, lowest
def stage2(a):
    b1, b2, key, olds = a; TG = targets(); q1, q2 = (pickle.load(open(os.path.join(TMP, f"big_{i}.pkl"), "rb")) for i in (b1, b2)); n1 = q1["V"].shape[1]; M = np.concatenate([np.unpackbits(q["M"], axis=1)[:, :q["V"].shape[1]] for q in (q1, q2)], 1); N = M.sum(1); g = np.flatnonzero((N >= 380) & (N <= 1300)); Mf = M[g].astype(np.float32).T; N = N[g]
    e = np.arange(key * len(MG), (key + 1) * len(MG)); V = np.concatenate([q1["V"][e], q2["V"][e]], 1); L = ((V <= 0).astype(np.float32) @ Mf).round().astype(int); P = V @ Mf; r = []
    for ti, o in olds:
        t = TG[ti]; z = zc((N / t["N2"] - 1) / .05)[None] + zc(L) + np.where(P > 0, zc(np.log(np.maximum(P, 1e-9) / o[8] / t["R2"]) / .05), 16.); j = np.unravel_index(z.argmin(), z.shape); ps = (abs(N / t["N2"] - 1) <= .05)[None] & (L == 0) & (abs(P / o[8] / t["R2"] - 1) <= .05)
        L0 = np.where((abs(N / t["N2"] - 1) <= .05)[None], L, 999); lm = np.unravel_index(L0.argmin(), L0.shape); r.append((ti, float(np.sqrt((o[0] + z[j]) / 8)), o, int(e[j[0]]), int(g[j[1]]), int(N[j[1]]), int(L[j]), float(P[j] / o[8]), int(ps.sum()), int(L0.min()), float(P[lm] / o[8])))
    return r
def nm(e): i, j, k = EXN[e]; f = lambda q, s: f"{s}{q[1]:g}" if q[0] == "p" else f"{s}{q[1]:.1%} of range"; return f"{f(TPS[i], '+')} / {f(SLS[j], '-')}, {MG[k]}"
def mk(i): d, n, w, h, r, x = MASKS[i]; return ", ".join([*(f"with {k}" for k in d), NEWS[n], *(x_ for x_ in (WD[w], HO[h]) if x_), *([f"range pct {RG[r][0]:.0%}-{1-RG[r][1]:.0%}"] if r else []), *(["1 a day per bot"] if x == 1 else [])])
hm = lambda x: f"{(x // 60) % 24:02d}:{x % 60:02d}"
if __name__ == "__main__":
    t0 = time.time(); OUT = []
    def say(s=""): print(s, flush=True); OUT.append(s)
    with Pool(8) as p:
        nm_ = []
        for li, r in p.imap_unordered(prep, range(len(LISTS))):
            pickle.dump(r, open(os.path.join(TMP, f"big_{li}.pkl"), "wb")); nm_.append((li, len(r["keep"]), r["nh"]))
    print("prep", round(time.time() - t0), "s", sorted(nm_)[:3], sorted(nm_)[-3:], flush=True)
    q1, q2 = (pickle.load(open(os.path.join(TMP, f"big_{LISTS.index(x)}.pkl"), "rb")) for x in ((1, 0, 360, 600), (2, 540, 605, 780))); e = EXN.index((TPS.index(("p", 3)), SLS.index(("p", 60)), 0)); d = np.concatenate([q["S"][q["V"][e] <= 0, 0] for q in (q1, q2)]).astype(int); u, c = np.unique(d, return_counts=True); pickle.dump([int(x) for x in u[c == 1] if x != D16], open(os.path.join(TMP, "big_ld.pkl"), "wb")); print("base +3/-60:", sum(q["V"].shape[1] for q in (q1, q2)), "trades", len(d), "losers", flush=True)
    TG = targets(); al = {i: [] for i in range(len(TG))}; cnt = 0; lows = []
    with Pool(6) as p:
        for o, c, lw in p.imap_unordered(stage1, range(len(A1), len(LISTS))):
            cnt = cnt + c; lows.append(lw)
            for k in o: al[k] += o[k]
    print("stage 1", round(time.time() - t0), "s", flush=True); job = {}
    for ti in al:
        al[ti] = sorted(al[ti])[:40 if ti else 120]
        for o in al[ti]: job.setdefault((o[1], o[2], o[3] // len(MG)), []).append((ti, o))
    fin = {i: [] for i in range(len(TG))}
    with Pool(5) as p:
        for r in p.imap_unordered(stage2, [(*k, v) for k, v in job.items()]):
            for x in r: fin[x[0]].append(x)
    print("stage 2", round(time.time() - t0), "s", len(job), "jobs", flush=True)
    for k in fin: fin[k].sort(key=lambda x: x[1])
    say(f"BIG SEARCH | windows kept by the mandatory conditions: 10,368 of 3,603,600; searched here {len(A1)*len(A2)} window pairs x {NE} exits x {len(MASKS)} filters = {len(A1)*len(A2)*NE*len(MASKS):,} combinations; after the mandatory conditions {cnt[0]:,} old-version candidates")
    say(f"old version: right trades (+-5 %) and losers (18-26): {cnt[1]:,}; also money within 20 %: {cnt[2]:,}; also no loser 25 Jul 2025 - 15 Dec 2026: {cnt[3]:,}")
    def show(x):
        ti, sc, o, e2, m2, n2, l2, r2, ps, lmin, rl = x; t = TG[ti]; b, a, bb, tt = LISTS[o[1]]; b, a2, bb2, tt2 = LISTS[o[2]]; c = 3515.18 / t["R"] / o[8]
        say(f"   score {sc:.2f} | bot 1 {hm(a)}-{hm(bb)} until {hm(tt)}, bot 2 {hm(a2)}-{hm(bb2)} until {hm(tt2)} | OLD {nm(o[3])}; {mk(o[4])}: {o[5]} trades, {o[6]} losers, {o[7]} in the no-loss window, loss day ${o[9]*c:,.0f} at ${c:.0f} a point, Nov corr {o[10]:+.2f} | NEW {MG[EXN[e2][2]]}; {mk(m2)}: {n2} trades, {l2} losers, {r2:.0%} of the old profit | joint passes here {ps}; fewest losers with ~N trades: {lmin} (keeps {rl:.0%})")
    say("\n## closest to Eliav"); [show(x) for x in fin[0][:6]]
    say("\n## fewest losers in his no-loss window among the 120 best: " + str(min(x[2][7] for x in fin[0])) + f" | best new version with 0 losers: " + str(sum(x[6] == 0 for x in fin[0])) + " of 120; fewest losers in any new version of the right size: " + str(min(x[9] for x in fin[0])))
    lo_ = np.min(lows, 0); say(f"## fewest losers 25 Jul 2025 - 15 Dec 2026 over ALL candidates that pass the mandatory conditions: {lo_[0]}; with ~1,777 trades: {lo_[1]}; with ~1,777 trades and 18-26 losers: {lo_[2]} (he says 0)")
    say("\n## placebo: best score per target (lower = closer), same search"); R = fin[0][0][1]
    for kd in ("fake numbers", "fake dates"):
        s = np.array(sorted(fin[i][0][1] if fin[i] else 9 for i in range(1, len(TG)) if TG[i]["kind"] == kd)); say(f"   {kd}: {', '.join(f'{x:.2f}' for x in s)} | real {R:.2f}: {np.mean(s <= R):.0%} of the fakes fit as well or better")
    pd.DataFrame([dict(score=x[1], b1=str(LISTS[x[2][1]]), b2=str(LISTS[x[2][2]]), old_exit=nm(x[2][3]), old_filter=mk(x[2][4]), old_n=x[2][5], old_l=x[2][6], old_window=x[2][7], old_pts=x[2][8], day16=x[2][9], corr=x[2][10], new_exit=nm(x[3]), new_filter=mk(x[4]), new_n=x[5], new_l=x[6], new_ratio=x[7], e_old=x[2][3], m_old=x[2][4], e_new=x[3], m_new=x[4], l1=x[2][1], l2=x[2][2]) for x in fin[0]]).to_csv(os.path.join(H, "big_best.csv"), index=False)
    print("total", round(time.time() - t0), "s"); open(os.path.join(H, "big_search.md"), "w").write("\n".join(OUT) + "\n")
