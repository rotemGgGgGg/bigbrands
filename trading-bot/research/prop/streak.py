"""Streak plan (user idea, 06.12.2026): forget edge - build on the odds of a SHORT winning streak.
One trade a day, a small target and a far stop (one loss can burn the account - fine, it costs only the $81).
P(win) per trade with no edge ~ stop / (stop + target); you need N wins in a row to reach a payout.
Simulated on real NQ 2023-26 paths with ZERO-edge entries (09:31 NY, coin-flip side, 20 seeds), Lucid Pro 25K:
eval = one trade 20 MNQ +31.25 / -25; funded = one trade a day, target T$ / stop S$ (1 NQ = $20 a point), DLL off
(+$14 on the fee), payout after N winning days if the cycle made >= $250 (consistency 40% holds with equal days).
Payout rules - 'buffer' is the REAL one (Lucid support, 06.12.2026: buffer $26,100, min request $500, first <= $1,000,
later <= $1,500, $250 cycle profit, 40% consistency); 'no buffer' kept for comparison: 'no buffer' (withdraw the profit, min $250) and
'buffer' ($1,100 must stay, min request $500). The account keeps trading after each payout until it dies (max 250 days).
    python prop\\streak.py     (~5-10 min)  -> prop\\streak_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from lucid import RULES, funded
from policy import one, T0

PLANS = [(t, s) for t in (50, 75, 100, 150) for s in (500, 800, 1000)]


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(len(S)) if yr[i] >= 2023]
    starts = [i for i in idx if i + 250 < len(S)][::2] or idx[:-10:2]
    rng = np.random.default_rng(0); pe = np.mean([one(S[i], T0, int(rng.choice([-1, 1])), 31.25, 25)[0] > 0 for i in idx for _ in range(3)])
    L_ = [f"Streak plan - NQ 2023-26, zero-edge entries, one trade a day. One-trade eval passes {pe:.0%}.", "",
          f"{'target / stop ($, 1 NQ = $20/pt)':34} {'P(win) per trade':>16} {'rule':>10} {'N days':>6} | {'P(1st payout)':>13} {'avg paid':>9} {'$ back per $95':>15}"]
    for (T, Sd), rule, N in itertools.product(PLANS, ("buffer", "no buffer"), (3, 4, 5)):
        R = dict(RULES, dll=1e9, fee=RULES["fee"] + 14, min_days=N, min_cycle=250.0, horizon=250,
                 buffer={"user": 350.0, "no buffer": 0.0, "buffer": 1100.0}[rule], min_req={"user": 250.0, "no buffer": 250.0, "buffer": 500.0}[rule],
                 first_cap={"user": 1000.0, "no buffer": 1e9, "buffer": 1000.0}[rule])
        tp, sl = T / 20.0, Sd / 20.0; pw, pay, paid = [], [], []
        for seed in range(20):
            r2 = np.random.default_rng(seed + 1); days = [[] for _ in S]
            for i in idx:
                pts, w, _ = one(S[i], T0, int(r2.choice([-1, 1])), tp, sl); days[i] = [(pts * 20.0, w * 20.0)]; pw.append(pts > 0)
            g = [funded(days, i, R) for i in starts]; pay.append(np.mean([x[1] > 0 for x in g])); paid.append(np.mean([x[0] for x in g]))
        ev = pe * np.mean(paid) - R["fee"]
        L_.append(f"+${T:<4} / -${Sd:<5} (1 loss = {Sd / T:4.1f} wins)     {np.mean(pw):16.1%} {rule:>10} {N:6d} | {np.mean(pay):13.0%} {np.mean(paid):9.0f} {ev:+15.0f}")
    L_ += ["", "P(1st payout) = the share of funded accounts that reach a payout; $ back = P(eval) x average paid - fee ($81 + $14 DLL off)."]
    open(os.path.join(H, "streak_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
