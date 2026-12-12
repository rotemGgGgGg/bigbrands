"""LucidFlex 50K by reshuffled days, the Chrysos way: the period's daily P&L (every market day, 0 when flat) is put in a
random order R times; each order runs one evaluation at the chosen size and one funded account at half the size
(at least 1 contract), both from day 1. Rules: rules_lucidflex50k.json (EOD trailing max loss)."""
import json, os, numpy as np
RULES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules_lucidflex50k.json")))


def eval_run(p, E):
    bal = peak = 0.0; best = 0.0
    for i, x in enumerate(p[:E["max_days"]]):
        bal += x; peak = max(peak, bal); best = max(best, x)
        if bal <= peak - E["max_loss_eod_trailing"]: return None
        if bal >= E["target"] and best <= E["consistency_best_day_max"] * bal and i + 1 >= E.get("min_days", 1): return i + 1
    return None


def cap_at(bal, F):
    """Lucid's funded scaling plan: the most micros allowed at this profit (set at the previous session's close)."""
    c = F["scaling_micros"][0][1]
    for lvl, n in F["scaling_micros"]:
        if bal >= lvl: c = n
    return c


def funded_run(p, F, size=1):
    """p = $ per contract per day; size = wanted contracts, cut to the scaling plan's limit each day."""
    bal = peak = 0.0; paid = 0.0; n = 0; green = 0
    for i, x1 in enumerate(p[:F["horizon_days"]]):
        x = x1 * min(size, cap_at(bal, F)); bal += x; peak = max(peak, bal); floor = min(peak - F["max_loss_eod_trailing"], F["trail_locks_at"])
        if bal <= floor: return paid, n, True, i + 1
        if x >= F["payout_green_day_min"]: green += 1
        if green >= F["payout_green_days"] and bal > 0:
            req = min(F["payout_share_of_profit"] * bal, F["payout_cap"])
            if req >= F["payout_min"]:
                paid += req * F["trader_split"]; bal -= req; n += 1; green = 0
                if n >= F["max_payouts"]: return paid, n, False, i + 1
    return paid, n, False, None


def simulate(daily, size, R=2000, seed=0):
    """daily = $ per contract per market day. -> dict of the Chrysos metrics."""
    E, F = RULES["eval"], RULES["funded"]; rng = np.random.default_rng(seed); d = np.asarray(daily, float)
    fs = max(1, size // 2); passed, days, paid, npay, lost = [], [], [], [], []
    for _ in range(R):
        p = d[rng.permutation(len(d))]
        k = eval_run(p * size, E); passed.append(k is not None)
        if k is not None: days.append(k)
        a, n, l, _ = funded_run(p, F, fs); paid.append(a); npay.append(n); lost.append(l)
    pr = np.mean(passed); paid = np.sort(np.array(paid))
    return dict(size=size, funded_size=fs, pass_rate=float(pr), median_days=float(np.median(days)) if days else None,
                evals_per_funded=float(1 / pr) if pr else None, eval_cost_per_funded=float(E["price"] / pr) if pr else None,
                funded_lost=float(np.mean(lost)), all_payouts=float(np.mean(np.array(npay) >= F["max_payouts"])),
                avg_paid=float(paid.mean()), median_paid=float(np.median(paid)), worst25_paid=float(paid[: max(1, len(paid) // 4)].mean()),
                worst5_paid=float(paid[: max(1, len(paid) // 20)].mean()),
                ev_per_funded=float(paid.mean() - (E["price"] / pr if pr else 1e9)))


def meets_bar(m):
    B = RULES["bar"]
    return m["pass_rate"] >= B["eval_pass_min"] and m["median_days"] is not None and m["median_days"] <= B["median_days_to_pass_max"] and m["funded_lost"] <= B["funded_lost_max"]


def meets_bar_no_time(m):
    """the bar without the days limit (Lucid's evaluation has no time limit)"""
    B = RULES["bar"]
    return m["pass_rate"] >= B["eval_pass_min"] and m["funded_lost"] <= B["funded_lost_max"]
