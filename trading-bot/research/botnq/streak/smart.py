"""The best size in EVERY state of the account, by dynamic programming: evaluation -> funded -> withdrawals (when and how much), at most TWO $300 accounts, 24 months. MFFU Rapid 150K rules.
The plan is computed on one set of trading days and then played, with the exact account rules (factory.day, 50 % rule), on random years of real weeks and on every real start week.
Eliav's bar: about $3,800 a month, one or two accounts.      python smart.py -> smart.txt, smart.pkl"""
import sys, time, pickle, numpy as np, pandas as pd, more as M, speed as S, factory as FA; from multiprocessing import Pool; from scipy.sparse import csr_matrix as csr, vstack as stack
R = dict(FA.FIRM["MFFU Rapid 150K"], price=300); PR = 300.; TG, ML, BUF = 9000., 4500., 4600.; G = 250.; TOP = 30000.; ACT = np.array([1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 18, 22, 27, 33, 40])
STR = {"B 09:00-10:05 to 13:00, 1 add": (((540, 605, 175),), (10, 250, 1, 20)), "B 08:45-10:05 to 12:00, 1 add": (((525, 605, 115),), (10, 250, 1, 20)), "B 08:45-10:05 to 14:30, 1 add": (((525, 605, 265),), (10, 250, 1, 20)), "B target 15, stop 200, 2 adds of 10": (((540, 605, 175),), (15, 200, 2, 10)), "B original, stop 300, 2 adds": (((540, 605, 175),), (10, 300, 2, 20)), "B no adds, stop 300": (((540, 605, 175),), (10, 300, 0, 0)), "1,242 trades, candle exit": None}; WK = {}
def weeks(n):                                                                               # -> weeks [[(weekday, trades)]], has a loser, Monday, legs
    if n in WK: return WK[n]
    if STR[n]: S.SETS[n] = (*STR[n], {}); V, l = S.weeks("raw", n); legs = STR[n][1][2] + 1
    else:
        import scenarios as SC
        X = SC.load()["like the last 3 years"]; A = {q: [] for q in pd.date_range("2023-10-23", X.day.max(), freq="7D")}; legs = 1
        for q, r in X.groupby("day"): A[q - pd.Timedelta(days=q.weekday())].append((q.weekday(), [(x, max(y, -x), x if x > 0 else 0.) for x, y in zip(r.v, r.a)]))
        V = list(A.values()); l = np.array([any(t[0] < -40 for _, r in w for t in r) for w in V])
    WK[n] = V, np.asarray(l), pd.date_range("2023-10-23", periods=len(V), freq="7D"), legs; return WK[n]
def dist(n, which):                                                                         # day outcomes: total points, deepest point below the day's start, highest point
    V, l, mon, _ = weeks(n); o = []
    for w, bad, m in zip(V, l, mon):
        if which.startswith("first") and m >= M.MID: continue
        for _, tr in w:
            c = low = top = 0.
            for p, dd, up in tr: low = max(low, dd - c); top = max(top, c + max(p, 0)); c += p
            o.append((round(c), round(low / 5) * 5, round(top), 2. if bad and which.endswith("x2") else 1.))
    U = pd.DataFrame(o, columns=list("clup")).groupby(["c", "l", "u"]).p.sum().reset_index(); return U.c.values.astype(float), U.l.values.astype(float), U.u.values.astype(float), (U.p / U.p.sum()).values, len(o) / (len([1 for m in mon if not (which.startswith("first") and m >= M.MID)]) * 7 / 30.44)
