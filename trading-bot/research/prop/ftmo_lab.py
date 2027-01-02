"""FTMO LAB (round 76; rules and gate in RESULTS.md, written first).  python prop/ftmo_lab.py <nq.pkl>   (~1 min)
<nq.pkl> = minute DataFrame o h l c indexed by New York time, built from the HistData NSXUSD zips."""
import os, sys, numpy as np, pandas as pd
from itertools import combinations
from numba import njit, prange
H = os.path.dirname(os.path.abspath(__file__)); OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
FOMC = set("""2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16 2016-01-27 2016-03-16 2016-04-27
2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01
2017-12-13 2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01
2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11 2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15
2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18
2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28""".split())


def sessions(f):
    """-> list of sessions 18:00..17:00, minute 0 = 18:00; gaps filled with the last close"""
    d = pd.read_pickle(f); sh = d.index + pd.Timedelta(hours=6); day = sh.normalize(); mi = (sh.hour * 60 + sh.minute).values
    a = d[["o", "h", "l", "c"]].values; out = []; b = np.r_[0, np.flatnonzero(np.diff(day.values).astype("int64")) + 1, len(d)]
    for x, y in zip(b[:-1], b[1:]):
        m = mi[x:y]; rth = ((m >= 930) & (m < 1320)).sum()
        if rth < 370: continue                                             # half days and holes
        o, h, l, c = (np.full(1380, np.nan) for _ in range(4)); k = m < 1380; m2 = m[k]
        o[m2], h[m2], l[m2], c[m2] = a[x:y][k].T; c = pd.Series(c).ffill().bfill().values
        for z in (o, h, l): q = np.isnan(z); z[q] = c[q]
        out.append(dict(d=day[x], o=o, h=h, l=l, c=c))
    return out


def legs(S, NBSTOP=(.002, .003, .004)):
    """-> {leg: list of (day index, side, entry minute, exit minute, stop fraction, target fraction)}"""
    L = {f"NB{int(1e4 * s)}": [] for s in NBSTOP}; L.update({k: [] for k in ("RDM50", "RDM100", "RDM10", "R31_50", "R31_100", "LATE")})
    hist = []; onr = []; tr = []
    for i, s in enumerate(S):
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; f = s["d"].strftime("%Y-%m-%d") in FOMC; p = S[i - 1] if i else None
        ok = i > 20 and (s["d"] - p["d"]).days <= 4
        if ok and not f:
            pc = p["c"][1319]; op = o[930]; ys, ts = np.sign(pc - p["o"][930]), np.sign(c[944] - o[900])
            if ys * ts < 0:
                L["RDM50"].append((i, ts, 945, 1315, .005, 9.)); L["RDM100"].append((i, ts, 945, 1315, .01, 9.))
                st = .15 * np.mean(tr[-14:]); L["RDM10"].append((i, ts, 945, 1315, st, 10 * st))
            q = onr[-1] if 0 else (h[:930].max() - l[:930].min()) / np.mean(onr[-20:]); sd = -np.sign(op - o[0])
            if q > 1.5 and sd: L["R31_50"].append((i, sd, 930, 1080, .005, 9.)); L["R31_100"].append((i, sd, 930, 1080, .01, 9.))
            r1 = np.sign(c[959] / pc - 1)
            if r1: L["LATE"].append((i, r1, 1290, 1315, .003, 9.))
            sig = np.mean(hist[-14:], axis=0); up = max(op, pc) * (1 + sig); lo = min(op, pc) * (1 - sig)
            tp = (h[930:1320] + l[930:1320] + c[930:1320]) / 3; vw = np.cumsum(tp) / np.arange(1, 391); pos = 0
            for mk in range(960, 1291, 30):
                t = mk - 931; px = c[mk - 1]
                if pos and ((px < up[t]) if pos == 1 else (px > lo[t])):
                    for z in NBSTOP: L[f"NB{int(1e4 * z)}"].append((i, pos, t0, mk, z, 9.))
                    pos = 0
                if not pos:
                    sd = 1 if px > up[t] and px > vw[t] else -1 if px < lo[t] and px < vw[t] else 0
                    if sd: pos, t0 = sd, mk
            if pos:
                for z in NBSTOP: L[f"NB{int(1e4 * z)}"].append((i, pos, t0, 1315, z, 9.))
        hist.append(np.abs(c[930:1320] / o[930] - 1)); onr.append(h[:930].max() - l[:930].min())
        tr.append((max(h.max(), p["c"][-1] if p else 0) - min(l.min(), p["c"][-1] if p else 9e9)) / c[-1])
    return L


