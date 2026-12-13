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


def journey_path(p, size, fsize, E, F):
    """One trader's path over the day sequence p ($ per micro per day): buy an evaluation and trade it at `size` micros;
    on a fail buy another the next day; on a pass trade the funded account at `fsize` (capped by the scaling plan) until
    it is lost (then a new evaluation) or the 5th payout (the account goes live - the path ends).
    -> (trading day of the first payout or None, $ paid to the trader, $ of evaluation fees, evaluations bought)"""
    day = 0; fees = 0.0; paid = 0.0; first = None; evals = 0; n = len(p)
    while day < n:
        fees += E["price"]; evals += 1; bal = peak = best = 0.0; d0 = day; ok = False
        while day < n:
            x = p[day] * size; day += 1; bal += x; peak = max(peak, bal); best = max(best, x)
            if bal <= peak - E["max_loss_eod_trailing"]: break
            if bal >= E["target"] and best <= E["consistency_best_day_max"] * bal and day - d0 >= E.get("min_days", 1): ok = True; break
        if not ok: continue                                    # failed (or out of days): the outer loop buys the next one
        bal = peak = 0.0; green = 0; npay = 0
        while day < n:
            x = p[day] * min(fsize, cap_at(bal, F)); day += 1; bal += x; peak = max(peak, bal)
            if bal <= min(peak - F["max_loss_eod_trailing"], F["trail_locks_at"]): break     # funded account lost
            if x >= F["payout_green_day_min"]: green += 1
            if green >= F["payout_green_days"] and bal > 0:
                req = min(F["payout_share_of_profit"] * bal, F["payout_cap"])
                if req >= F["payout_min"]:
                    paid += req * F["trader_split"]; bal -= req; npay += 1; green = 0
                    if first is None: first = day
                    if npay >= F["max_payouts"]: return first, paid, fees, evals
    return first, paid, fees, evals


def journey(daily, size, fsize=None, horizon=120, R=1000, seed=0, real_order=False):
    """The question a trader asks: starting today, when does money come OUT, and how much after the evaluation fees?
    daily = $ per micro per market day. Shuffled (the Chrysos way): R random orders of the days, the first `horizon` days
    of each. real_order=True: no shuffle - one path from every real start day that has `horizon` days after it.
    fsize = funded size (default: half the evaluation size, at least 1 - the Chrysos convention).
    -> dict: paid40 / paid60 / paid90 = share of paths with a first payout within that many trading days, med_first =
    median day of the first payout (paths that got one), net = mean $ paid - fees at the horizon, net_pos = share of paths
    with net > 0, evals = mean evaluations bought, n = paths."""
    E, F = RULES["eval"], RULES["funded"]; d = np.asarray(daily, float); fsize = max(1, size // 2) if fsize is None else fsize
    horizon = min(horizon, len(d)); rng = np.random.default_rng(seed)
    if real_order: seqs = [d[s:s + horizon] for s in range(0, len(d) - horizon + 1)]
    else: seqs = [d[rng.permutation(len(d))][:horizon] for _ in range(R)]
    res = [journey_path(s, size, fsize, E, F) for s in seqs]
    first = np.array([r[0] if r[0] is not None else np.inf for r in res]); net = np.array([r[1] - r[2] for r in res])
    got = first[np.isfinite(first)]
    return dict(n=len(res), size=size, fsize=fsize, horizon=horizon, paid40=float((first <= 40).mean()), paid60=float((first <= 60).mean()),
                paid90=float((first <= 90).mean()), med_first=float(np.median(got)) if len(got) else None, net=float(net.mean()),
                net_pos=float((net > 0).mean()), evals=float(np.mean([r[3] for r in res])), paid=float(np.mean([r[1] for r in res])))
