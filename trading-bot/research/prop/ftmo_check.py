"""Round 76 check of the chosen FTMO setting: (1) a second simulator, minute by minute in $, floating loss counted;
(2) one real chronological run 2021-26; (3) block bootstrap of the judge days.  python prop/ftmo_check.py <nq.pkl>"""
import sys, numpy as np
import ftmo_lab as F
from collections import defaultdict
S = F.sessions(sys.argv[1]); n = len(S); yr = np.array([s["d"].year for s in S]); L = F.legs(S); W = tuple(np.array([s[k] for s in S]) for k in "ohl")
LEG, RE, RF, DS = ["NB20", "RDM50"], 2., .75, 2.; TR = defaultdict(list)
for k in LEG:
    for t in L[k]: TR[t[0]].append(t)
for v in TR.values(): v.sort(key=lambda t: t[2])


def replay(days, cost=1e-4, slip=.5e-4, log=None, RE=RE, RF=RF):
    FEE = 626; cash = low = -FEE; buys = 1; pays = 0; ph = 0; bal = 100000.; nd = cyc = 0; ref = True
    def new():
        nonlocal cash, low, buys, ph, bal, nd, cyc, ref
        cash -= FEE; low = min(low, cash); buys += 1; ph = 0; bal = 100000.; nd = cyc = 0; ref = True
    for di, i in enumerate(days):
        s = S[i]; start = bal; floor = max(90000., start - 5000.); T = TR.get(i, []); q = 0; pos = []; real = 0.; end = None; risk = 1000. * (RE if ph < 2 else RF)
        tgt = (110000. if ph == 0 else 105000.) + 50
        if T:
            for m in range(T[0][2], 1316):
                o, h, l = s["o"][m], s["h"][m], s["l"][m]
                for p in [p for p in pos if p[3] == m]:                       # timed exits at the open
                    g = p[1] * (o - p[0]) * p[4] - p[0] * p[4] * cost; bal += g; real += g; pos.remove(p)
                while q < len(T) and T[q][2] == m:
                    _, sd, _, x, st, _ = T[q]; q += 1
                    room = .95 * (bal - sum(1.05 * p[5] for p in pos) - floor); r = min(risk, room)
                    if real <= -DS * 1000 or r < .2 * risk: continue
                    pos.append([o, sd, o * (1 - sd * st), x, r / (o * st), r])
                for p in list(pos):                                          # stops inside the minute
                    bad = l if p[1] > 0 else h
                    if (bad - p[2]) * p[1] <= 0:
                        px = (min if p[1] > 0 else max)(o, p[2]); g = p[1] * (px - p[0]) * p[4] - p[0] * p[4] * (cost + slip); bal += g; real += g; pos.remove(p)
                worst = bal + sum(p[4] * p[1] * ((l if p[1] > 0 else h) - p[0]) - p[0] * p[4] * cost for p in pos)
                if worst <= floor or bal <= floor: end = "dead"; break
                eq = bal + sum(p[4] * p[1] * (s["c"][m] - p[0]) - p[0] * p[4] * cost for p in pos)     # target seen on the minute close
                if ph < 2 and nd + 1 >= 4 and eq >= tgt: bal = eq; pos = []; end = "target"; break
        nd += bool(T); cyc += 1
        if end == "dead" or bal - 90000 < .25 * risk:
            if log is not None: log.append((s["d"].date(), "lost", ph, cash))
            if di < len(days) - 1: new()
            continue
        if ph < 2:
            if bal >= (110000 if ph == 0 else 105000) and nd >= 4: ph += 1; bal = 100000.; nd = cyc = 0
        elif cyc >= 10 and bal >= 100100:
            pay = .8 * (bal - 100000) + (FEE if ref else 0); ref = False; cash += pay; pays += 1; bal = 100000.; cyc = 0
            if log is not None: log.append((s["d"].date(), "paid", round(pay), cash))
    return cash, -low, buys, pays


if __name__ == "__main__":
    B = [i for i in range(21, n - 252) if yr[i] >= 2021]; job = sys.argv[2] if len(sys.argv) > 2 else "a"; rng = np.random.default_rng(int(job == "c") + 5)
    if job == "a":
        z = np.array([replay(range(i, i + 252)) for i in B[::12]]); print("minute replay, real years 2021-26 :", F.desc(np.c_[z, z]))
        z = np.array([replay(range(i, i + 252), 2e-4, 1e-4) for i in B[::12]]); print("   double cost                     :", F.desc(np.c_[z, z]))
        lg = []; r = replay([i for i in range(n) if yr[i] >= 2021], log=lg); print("one run Jan 2021 - Nov 2026:", r)
        for y in range(2021, 2027):
            e = [x for x in lg if x[0].year == y]; print("  ", y, "lost", sum(x[1] == "lost" for x in e), "payouts", sum(x[1] == "paid" for x in e), "paid $", sum(x[2] for x in e if x[1] == "paid"))
    else:
        pool = np.array([i for i in range(21, n) if yr[i] >= 2021]); res = []
        RR = (1., .5) if job == "d" else (2., .75)
        for _ in range(500):
            d = np.concatenate([pool[x:x + 10] for x in rng.integers(0, len(pool) - 10, 26)])[:252]; res.append(replay(d, RE=RR[0], RF=RR[1]))
        z = np.array(res); print(f"shuffled years (10-day blocks) test {RR[0]}% funded {RR[1]}%:", F.desc(np.c_[z, z]), "| p25-p75", np.percentile(z[:, 0], [25, 75]).round(), "| total tests bought $ mean", round(626 * z[:, 2].mean()), "p90", 626 * np.percentile(z[:, 2], 90), "| no payout", np.mean(z[:, 3] == 0))