def solve(n, which, disc, cap=4750, pen=0., months=24):                                   # disc: how much a month of waiting costs; cap: most money left inside the account; pen: dislike of burning both
    c, lo, up, p, pm = dist(n, which); legs = weeks(n)[3]; H = int(round(pm * months)); d = np.exp(-disc / pm); K = len(c)
    B = np.arange(-ML, TG + G, G); F = np.arange(-ML, G, G); L = np.arange(0, TOP + G, G); nB, nF = len(B), len(F)
    def grid(stage):
        mx = (R["ecap"] if stage == "e" else R["fcap"]) // legs; A = ACT[ACT <= mx]; b, f = (np.meshgrid(B, F, indexing="ij") if stage != "l" else (L, np.full(len(L), 100.))); b, f = b.ravel()[:, None, None], f.ravel()[:, None, None]; u = 2. * A[None, :, None]; nb = b + u * c; dead = (b - u * lo <= f) | (nb <= f) | (b <= f)
        hi = nb if stage == "e" else np.maximum(b + u * up, nb); nf = np.maximum(f, np.minimum(0. if stage == "e" else 100., hi - ML)); return A, nb, nf, dead
    def lin(x, x0, m): q = np.clip((x - x0) / G, 0, m - 1.0001); i = q.astype(np.int64); return i, q - i
    def mat(s):                                                                             # sparse step per action: chance to burn, chance to pass, and where the balance goes
        A, nb, nf, dead = grid(s); ns = len(nb); out = []; nf = np.broadcast_to(nf, nb.shape); dead = np.broadcast_to(dead, nb.shape)
        for k in range(len(A)):
            x, y, dd = nb[:, k], nf[:, k], dead[:, k]; w = np.where(dd, 0., p[None, :]); r = np.repeat(np.arange(ns)[:, None], K, 1); pd_ = (p[None] * dd).sum(1); go = ~dd; ps_ = np.zeros(ns); lock = None
            if s == "e": g = go & (x >= TG); ps_ = (w * g).sum(1); go = go & ~g
            if s == "u": g = go & (y >= 99.9); q, z = lin(x[g], 0., len(L)); lock = csr((np.r_[w[g] * (1 - z), w[g] * z], (np.r_[r[g], r[g]], np.r_[q, q + 1])), (ns, len(L))); go = go & ~g
            if s == "l": q, z = lin(x[go], 0., len(L)); T = csr((np.r_[w[go] * (1 - z), w[go] * z], (np.r_[r[go], r[go]], np.r_[q, q + 1])), (ns, len(L)))
            else: q, z = lin(x[go], -ML, nB); h, e = lin(y[go], -ML, nF); W = w[go]; T = csr((np.r_[W * (1 - z) * (1 - e), W * (1 - z) * e, W * z * (1 - e), W * z * e], (np.tile(r[go], 4), np.r_[q * nF + h, q * nF + h + 1, (q + 1) * nF + h, (q + 1) * nF + h + 1])), (ns, nB * nF))
            out.append((T, pd_, ps_, lock))
        return A, stack([o[0] for o in out]).tocsr(), np.concatenate([o[1] for o in out]), np.concatenate([o[2] for o in out]), stack([o[3] for o in out]).tocsr() if s == "u" else None
    Z = {s: mat(s) for s in "eul"}
    def wd(V):                                                                              # locked funded account: take out w >= 500, keep at least the buffer; -> value, balance kept
        O = V.copy(); keep = L.copy(); k = np.flatnonzero(L >= 4599)
        base = np.where(L[k] <= cap, V[k] - .9 * L[k], -1e15); run = np.maximum.accumulate(base); arg = np.maximum.accumulate(np.where(base >= run, np.arange(len(k)), 0))
        for q in range(2, len(k)): v = run[q - 2] + .9 * L[k[q]]; (O.__setitem__(k[q], v), keep.__setitem__(k[q], L[k[arg[q - 2]]])) if v > V[k[q]] or L[k[q]] > cap else None
        return O, keep
    term = np.where(L >= BUF + 500, .9 * (L - BUF), 0.); VL = {a: term.copy() for a in (1, 2)}; VU = {a: np.zeros((nB, nF)) for a in (1, 2)}; VE = {a: np.zeros((nB, nF)) for a in (1, 2)}; z0 = int(ML / G); P = {}
    for t in range(H - 1, -1, -1):
        oE, oU = {a: VE[a][z0, 0] for a in (1, 2)}, {a: VU[a][z0, 0] for a in (1, 2)}; NW = {}
        for a in (1, 2):
            again = max(-pen, oE[2] - PR) if a == 1 else -pen; W, kp = wd(VL[a])                                              # a = which account this is; after the first one burns the second may be bought
            for s in "eul":
                A, T, pd_, ps_, lk = Z[s]; e = T @ (W if s == "l" else (VE if s == "e" else VU)[a].ravel()) + pd_ * again + ps_ * oU[a] + (lk @ W if s == "u" else 0.); e = d * e.reshape(len(A), -1); k = e.argmax(0); P[t, a, s] = A[k].astype(np.int8); NW[a, s] = e.max(0)
            P[t, a, "w"] = kp.astype(np.float32)
        for a in (1, 2): VE[a], VU[a], VL[a] = NW[a, "e"].reshape(nB, nF), NW[a, "u"].reshape(nB, nF), NW[a, "l"]
    return P, H, nF, VE[1][z0, 0] - PR, legs