@njit(cache=True)
def walk(O, Hi, Lo, T, side, cost, slip):
    """-> R after cost, best R, worst R, entry, exit minute. Stop first when both touch in one bar; gaps fill at the open."""
    n = len(T); R = np.zeros((n, 5))
    for j in range(n):
        i, a, b = int(T[j, 0]), int(T[j, 2]), int(T[j, 3]); sd, st, tg = side[j], T[j, 4], T[j, 5]; e = O[i, a]; x = 0.; mf = ma = 0.; done = False; m = b
        for m in range(a, b):
            op, hi, lo = (O[i, m] / e - 1) * sd, (Hi[i, m] / e - 1) * sd, (Lo[i, m] / e - 1) * sd
            if sd < 0: hi, lo = lo, hi
            if lo <= -st: x = min(op, -st) - slip; ma = min(ma, x); done = True; break
            ma = min(ma, lo); mf = max(mf, hi)
            if hi >= tg: x = tg; done = True; break
        if not done: x = (O[i, b] / e - 1) * sd; m = b
        R[j, 0] = (x - cost) / st; R[j, 1] = (mf - cost) / st; R[j, 2] = (ma - cost) / st; R[j, 3] = a; R[j, 4] = m
    return R


@njit(cache=True)
def year(R, ptr, s0, re, rf, dstop, q, seed, D, rules, det):
    """one 252-day year from day s0. R rows per day ordered by entry. rules = fee, t1, t2, daily, maxloss, minday, paydays, split, refund, trail, best"""
    fee, t1, t2, dl, ml, md, pdays, split, refund, trail, bestf = rules[:11]
    beste = rules[11] if len(rules) > 11 and rules[11] > 0 else bestf           # best-day share: test / funded
    np.random.seed(seed); cash = -fee; low = cash; buys = 1; pays = 0; firstday = -1; ph = 0; bal = 0.; fl = -ml; nd = 0; cyc = 0; rf_left = refund; top = 0.; bday = 0.
    for d in range(s0, s0 + D):
        best = beste if ph < 2 else bestf; start = bal; dead = False; tr = ptr[d + 1] > ptr[d]; rk = re if ph < 2 else rf; tg = t1 if ph == 0 else t2; real = 0.
        j0, j1 = ptr[d], ptr[d + 1]; m = j1 - j0; sz = np.zeros(m); op = np.zeros(m); bank = False
        for k in range(m + 1):                                               # k = next entry; first close what has ended by then
            now = R[j0 + k, 3] if k < m else 1e9
            while True:
                x = -1
                for z in range(k):
                    if op[z] and R[j0 + z, 4] <= now and (x < 0 or R[j0 + z, 4] < R[j0 + x, 4]): x = z
                if x < 0: break
                others = 0.
                for z in range(k):
                    if op[z] and z != x: others += sz[z] * 1.05
                if ph < 2 and nd + 1 >= md and best == 0 and bal + sz[x] * R[j0 + x, 1] - others >= tg + .05: bal = tg + .05; bank = True; break
                bal += sz[x] * R[j0 + x, 0]; real += sz[x] * R[j0 + x, 0]; op[x] = 0
                if bal <= max(fl, start - dl): dead = True; break
            if bank or dead or k == m: break
            if real <= -dstop: continue
            risk = 0.
            for z in range(k):
                if op[z]: risk += sz[z] * 1.05
            r = min(rk, .95 * (bal - risk - max(fl, start - dl)))            # open risk + this one always fits the room
            if r < .2 * rk: continue
            sz[k] = r; op[k] = 1
        nd += tr; cyc += 1
        if trail: top = max(top, bal); fl = min(top - ml, 0.) if trail == 1 else max(fl, top - ml)
        bday = max(bday, bal - start)
        if not dead and bal - fl < .25 * rk: dead = True                       # no room left to trade = lost, buy the next one
        if dead:
            if d < s0 + D - 1: cash -= fee; buys += 1; low = min(low, cash)
            ph = 0; bal = 0.; fl = -ml; nd = 0; cyc = 0; rf_left = refund; top = 0.; bday = 0.; continue
        if ph < 2:
            if bal >= tg and nd >= md and (best == 0 or bday <= best * bal):
                ph = 2 if (ph == 1 or t2 == 0) else 1; bal = 0.; fl = -ml; nd = 0; cyc = 0; top = 0.; bday = 0.
        elif cyc >= pdays and bal >= .1 and (best == 0 or bday <= best * bal):
            if np.random.random() < q:
                if d < s0 + D - 1: cash -= fee; buys += 1; low = min(low, cash)
                ph = 0; nd = 0; rf_left = refund
            else:
                cash += bal * 1000 * split + fee * rf_left; rf_left = 0; pays += 1
                if firstday < 0: firstday = d - s0 + 1
            bal = 0.; fl = -ml; cyc = 0; top = 0.; bday = 0.
    det[0], det[1], det[2], det[3], det[4], det[5] = cash, -low, buys, pays, firstday, ph


