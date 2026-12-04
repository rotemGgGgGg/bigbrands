"""Volatility-scaled target: does the Lucid Pro coin structure survive outside 2023-26 if the target follows the market?
audit.py found the fixed +80/-160 works in 2019-26 and loses in 2011-18, when NQ moved far less. Here the target is
a x V, V = median 09:31-10:31 range over the previous 20 sessions (known at 09:31), stop = 2 x target, and the MNQ count
keeps the stop at ~$640 (the base: 4 MNQ x 160 pts x $2), 1..20 MNQ. Coin side, own coin per account, 09:31, 60-min hold.
a is chosen on 2023-24 starts from {0.5, 0.7, 0.9, 1.1, 1.4}; then fixed-80 vs scaled are judged on 2025 and on every
older period (never used to choose). The claim gets stronger only if scaled stays above $1 back per $1 in 2011-22 too.
    python prop\\volscale.py     (~20-40 min)  -> prop\\volscale_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import accounts
from audit import trade, table, study, row, BASE, J, USD
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
K0, K1, RISK = J(9, 31), J(10, 31), 4 * 160 * USD


def vol(S):
    r = np.array([s["h"][K0:K1].max() - s["l"][K0:K1].min() for s in S]); V = np.full(len(S), np.nan)
    for i in range(20, len(S)): V[i] = np.median(r[i - 20:i])
    return V


def table_vs(S, V, a):
    T = np.zeros((len(S), 2, 2)); mnq = np.zeros(len(S))
    for i, s in enumerate(S):
        if np.isnan(V[i]): continue
        tp = max(a * V[i], 2.0); sl = 2 * tp; n = int(np.clip(round(RISK / (sl * USD)), 1, 20)); mnq[i] = n
        for j, side in enumerate((1, -1)):
            p, w = trade(s, K0, side, tp, sl, BASE["cost"], 0.0); T[i, j] = (p * n * USD, w * n * USD)
    return T, mnq


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); d = [s["d"] for s in S]; yr = np.array([x.year for x in d]); mo = np.array([x.year * 12 + x.month for x in d])
    rng = np.random.default_rng(21); V = vol(S)
    full = lambda y0, y1: [i for i in range(N) if y0 <= yr[i] <= y1 and i + 60 + accounts.HZ <= N and not np.isnan(V[i])]
    say(f"Volatility-scaled target - Lucid Pro, coin side, 09:31. Data {d[0]:%Y-%m-%d} .. {d[-1]:%Y-%m-%d}.")
    say("Typical V (median 1-hour range after 09:31, previous 20 days) by year: " +
        ", ".join(f"{y}: {np.nanmedian(V[yr == y]):.0f}" for y in sorted(set(yr)) if (yr == y).sum() > 20))

    IS = full(2023, 2024)
    say("\n1. Choose a on 2023-24 starts (target = a x V, stop = 2 x target, stop ~$640)")
    tabs = {}; res = {}
    for a in (0.5, 0.7, 0.9, 1.1, 1.4):
        tabs[a] = table_vs(S, V, a); res[a] = study(tabs[a][0], IS, mo[IS], rng)
        say(row(f"   a {a}  (median target {np.nanmedian(a * V[IS]):.0f} pts, {np.median(tabs[a][1][IS]):.0f} MNQ)", res[a]))
    best = max(res, key=lambda a: res[a]["net"]); say(f"   chosen: a = {best}")

    say("\n2. Judge: fixed +80/-160 4 MNQ vs scaled, every period (only 2023-24 was used to choose)")
    TF = table(S, BASE); TS = tabs[best][0]
    for y0, y1 in ((2011, 2014), (2015, 2018), (2019, 2022), (2023, 2024), (2025, 2025)):
        st = full(y0, y1)
        if len(st) < 40: continue
        say(f"   starts {y0}-{y1} (n {len(st)}), median target {np.nanmedian(best * V[st]):.0f} pts")
        say(row("      fixed +80/-160", study(TF, st, mo[st], rng)))
        say(row(f"      scaled a {best}", study(TS, st, mo[st], rng)))
    say("\nRead: the structure is regime-proof only if 'scaled' is above $1 back per $1 (CI above 0) in 2011-14 and 2015-18.")
    open(os.path.join(H, "volscale_results.txt"), "w").write("\n".join(OUT) + "\n")