def play(D, plan):                                                                          # exact rules; plan = (policy table, H, nF) or a fixed (evaluation, funded) size
    tab = isinstance(plan[0], dict); t = i = 0; a = burned = 0; N = len(D); pay = []; ps = None; bn = lambda x, x0: int(max(0, (x - x0) // G))
    while a < 2 and i < N:
        a += 1; bal = hi = best = 0.; fl = -ML; st = "e"; k = 0; dead = False
        while i < N:
            day, tr = D[i]; T = min(i, plan[1] - 1) if tab else 0
            if tab: n = int(plan[0][T, a, st][min(bn(bal, 0.), 120) if st == "l" else min(bn(bal, -ML), 54) * plan[2] + min(bn(fl, -ML), plan[2] - 1)])
            else: n = plan[0] if st == "e" else plan[1]
            b0 = bal; f = st != "e"; bal, fl, hi, dead = FA.day(R, tr, n, bal, fl, hi, ML, 100 if f else 0, f); i += 1; k += 1
            if dead: burned += 1; break
            hi = max(hi, bal); fl = max(fl, min(100 if f else 0, hi - ML))
            if st == "e":
                best = max(best, bal - b0)
                if bal >= TG and k >= 2 and best <= .5 * bal: st = "u"; bal = hi = 0.; fl = -ML; ps = day if ps is None else ps
            else:
                if fl >= 100: st = "l"
                if st == "l" and bal >= BUF + 500:
                    kp = max(BUF, float(plan[0][min(i, plan[1] - 1), a, "w"][min(int(bal // G), 120)])) if tab else BUF; kp = kp if i < N and not (len(plan) > 3 and len(pay) < plan[3]) else BUF
                    if bal - kp >= 500: pay.append((day, .9 * (bal - kp))); bal = kp
        if not dead: break
    return a, burned, ps, pay
def paths(n, which, m, seed): V, l, mon, _ = weeks(n); ix = np.arange(len(V)) if which in ("same", "x2") else np.flatnonzero(mon < M.MID if which == "train" else mon >= M.MID); p = 1. + l[ix] * (which in ("x2", "train")); r = np.random.default_rng(seed); return [[(7 * j + q, t) for j, i in enumerate(r.choice(ix, 104, p=p / p.sum())) for q, t in V[i]] for _ in range(m)]
def starts(n): V = weeks(n)[0]; return [[(7 * j + q, t) for j, x in enumerate(V[s:s + 104]) for q, t in x] for s in range(len(V) - 103)]
def sm(o): f = np.array([p[0][0] if p else 9999 for *_, p in o]) / 30.44; ps = np.array([x[2] if x[2] is not None else 9999 for x in o]) / 30.44; c = lambda x, a, b: sum(v for t, v in x[3] if a < t <= b); n12 = np.array([c(x, -1, 365) - PR * x[0] for x in o]); n24 = np.array([c(x, -1, 9999) - PR * x[0] for x in o]); y2 = np.array([c(x, 365, 9999) / 12 for x in o]); return dict(funded=np.median(ps), first=np.median(f), p3=np.mean(f <= 3), p6=np.mean(f <= 6), p9=np.mean(f <= 9), p12=np.mean(f <= 12), any=np.mean(f < 99), burn2=np.mean([x[1] == 2 for x in o]), burn1=np.mean([x[1] >= 1 for x in o]), n12=n12.mean(), n24=n24.mean(), m24=np.median(n24), hi24=np.percentile(n24, 90), n5=np.mean([sum(v for _, v in x[3][:5]) - PR * x[0] for x in o]), big=np.mean([max([v for _, v in x[3]], default=0) for x in o]), y2=y2.mean(), y2m=np.median(y2), bar=np.mean(y2 >= 3800), lose=np.mean(n24 < 0))
def job(a):
    n, tr, q, m, W = a
    if tr == "fixed": plan = q
    else: P, H, nF, *_ = solve(n, tr, *q); plan = (P, H, nF)
    return a, {w: sm([play(D, plan) for D in (starts(n) if w == "starts" else paths(n, w, m, 9))]) for w in W}
f = lambda s: f"funded mo {s['funded'] if s['funded']<99 else np.nan:4.1f} | 1st payout mo {s['first'] if s['first']<99 else np.nan:4.1f}, by 3/6/9/12: {s['p3']:3.0%} {s['p6']:3.0%} {s['p9']:3.0%} {s['p12']:3.0%} | burned 1+ {s['burn1']:3.0%} both {s['burn2']:3.0%} | net yr1 ${s['n12']:,.0f}, 24 mo mean ${s['n24']:,.0f} median ${s['m24']:,.0f}, first 5 payouts only ${s['n5']:,.0f}, losing {s['lose']:.0%} | year 2 a month mean ${s['y2']:,.0f} median ${s['y2m']:,.0f}, reaches $3,800: {s['bar']:.0%}"
if __name__ == "__main__":
    t0 = time.time(); J = [(n, "first x2", (d, c, pen), 200, ("train",)) for n in STR for d in (.03, .10, .25) for c in (4750, 7000, 10000, 15000) for pen in (0., 5000., 15000., 40000.)]
    with Pool(12) as p:
        T = p.map(job, J, 2); print(f"{len(J)} plans, {time.time()-t0:.0f}s. Chosen on weeks to Dec 2025 with losers twice as often."); K = [(n, "fixed", q, 1000, ("train", "same", "last", "x2", "starts")) for n in list(STR)[:2] for q in ((8, 5), (10, 5))]; tag = {}
        for b in (.03, .10, .20):
            for key, lab in ((lambda v: -v["p9"] - v["p12"], "fastest"), (lambda v: -v["n24"], "most money")):
                q = [(a, r["train"]) for a, r in T if r["train"]["burn2"] <= b]
                for a, _ in sorted(q, key=lambda z: key(z[1]))[:2]: tag.setdefault(a[:3], []).append(f"{lab}, both burned <= {b:.0%}")
        for n in STR: a = max((z for z in T if z[0][0] == n and z[1]["train"]["burn2"] <= .10), key=lambda z: z[1]["train"]["n24"], default=None); a and tag.setdefault(a[0][:3], []).append("most money of this strategy at 10%")
        K += [(*k, 1000, ("train", "same", "last", "x2", "starts")) for k in tag]; out = []
        for a, r in p.imap(job, K, 1): out.append((a, r)); print(f"\n{a[0]} | {'fixed %d then %d' % a[2] if a[1] == 'fixed' else 'wait cost %.2f, keep up to $%d, burn penalty $%d' % a[2]} | {'; '.join(tag.get(a[:3], []))}" + "".join(f"\n   {k:6s} {f(x)}" for k, x in r.items()), flush=True)
    pickle.dump(out, open("smart.pkl", "wb")); print(f"{time.time()-t0:.0f}s")
