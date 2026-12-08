"""NB TIME - how long from buying a Lucid Flex 25K to passing the evaluation and to the first payout, with the noise band
prop version (hard 40, cost 1.0 pt per NQ). Every trading day 2017-2025 is one start (one account).
Per start year and over all starts: % that pass the eval, trading days to pass (median / 25-75 %), % that reach a first
payout, trading days from buying to the first payout (median / 25-75 %), and the first payout in $.
Days are TRADING days (~21 a month). 1 MNQ and 2 MNQ.
    python prop\\nb_time.py     (~3-8 min) -> prop\\nb_time_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, nb_prop as NP, nb_prop2 as N2
OUT = NP.OUT; say = NP.say


def timing(days, i, A, ACC, EVD=250):
    """-> (eval days or None, days from buy to 1st payout or None, 1st payout $)"""
    N = len(days); bal = peak = 0.0; floor = -A.MLL; prof = []; j = i; f0 = None
    while j < min(N, i + EVD):
        d = 0.0
        for pnl, w in days[j]:
            if bal + d + w <= floor: return None, None, 0.0
            d += pnl
        bal += d; prof.append(d); peak = max(peak, bal); floor = min(peak - A.MLL, A.LOCK); j += 1
        if bal <= floor: return None, None, 0.0
        if bal >= 1250 and (ACC["eval_cons"] is None or max(prof) <= ACC["eval_cons"] * bal): f0 = j; break
    if f0 is None: return None, None, 0.0
    bal = peak = 0.0; floor = -A.MLL; cyc = []; k = f0
    while k < min(N, f0 + A.HZ):
        d = 0.0
        for pnl, w in days[k]:
            if bal + d + w <= floor: return f0 - i, None, 0.0
            d += pnl
        bal += d
        if days[k]: cyc.append(d)
        peak = max(peak, bal); floor = min(peak - A.MLL, A.LOCK); k += 1
        if bal <= floor: return f0 - i, None, 0.0
        if sum(x >= ACC["green"] for x in cyc) >= ACC["min_days"] and bal > 0:
            req = min(0.5 * bal, ACC["cap1"])
            if req >= ACC["min_req"]: return f0 - i, k - i, req * A.SPLIT
    return f0 - i, None, 0.0


def row(lbl, R):
    if not R: return
    ev = np.array([r[0] for r in R if r[0] is not None]); py = np.array([r[1] for r in R if r[1] is not None]); amt = [r[2] for r in R if r[1] is not None]
    q = lambda a: f"{np.median(a):4.0f} ({np.percentile(a, 25):3.0f}-{np.percentile(a, 75):3.0f})" if len(a) else "   -        "
    say(f"  {lbl:9} starts {len(R):4d} | pass eval {100 * len(ev) / len(R):3.0f}% in {q(ev)} days | first payout {100 * len(py) / len(R):3.0f}% "
        f"after {q(py)} days | 1st payout ${np.mean(amt) if amt else 0:4.0f}")


if __name__ == "__main__":
    import dfr_zones, accounts as A
    S = dfr_zones.load(); D = NI.prep(S); idx = {s["d"]: i for i, s in enumerate(S)}; N = len(S); yr = np.array([s["d"].year for s in S])
    T = N2.trades(S, D, idx, 40, 1.0); FX = A.ACC["Flex"]
    say("NB TIME - Lucid Flex 25K, noise band hard 40 | median (25-75 %) in TRADING days (~21 a month)\n")
    for mnq in (1, 2):
        days = N2.book(T, N, mnq); say(f"{mnq} MNQ")
        allR = []
        for y in range(2017, 2026):
            R = [timing(days, i, A, FX) for i in range(N) if yr[i] == y]; allR += R; row(str(y), R)
        row("2017-25", allR); say("")
    open(os.path.join(H, "nb_time_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
