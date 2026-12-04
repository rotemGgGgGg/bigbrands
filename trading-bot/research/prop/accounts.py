"""All four Lucid 25K accounts, one simulator (rules from Lucid support + the pricing cards, 06.12.2026).
Entries are ZERO-edge on purpose (coin-flip side at fixed NY minutes on real NQ 2023-26 paths): what is measured is how
much each ACCOUNT'S RULES pay for a given way of trading - the prop edge, not a market edge.
                 price   eval                                   funded payout rule
  Pro            $81     +1,250 / -1,000 EOD, no consistency     buffer $26,100, min $500, first <= $1,000, later <= $1,500,
                                                                 >= $250 cycle profit, best day <= 40%, 5 payouts -> live
  Flex           $68     +1,250 / -1,000 EOD, best day <= 40%    no buffer, min $500, 50% of profit up to $1,000,
                                                                 5 profitable days >= $100, 5 payouts -> live
  Daily (+EOD)   $215    +1,250 / -1,000 EOD, best day <= 50%    buffer $26,100, min $500, everything above the buffer, any day
  Direct         $230    none                                    no buffer, goal $1,500 then $1,250, best day <= 20%,
                                                                 >= 5 days, min $500, max $1,000
All funded: max loss $1,000 EOD trailing (locks at +$100), no DLL. 90% to you. Funded horizon 250 trading days.
Ways of trading (same in eval and funded, plus a 'one big trade' eval: 20 MNQ +31.25 / -25 pts):
  MNQ 4 / 10 / 20, target 10 / 20 / 40 / 80 pts, stop 1x / 2x / 4x the target, 1 or 2 trades a day.
Chosen per account on start days in 2023-24 (3 coin-flip seeds), judged on start days in 2025.
    python prop\\accounts.py     (~15-30 min)  -> prop\\accounts_results.txt, prop\\accounts_grid.csv
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from policy import day_list

ACC = {
    "Pro":    dict(price=81.2, eval_cons=None, buffer=1100, min_req=500, cap1=1000, cap=1500, cycle=250, cons=0.40, min_days=1, green=0, mode="buffer", maxpay=5),
    "Flex":   dict(price=67.9, eval_cons=0.40, buffer=0, min_req=500, cap1=1000, cap=1000, cycle=0, cons=None, min_days=5, green=100, mode="half", maxpay=5),
    "Daily":  dict(price=215.6, eval_cons=0.50, buffer=1100, min_req=500, cap1=1e9, cap=1e9, cycle=0, cons=None, min_days=1, green=0, mode="buffer", maxpay=99),
    "Direct": dict(price=230.3, eval_cons="none", buffer=0, min_req=500, cap1=1000, cap=1000, cycle=(1500, 1250), cons=0.20, min_days=5, green=0, mode="goal", maxpay=99),
}
MLL, LOCK, SPLIT, HZ = 1000.0, 100.0, 0.90, 250
GRID = dict(mnq=(4, 10, 20), tp=(10, 20, 40, 80), L=(1, 2, 4), per_day=(1, 2))
BIG = dict(mnq=20, tp=31.25, L=0.8, per_day=1, stop_on_win=False)


def run_eval(days, start, A):
    """-> index of the first funded day, or None (failed / out of data)"""
    if A["eval_cons"] == "none": return start
    bal = peak = 0.0; floor = -MLL; prof = []
    for i in range(start, min(len(days), start + 60)):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return None
            d += pnl
        bal += d; prof.append(d); peak = max(peak, bal); floor = min(peak - MLL, LOCK)
        if bal <= floor: return None
        if bal >= 1250 and (A["eval_cons"] is None or max(prof) <= A["eval_cons"] * bal): return i + 1
    return None


def run_funded(days, start, A):
    bal = peak = 0.0; floor = -MLL; paid = 0.0; npay = 0; cyc = []
    for i in range(start, min(len(days), start + HZ)):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return paid
            d += pnl
        bal += d; i_traded = bool(days[i])
        if i_traded: cyc.append(d)
        peak = max(peak, bal); floor = min(peak - MLL, LOCK)
        if bal <= floor: return paid
        cp = sum(cyc); req = 0.0
        if A["mode"] == "buffer":
            ok = cp >= A["cycle"] and len(cyc) >= A["min_days"] and (A["cons"] is None or (cp > 0 and max(cyc) <= A["cons"] * cp))
            if ok: req = min(bal - A["buffer"], A["cap1"] if npay == 0 else A["cap"])
        elif A["mode"] == "half":
            if sum(x >= A["green"] for x in cyc) >= A["min_days"] and bal > 0: req = min(0.5 * bal, A["cap1"])
        else:
            goal = A["cycle"][0] if npay == 0 else A["cycle"][1]
            if cp >= goal and len(cyc) >= A["min_days"] and max(cyc) <= A["cons"] * cp: req = min(bal, A["cap"])
        if req >= A["min_req"]:
            paid += req * SPLIT; bal -= req; npay += 1; cyc = []
            if npay >= A["maxpay"]: return paid
    return paid


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(len(S)) if yr[i] >= 2023]
    starts = {"2023-24": [i for i in idx if yr[i] <= 2024][::4], "2025": [i for i in idx if yr[i] == 2025][::3]}
    seeds = (1, 2, 3); cache = {}
    def days_for(P, seed):
        key = (tuple(sorted(P.items())), seed)
        if key not in cache: cache[key] = day_list(S, idx, dict(P, stop_on_win=False), np.random.default_rng(seed))
        return cache[key]
    rows = []
    for name, A in ACC.items():
        for vals in itertools.product(*GRID.values()):
            P = dict(zip(GRID, vals))
            for ev_mode in (("same", "big") if A["eval_cons"] != "none" else ("none",)):
                for per, st in starts.items():
                    res = []
                    for sd in seeds:
                        F = days_for(P, sd); E = days_for(BIG, sd) if ev_mode == "big" else F
                        for i in st:
                            f0 = run_eval(E, i, A)
                            res.append((f0 is not None, run_funded(F, f0, A) if f0 is not None else 0.0))
                    passed = np.mean([r[0] for r in res]); paid = np.array([r[1] for r in res])
                    rows.append(dict(account=name, price=A["price"], mnq=P["mnq"], tp=P["tp"], stop=P["L"] * P["tp"], per_day=P["per_day"], eval=ev_mode, part=per,
                                     p_funded=passed, p_payout=np.mean(paid > 0), avg_paid=paid.mean(), net=paid.mean() - A["price"]))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "accounts_grid.csv"), index=False)
    k = ["account", "mnq", "tp", "stop", "per_day", "eval"]; L_ = ["Lucid 25K accounts - zero-edge entries, real NQ paths. Net = average paid to you per account bought, minus its price.", ""]
    L_.append(f"{'account':7} {'way of trading (chosen on 2023-24 starts)':48} | {'2023-24 net':>11} | {'2025 net':>9} {'funded':>7} {'payout':>7} {'avg paid':>9} {'$ back per $1':>13}")
    for name in ACC:
        I = D[(D.account == name) & (D.part == "2023-24")].sort_values("net", ascending=False)
        for _, r in I.head(3).iterrows():
            o = D[(D[k] == r[k]).all(axis=1) & (D.part == "2025")].iloc[0]
            way = f"{int(r.mnq)} MNQ, +{r.tp:g}/-{r.stop:g} pts, {int(r.per_day)}/day, eval {r['eval']}"
            L_.append(f"{name:7} {way:48} | {r.net:+11.0f} | {o.net:+9.0f} {o.p_funded:7.0%} {o.p_payout:7.0%} {o.avg_paid:9.0f} {(o.avg_paid / r.price):13.2f}")
        L_.append("")
    L_ += ["funded = share of accounts bought that pass the eval; payout = share that get at least one payout; $ back per $1 > 1 = the account pays."]
    open(os.path.join(H, "accounts_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
