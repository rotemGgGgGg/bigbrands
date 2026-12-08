"""NB PROP 3 - round 65: the noise band on Lucid Flex (hard 40) passed year-by-year (7/8 above coin) and the stop / cost
plateau. Before it goes to a bot, two last checks. Fixed BEFORE the run:
A. EXECUTION LAG: entries / exits at the open of the minute 1 (the base) / 2 / 5 after each 30-min check (a slow bot or
   a missed fill) -> Flex 1 MNQ net (start 2020-22 | 2023-24 | 2025) vs 20 coin twins' 95th. Pass = lag 5 still 2/3.
B. THE REAL PLAN: ONE Flex account at a time, 1 MNQ, hard 40, cost 1.0. Buy on the first day of 2018; when it is blown,
   or done (5 payouts) or out of its 250 funded days, buy the next one the next day. Per calendar year: accounts bought,
   $ spent, $ paid (90 % split), net. Same plan with 20 coin twins (net 2018-26: mean / 95th).
   Pass = plan net 2018-26 > coin 95th AND at most 2 losing calendar years.
    python prop\\nb_prop3.py     (~15-30 min) -> prop\\nb_prop3_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, nb_prop as NP, nb_prop2 as N2
J, O930, FLAT, P = NP.J, NP.O930, NP.FLAT, NP.P
OUT = NP.OUT; say = NP.say


def nb_lag(d, s, hard, lag, cost, rng=None):
    """nb_prop.nb_trades with fills at the open of minute t + lag"""
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + P["k"] * d["sig"]); lo = d["lb_"] * (1 - P["k"] * d["sig"])
    hi, lw = s["h"][O930:], s["l"][O930:]; out = []; pos = 0; e = 0.0; t0 = 0; sr = 0; last = len(o) - 1
    def close(tx, px):
        w = (lw[t0:tx + 1].min() - e) if pos == 1 else (e - hi[t0:tx + 1].max())
        out.append((-hard - cost, -hard) if w <= -hard else ((px - e) * pos - cost, min(w, 0)))
    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1; px = c[t]; tf = min(t + lag, last); nxt = o[tf]
        if pos:
            if (px < up[t]) if sr == 1 else (px > lo[t]): close(tf, nxt); pos = 0
        if pos == 0:
            sd = 1 if px > up[t] else -1 if px < lo[t] else 0
            if sd and ((px <= vw[t]) if sd == 1 else (px >= vw[t])): sd = 0
            if sd: sr = sd; pos = sd if rng is None else (1 if rng.random() < 0.5 else -1); e = nxt; t0 = tf
    if pos: close(FLAT - O930 - 1, c[FLAT - O930 - 1])
    return out


def plan(days, first, A, ACC, EVD=250):
    """one account at a time from day `first`; -> list of (buy day, paid)"""
    res = []; i = first; N = len(days)
    while i < N:
        bal = peak = 0.0; floor = -A.MLL; prof = []; f0 = None; j = i
        while j < min(N, i + EVD):                                         # evaluation
            d = 0.0; dead = False
            for pnl, w in days[j]:
                if bal + d + w <= floor: dead = True; break
                d += pnl
            if dead: break
            bal += d; prof.append(d); peak = max(peak, bal); floor = min(peak - A.MLL, A.LOCK)
            if bal <= floor: break
            j += 1
            if bal >= 1250 and (ACC["eval_cons"] is None or max(prof) <= ACC["eval_cons"] * bal): f0 = j; break
        if f0 is None: res.append((i, 0.0)); i = j + 1; continue
        bal = peak = 0.0; floor = -A.MLL; paid = 0.0; npay = 0; cyc = []; k = f0                    # funded (Flex rules)
        while k < min(N, f0 + A.HZ):
            d = 0.0; dead = False
            for pnl, w in days[k]:
                if bal + d + w <= floor: dead = True; break
                d += pnl
            if dead: break
            bal += d
            if days[k]: cyc.append(d)
            peak = max(peak, bal); floor = min(peak - A.MLL, A.LOCK); k += 1
            if bal <= floor: break
            if sum(x >= ACC["green"] for x in cyc) >= ACC["min_days"] and bal > 0:
                req = min(0.5 * bal, ACC["cap1"])
                if req >= ACC["min_req"]:
                    paid += req * A.SPLIT; bal -= req; npay += 1; cyc = []
                    if npay >= ACC["maxpay"]: break
        res.append((i, paid)); i = k + 1
    return res


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = dfr_zones.load(); D = NI.prep(S); idx = {s["d"]: i for i, s in enumerate(S)}; N = len(S); yr = np.array([s["d"].year for s in S])
    FX = A.ACC["Flex"]; PER = ((2020, 2022), (2023, 2024), (2025, 2025))
    say(f"NB PROP 3 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | noise band, Lucid Flex, hard 40\n")
    say("A. EXECUTION LAG - Flex 1 MNQ, cost 1.0 (net | coin 95th)")
    for lag in (1, 2, 5):
        T = {idx[d["d"]]: nb_lag(d, S[idx[d["d"]]], 40, lag, 1.0) for d in D if d["d"] in idx}
        rng = np.random.default_rng(20 + lag)
        C = [{idx[d["d"]]: nb_lag(d, S[idx[d["d"]]], 40, lag, 1.0, rng) for d in D if d["d"] in idx} for _ in range(20)]
        days = N2.book(T, N, 1); coins = [N2.book(c, N, 1) for c in C]; beat = 0; row = []
        for y0, y1 in PER:
            r1, cm, c95 = N2.vs_coin(PB, FX, days, coins, [i for i in range(N) if y0 <= yr[i] <= y1]); beat += r1["net"] > c95 + 1
            row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f} ({c95:+4.0f})")
        say(f"  lag {lag} min  " + " | ".join(row) + f" | beats 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
        if lag == 1: T1, C1 = T, C
    say("\nB. THE REAL PLAN - one Flex account at a time from 2018, 1 MNQ (price $%.0f each)" % FX["price"])
    first = int(np.argmax(yr >= 2018)); days = N2.book(T1, N, 1); R = plan(days, first, A, FX); lose = 0; tot = 0.0
    for y in range(2018, int(yr[-1]) + 1):
        b = [p for i, p in R if yr[i] == y]
        if not b: continue
        net = sum(b) - FX["price"] * len(b); tot += net; lose += net < 0
        say(f"  {y}: bought {len(b):3d} | spent ${FX['price'] * len(b):6.0f} | paid ${sum(b):6.0f} | net ${net:+6.0f} | paying accounts {sum(p > 0 for p in b)}")
    cn = []
    for c in C1:
        Rc = plan(N2.book(c, N, 1), first, A, FX); cn.append(sum(p for _, p in Rc) - FX["price"] * len(Rc))
    cn = np.array(cn); ok = tot > np.percentile(cn, 95) and lose <= 2
    say(f"  TOTAL 2018-26 net ${tot:+.0f} | losing years {lose} | coin plan net mean ${cn.mean():+.0f} / 95th ${np.percentile(cn, 95):+.0f} -> {'PASS' if ok else 'FAIL'}")
    open(os.path.join(H, "nb_prop3_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
