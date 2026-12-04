"""Prop policy - the edge from the RULES, not from the market. Entries here are random (zero edge on purpose): every trade
starts at a fixed New York minute with a coin-flip side, on real NQ 2023-26 paths. What changes is only HOW you trade
the Lucid Pro 25K: MNQ size, target, stop (one loss = L wins), trades per day, and whether you stop for the day after a
win. Which policy gets the most $ out per $81 when there is no edge at all? Chosen on 2023-24, judged on 2025-26,
averaged over 3 coin-flip seeds. Eval = one trade, 20 MNQ, +31.25 / -25 pts (the user's plan), measured on the same paths.
    python prop\\policy.py     (~10-20 min)  -> prop\\policy_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from lucid import RULES, USD, funded
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
T0, TEND, HOLD, COST = J(9, 31), J(15, 30), 60, 0.5
GRID = dict(mnq=(2, 4, 6, 10), tp=(10, 20, 40), L=(1, 2, 3), per_day=(1, 2, 3), stop_on_win=(True, False))


def one(s, k, side, tp, sl):
    """trade from minute k -> (pts after cost, worst open pts, exit minute)"""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k - 1]; b = min(k + HOLD, TEND + HOLD, 1379); worst = 0.0
    for m in range(k, b):
        adv = (e - l[m]) if side == 1 else (h[m] - e); fav = (h[m] - e) if side == 1 else (e - l[m]); worst = max(worst, min(adv, sl))
        if adv >= sl: return -sl - COST, -sl, m
        if fav >= tp: return tp - COST, -worst, m
    return (c[b - 1] - e) * side - COST, -worst, b


def day_list(S, idx, P, rng):
    days = [[] for _ in S]
    for i in idx:
        s = S[i]; k = T0; out = []
        for _ in range(P["per_day"]):
            if k >= TEND: break
            pts, w, k = one(s, k, int(rng.choice([-1, 1])), P["tp"], P["L"] * P["tp"]); k += 1
            out.append((pts * P["mnq"] * USD, w * P["mnq"] * USD))
            if P["stop_on_win"] and pts > 0: break
        days[i] = out
    return days


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(len(S)) if yr[i] >= 2023]
    starts = {p: [i for i in idx if ((yr[i] <= 2024) if p == "2023-24" else (yr[i] >= 2025)) and i + RULES["horizon"] < len(S)][::2] for p in ("2023-24", "2025-26")}
    ev_tp, ev_sl = RULES["ev_tgt"] / (RULES["ev_micros"] * USD), RULES["ev_mll"] / (RULES["ev_micros"] * USD); rng = np.random.default_rng(0)
    p_eval = {p: np.mean([one(S[i], T0, int(rng.choice([-1, 1])), ev_tp, ev_sl)[0] > 0 for i in idx if ((yr[i] <= 2024) == (p == "2023-24")) for _ in range(3)])
              for p in starts}
    rows = []
    for vals in itertools.product(*GRID.values()):
        P = dict(zip(GRID, vals)); res = {p: [] for p in starts}
        for seed in range(3):
            days = day_list(S, idx, P, np.random.default_rng(seed + 1))
            for p, st in starts.items():
                g = [funded(days, i) for i in st]; res[p].append((np.mean([x[0] for x in g]), np.mean([x[0] > 0 for x in g]), np.mean([x[2] for x in g])))
        for p in starts:
            a = np.array(res[p]).mean(0)
            rows.append(dict(**P, part=p, paid_per_funded=a[0], p_payout=a[1], p_blown=a[2], p_eval=p_eval[p], usd_per_81=p_eval[p] * a[0] - RULES["fee"]))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "policy_grid.csv"), index=False); k = list(GRID)
    I = D[D.part == "2023-24"].sort_values("usd_per_81", ascending=False); O = D[D.part == "2025-26"].set_index(k)
    L_ = [f"Prop policy with ZERO-edge entries - {SYMBOL} 2023-26. Eval pass rate (one 20-MNQ trade): 2023-24 {p_eval['2023-24']:.0%}, 2025-26 {p_eval['2025-26']:.0%}",
          f"Rules: {RULES}", "", "Top 10 policies on 2023-24 and the same policy on 2025-26 ($ back per $81 spent, after the $81):"]
    for _, r in I.head(10).iterrows():
        o = O.loc[tuple(r[k])]
        L_.append(f"  {int(r.mnq):2d} MNQ, target {int(r.tp):2d}, stop {int(r.L * r.tp):3d} (1 loss = {int(r.L)} wins), {int(r.per_day)}/day, stop on win {'yes' if r.stop_on_win else 'no '}: "
                  f"2023-24 {r.usd_per_81:+6.0f} $ | 2025-26 {o.usd_per_81:+6.0f} $ (payout {o.p_payout:.0%}, blown {o.p_blown:.0%})")
    L_ += ["", f"All {len(I)} policies on 2025-26: mean {O.usd_per_81.mean():+.0f} $, best {O.usd_per_81.max():+.0f}, worst {O.usd_per_81.min():+.0f}",
           "If the 2023-24 winners stay positive on 2025-26, the rules themselves pay - with no market edge."]
    open(os.path.join(H, "policy_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