@njit(parallel=True, cache=True)
def many(R, ptr, starts, re, rf, dstop, q, D, rules):
    out = np.zeros((len(starts), 6))
    for k in prange(len(starts)): year(R, ptr, starts[k], re, rf, dstop, q, 1000 + k, D, rules, out[k])
    return out


FTMO2 = np.array([626, 10, 5, 5, 10, 4, 10, .8, 1, 0, 0.])
FTMO1 = np.array([579, 10, 0, 3, 10, 1, 10, .9, 0, 1, .5])


def book(T, sides, W, n, cost, slip, late=0):
    """legs of one book -> rows ordered by day and entry minute, pointers per day"""
    R = np.vstack([walk(*W, T[k] + np.array([0, 0, late, late * (k[0] == 'N'), 0, 0]), sides[k], cost, slip) for k in T]); i = np.concatenate([T[k][:, 0] for k in T]).astype(int)
    o = np.lexsort((R[:, 3], i)); return R[o], np.searchsorted(i[o], np.arange(n + 1))


def desc(z): return f"win {100 * np.mean(z[:, 0] > 0):3.0f}% | median {np.median(z[:, 0]):+7,.0f} | mean {z[:, 0].mean():+7,.0f} | p10 {np.percentile(z[:, 0], 10):+7,.0f} p90 {np.percentile(z[:, 0], 90):+7,.0f} | tests {z[:, 2].mean():4.1f} | payouts {z[:, 3].mean():4.1f} | money in: median {np.median(z[:, 1]):5,.0f} p90 {np.percentile(z[:, 1], 90):5,.0f}"


