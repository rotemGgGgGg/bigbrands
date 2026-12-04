"""Hybrid test: does our signal beat the coin flip inside the Lucid account structure?
Base = accounts.py's best zero-edge way (4 MNQ, +80 / -160 pts, 1 trade a day at 09:31 NY, coin-flip side).
On days a frozen signal fires (kill-zone wall, kz_validate.BASE / Asia fib + AVP, af_validate.BASE) the coin trade is
replaced by the signal trade; on the other days the coin trade stays.
Ways compared (same eval + funded rules as accounts.py, eval traded the same way as funded):
  coin        coin every day (the baseline, should match accounts_results.txt)
  hyb_big     signal day: signal side, entry after the touch, same +80 / -160 exit, 4 MNQ
  hyb_own     signal day: signal side with its OWN exit (kz +20/-100, af +20/-60), MNQ sized to the same $ risk (~$640)
  sig_only    only signal days (own exit), no coin trades - how slow is it alone?
  ctrl_big    like hyb_big but the OPPOSITE side on signal days
  placebo     like hyb_big but a coin-flip side on signal days, 20 seeds: the signal days are the same in every seed, so
              their luck does not average out - hyb_big must beat most placebo runs, not just the mean
Starts as in accounts.py: 2023-24 (every 4th day) and 2025 (every 3rd), 5 coin seeds. Accounts: Pro and Flex.
    python prop\\hybrid.py     (~5-10 min)  -> prop\\hybrid_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from policy import one, T0, USD, COST
from accounts import ACC, run_eval, run_funded
import kz_validate, af_validate
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
END = J(16, 0)
MNQ, TP, SL = 4, 80, 160


def go(s, k, side, tp, sl):
    """enter at close of minute k-1, hold until tp / sl / 16:00 NY -> (pts after cost, worst open pts)"""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k - 1]; worst = 0.0
    for m in range(k, END):
        adv = (e - l[m]) if side == 1 else (h[m] - e); fav = (h[m] - e) if side == 1 else (e - l[m]); worst = max(worst, min(adv, sl))
        if adv >= sl: return -sl - COST, -sl
        if fav >= tp: return tp - COST, -worst
    return (c[END - 1] - e) * side - COST, -worst


def signals(S):
    """day index -> (entry minute, side, own tp, own sl); earliest signal of the day wins"""
    sig = {}
    for mod, P in ((kz_validate, kz_validate.BASE), (af_validate, af_validate.BASE)):
        for i, m, side, lv, _ in mod.events(S, 2023, 2026, P):
            if m + 1 >= END: continue
            if i not in sig or m < sig[i][0]: sig[i] = (m + 1, side, P["tp"], P["sl"])
    return sig


def days_for(S, idx, sig, way, rng):
    days = [[] for _ in S]
    for i in idx:
        s = S[i]; coin = int(rng.choice([-1, 1]))
        if i in sig and way != "coin":
            k, side, tp, sl = sig[i]
            if way == "hyb_big": pts, w = go(s, k, side, TP, SL); n = MNQ
            elif way == "ctrl_big": pts, w = go(s, k, -side, TP, SL); n = MNQ
            elif way == "placebo": pts, w = go(s, k, coin, TP, SL); n = MNQ
            else: pts, w = go(s, k, side, tp, sl); n = max(1, round(MNQ * SL / sl))
            days[i] = [(pts * n * USD, w * n * USD)]
        elif way == "sig_only": days[i] = []
        else:
            pts, w, _ = one(s, T0, coin, TP, SL); days[i] = [(pts * MNQ * USD, w * MNQ * USD)]
    return days


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); idx = [i for i in range(len(S)) if yr[i] >= 2023]
    starts = {"2023-24": [i for i in idx if yr[i] <= 2024][::4], "2025": [i for i in idx if yr[i] == 2025][::3]}
    sig = signals(S)
    per_year = pd.Series([S[i]["d"].year for i in sig]).value_counts().sort_index()
    rows = []
    for way in ("coin", "hyb_big", "ctrl_big", "hyb_own", "sig_only"):
        D = {sd: days_for(S, idx, sig, way, np.random.default_rng(sd)) for sd in range(1, 6)}
        for name in ("Pro", "Flex"):
            A = ACC[name]
            for part, st in starts.items():
                res = []
                for F in D.values():
                    for i in st:
                        f0 = run_eval(F, i, A); res.append((f0 is not None, run_funded(F, f0, A) if f0 is not None else 0.0))
                paid = np.array([r[1] for r in res])
                rows.append(dict(account=name, way=way, part=part, funded=np.mean([r[0] for r in res]), payout=np.mean(paid > 0),
                                 avg_paid=paid.mean(), net=paid.mean() - A["price"], back=paid.mean() / A["price"]))
    R = pd.DataFrame(rows)
    pl = {}
    for sd in range(101, 121):
        F = days_for(S, idx, sig, "placebo", np.random.default_rng(sd))
        for name in ("Pro", "Flex"):
            for part, st in starts.items():
                f = [run_eval(F, i, ACC[name]) for i in st]
                pl.setdefault((name, part), []).append(np.mean([run_funded(F, x, ACC[name]) if x is not None else 0.0 for x in f]) - ACC[name]["price"])
    L = ["Hybrid: signal side on signal days, coin flip on the rest (Lucid 25K, 4 MNQ +80/-160 base, real NQ paths).",
         "Signal days a year: " + ", ".join(f"{y}: {n}" for y, n in per_year.items()), ""]
    L.append(f"{'account':7} {'way':9} | {'2023-24 net':>11} {'funded':>7} | {'2025 net':>9} {'funded':>7} {'payout':>7} {'$ back per $1':>13}")
    for name in ("Pro", "Flex"):
        for way in ("coin", "hyb_big", "ctrl_big", "hyb_own", "sig_only"):
            a = R[(R.account == name) & (R.way == way) & (R.part == "2023-24")].iloc[0]; b = R[(R.account == name) & (R.way == way) & (R.part == "2025")].iloc[0]
            L.append(f"{name:7} {way:9} | {a.net:+11.0f} {a.funded:7.0%} | {b.net:+9.0f} {b.funded:7.0%} {b.payout:7.0%} {b.back:13.2f}")
        pa, pb = np.array(pl[(name, "2023-24")]), np.array(pl[(name, "2025")])
        a = R[(R.account == name) & (R.way == "hyb_big") & (R.part == "2023-24")].iloc[0].net; b = R[(R.account == name) & (R.way == "hyb_big") & (R.part == "2025")].iloc[0].net
        L.append(f"{name:7} placebo   | {pa.mean():+11.0f} (hyb_big beats {np.mean(a > pa):4.0%}) | {pb.mean():+9.0f} (hyb_big beats {np.mean(b > pb):4.0%} of 20 random-side runs)")
        L.append("")
    L += ["Read: hyb_big must beat coin AND >= 95% of the placebo runs in BOTH periods (a pure random walk reached 85-90% in the dry run).",
          "Signal entries are taken at the close of the touch minute (a limit fill at the level would be slightly better)."]
    open(os.path.join(H, "hybrid_results.txt"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
