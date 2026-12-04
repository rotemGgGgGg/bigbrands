"""Prop policy, round 2 - zoom in on what held (policy.py): bigger targets, several trades a day, random entries.
  1. grid around the winners (2-6 MNQ, target 30-80, stop 1-3x, 2-6 trades a day), chosen on 2023-24 (3 seeds)
  2. the top 5 re-run with 20 coin-flip seeds on 2025-26: mean and the spread across seeds (is it luck of the flips?)
  3. bankroll: buy 20 evals one after another at random 2025-26 start days -> spread of your net $ (P(net < 0))
  4. rule check: the best policy again with each assumed payout rule changed (buffer, minimum request, first cap)
    python prop\\policy2.py    (~15-30 min)  -> prop\\policy2_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import lucid
from lucid import RULES, USD, funded
from policy import one, day_list, T0
GRID = dict(mnq=(2, 4, 6), tp=(30, 40, 60, 80), L=(1, 1.5, 2, 3), per_day=(2, 3, 4, 6), stop_on_win=(False,))


def value(S, idx, starts, P, seeds, p_ev, R=None):
    out, allg = [], []
    for sd in seeds:
        days = day_list(S, idx, P, np.random.default_rng(sd))
        g = np.array([funded(days, i, R or RULES)[0] for i in starts]); out.append(p_ev * g.mean() - (R or RULES)["fee"]); allg.append(g)
    return np.array(out), np.concatenate(allg)


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(len(S)) if yr[i] >= 2023]
    st = {p: [i for i in idx if ((yr[i] <= 2024) if p == "IS" else (yr[i] >= 2025)) and i + RULES["horizon"] < len(S)][::2] for p in ("IS", "OOS")}
    rng = np.random.default_rng(0); ev_tp, ev_sl = RULES["ev_tgt"] / (RULES["ev_micros"] * USD), RULES["ev_mll"] / (RULES["ev_micros"] * USD)
    pe = {p: np.mean([one(S[i], T0, int(rng.choice([-1, 1])), ev_tp, ev_sl)[0] > 0 for i in idx if (yr[i] <= 2024) == (p == "IS") for _ in range(3)]) for p in st}
    rows = []
    for vals in itertools.product(*GRID.values()):
        P = dict(zip(GRID, vals)); v, _ = value(S, idx, st["IS"], P, (1, 2, 3), pe["IS"]); rows.append(dict(**P, is_mean=v.mean()))
    G = pd.DataFrame(rows).sort_values("is_mean", ascending=False); L_ = [f"Prop policy round 2 - {SYMBOL}, random entries, eval pass IS {pe['IS']:.0%} / OOS {pe['OOS']:.0%}", "",
        "Top 5 of 192 on 2023-24 (3 seeds), then 2025-26 with 20 seeds ($ per $81 after the $81):"]
    best = None
    for _, r in G.head(5).iterrows():
        P = {k: (r[k] if k != "stop_on_win" else bool(r[k])) for k in GRID}; P["mnq"] = int(P["mnq"]); P["per_day"] = int(P["per_day"])
        v, gall = value(S, idx, st["OOS"], P, range(10, 30), pe["OOS"])
        L_.append(f"  {P['mnq']} MNQ, target {P['tp']}, stop {P['L'] * P['tp']:.0f}, {P['per_day']}/day: 2023-24 {r.is_mean:+5.0f} | 2025-26 mean {v.mean():+5.0f}, "
                  f"seeds 10%-90%: {np.percentile(v, 10):+5.0f} .. {np.percentile(v, 90):+5.0f}, positive in {np.mean(v > 0):.0%} of seeds")
        if best is None: best = (P, gall)
    P, g = best; rb = np.random.default_rng(5); nets = []
    for _ in range(5000):
        tot = 0.0
        for _ in range(20):
            tot -= RULES["fee"]
            if rb.random() < pe["OOS"]: tot += rb.choice(g)
        nets.append(tot)
    nets = np.array(nets)
    L_ += ["", f"Bankroll - best policy, buy 20 evals ($1,620) on 2025-26: net median {np.median(nets):+.0f} $, 10%-90% {np.percentile(nets, 10):+.0f} .. {np.percentile(nets, 90):+.0f} $, "
           f"P(net < 0) {np.mean(nets < 0):.0%}, P(net < -$800) {np.mean(nets < -800):.0%}", "", "Rule check (best policy, 2025-26, 20 seeds):"]
    for lab, ch in (("as assumed", {}), ("buffer 0", dict(buffer=0.0)), ("buffer 600", dict(buffer=600.0)), ("min request 250", dict(min_req=250.0)),
                    ("first cap 500", dict(first_cap=500.0)), ("no DLL", dict(dll=1e9)), ("min 5 days", dict(min_days=5))):
        v, _ = value(S, idx, st["OOS"], P, range(10, 30), pe["OOS"], dict(RULES, **ch)); L_.append(f"  {lab:16}: {v.mean():+5.0f} $ per $81")
    open(os.path.join(H, "policy2_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