if __name__ == "__main__":
    S = sessions(sys.argv[1]); n = len(S); yr = np.array([s["d"].year for s in S]); W = tuple(np.array([s[k] for s in S]) for k in "ohl")
    L = {k: np.array(v, float) for k, v in legs(S).items()}; C, SL = 1e-4, .5e-4
    say(f"{n} sessions {S[0]['d'].date()} .. {S[-1]['d'].date()}\nLEGS (R after cost: n, win, avg, t | avg 2015-20 | avg 2021-26)")
    for k, T in L.items():
        r = walk(*W, T, T[:, 1], C, SL)[:, 0]; y = yr[T[:, 0].astype(int)]
        say(f"  {k:8} {len(r):5d} | {100 * np.mean(r > 0):3.0f}% | {r.mean():+.3f} | t {r.mean() / r.std() * len(r) ** .5:+.2f} | {r[y <= 2020].mean():+.3f} | {r[y > 2020].mean():+.3f}")
    D = 252; A = np.array([i for i in range(21, n - D) if yr[i] <= 2019 and yr[i + D] <= 2020]); B = np.array([i for i in range(21, n - D) if yr[i] >= 2021])
    fam = {"NB": ["NB20", "NB30", "NB40"], "RDM": ["RDM50", "RDM100", "RDM10"], "R31": ["R31_50", "R31_100"], "LATE": ["LATE"]}
    books = []
    for m in range(1, 4):
        for fs in combinations(fam, m):
            b = [[]]
            for f in fs: b = [x + [v] for x in b for v in fam[f]]
            books += b
    P = [(re, rf, ds) for re in (.5, .75, 1, 1.5, 2) for rf in (.25, .5, .75, 1, 1.5, 2) for ds in (2., 99.)]
    for nm, rules in (("FTMO 2-Step", FTMO2), ("FTMO 1-Step", FTMO1)):
        res = []
        for b in books:
            R, ptr = book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, C, SL)
            for p in P:
                z = many(R, ptr, A[::3], *p, 0., D, rules); res.append((np.mean(z[:, 0] > 0), np.median(z[:, 0]), z[:, 2].mean(), b, p))
        say(f"\n===== {nm}: {len(res)} settings, chosen on starts 2015-19 =====")
        g = sorted([r for r in res if r[2] <= 4], key=lambda r: (-round(r[0], 2), -r[1]))
        for rank, (u, md, by, b, p) in enumerate(g[:5]):
            R, ptr = book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, C, SL); f = lambda q=0., st=B, RR=(R, ptr): many(*RR, st, *p, q, D, rules)
            say(f"\n#{rank + 1} {'+'.join(b)} | test risk {p[0]}% funded {p[1]}% day stop {p[2]}\n   2015-20 {desc(f(st=A))}\n   2021-26 {desc(f())}")
            if rank: continue
            z = f(); x2 = f(RR=book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, 2 * C, 2 * SL)); rng = np.random.default_rng(7)
            say(f"   double cost {desc(x2)}")
            say(f"   one minute late {desc(f(RR=book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, C, SL, 1)))}")
            for q in (.1, .25, .5): say(f"   refused {q:.0%}: {desc(f(q))}")
            cn = np.array([[f(RR=book({k: L[k] for k in b}, {k: rng.choice([-1., 1.], len(L[k])) for k in b}, W, n, C, SL))[:, i].mean() for i in (0, 2)] for _ in range(40)])
            say(f"   coin twins: mean {cn[:, 0].mean():+,.0f} | 95th {np.percentile(cn[:, 0], 95):+,.0f} | tests {cn[:, 1].mean():.1f}")
            say("   by start year: " + " | ".join(f"{y} {100 * np.mean(z[yr[B] == y, 0] > 0):.0f}% {np.median(z[yr[B] == y, 0]):+,.0f}" for y in range(2021, 2026)))
            fd = z[z[:, 4] > 0, 4]; say(f"   first payout: {100 * len(fd) / len(z):.0f}% get one, median after {np.median(fd):.0f} trading days")
            T = dict(F1=z[:, 0].mean() > np.percentile(cn[:, 0], 95), F2=np.mean(z[:, 0] > 0) >= .6, F3=np.median(x2[:, 0]) > 0, F4=f(.25)[:, 0].mean() > 0); say(f"   GATE {T} -> {'PASS' if all(T.values()) else 'FAIL'}")
        allb = []
        for u, md, by, b, p in g[:200]:
            R, ptr = book({k: L[k] for k in b}, {k: L[k][:, 1] for k in b}, W, n, C, SL); z = many(R, ptr, B[::3], *p, 0., D, rules); allb.append((np.mean(z[:, 0] > 0), np.median(z[:, 0])))
        allb = np.array(allb); say(f"\nneighbours: the best 200 settings of 2015-20, judged 2021-26: median win {100 * np.median(allb[:, 0]):.0f}%, median of medians {np.median(allb[:, 1]):+,.0f}, share with median > 0 {100 * np.mean(allb[:, 1] > 0):.0f}%")
    open(os.path.join(H, "ftmo_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
