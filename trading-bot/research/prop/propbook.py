"""PROP BOOK - do the two leads make money on Lucid 25K accounts? Rules FROZEN (no tuning here):
  KZ  Kill-zone wall (kz_validate.py BASE): fade the first touch of the nearest NY-lunch level, 12:00-16:00 NY, +20 / -100
  AF  Asia fib + AVP (af_validate.py BASE): limits at 0.665 / 0.335 of the Asia range near an AVP zone, 03:00-12:00, +20 / -60
Books: KZ only | AF only | KZ + AF (same account, trades in time order; an AF trade still open when KZ fires is
treated as closed first - small approximation). Sizes 1 / 2 / 3 / 4 / 5 / 6 / 8 MNQ.
Accounts: Lucid Pro ($81) and Flex ($68), rules from accounts.py. Lucid has NO eval time limit -> eval window 250 trading
days (accounts.py used 60, far too short for ~1 trade a week). Funded 250 days. Accounts near the end of the data are cut
short (conservative). A stop bigger than the $1,000 max loss (e.g. 100 pts x 5+ MNQ) blows the account - left in on purpose.
Every trading day is a start day (an account bought that morning). Net per account = all payouts - price.
Size is chosen on 2023-24 starts (best net), judged on 2025 starts and on 2020-22 starts (never used to build either lead).
Reference: the zero-edge coin at 09:31 (audit.py) made +$37 per Pro account on 2023-25 starts.
    python prop\\propbook.py     (~3-8 min) -> prop\\propbook_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade
import kz_validate as KZ, af_validate as AF, accounts as A
SIZES = (1, 2, 3, 4, 5, 6, 8)
EVD = 250                                   # Lucid: no eval time limit (support) -> 250 trading days here
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def trades(S, mod, P):
    ev = mod.events(S, 2020, 2026, P); Pt = paths(S, ev); out = []
    for e, p in zip(ev, Pt):
        if p[0] is None: continue
        pts, worst = trade(p[0], P["tp"], P["sl"]); out.append((e[0], e[1], pts, worst))
    return out


def days_list(N, T, mnq):
    d = [[] for _ in range(N)]
    for i, k, pts, w in sorted(T, key=lambda x: (x[0], x[1])): d[i].append((pts * 2.0 * mnq, w * 2.0 * mnq))
    return d


def run_eval(days, start, acc):
    """accounts.run_eval with an EVD-day window instead of 60"""
    bal = peak = 0.0; floor = -A.MLL; prof = []
    for i in range(start, min(len(days), start + EVD)):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return None
            d += pnl
        bal += d; prof.append(d); peak = max(peak, bal); floor = min(peak - A.MLL, A.LOCK)
        if bal <= floor: return None
        if bal >= 1250 and (acc["eval_cons"] is None or max(prof) <= acc["eval_cons"] * bal): return i + 1
    return None


def study(days, starts, acc):
    nets, fund, pay, npy = [], [], [], []
    for i in starts:
        f0 = run_eval(days, i, acc)
        paid = A.run_funded(days, f0, acc) if f0 is not None else 0.0
        nets.append(paid - acc["price"]); fund.append(f0 is not None); pay.append(paid > 0)
    n = np.array(nets)
    return dict(net=n.mean(), funded=np.mean(fund), payout=np.mean(pay), back=(n + acc["price"]).mean() / acc["price"],
                lo=np.percentile(n, 10), n=len(n))


def row(r): return f"net {r['net']:+6.0f}$  funded {r['funded']:4.0%}  payout {r['payout']:4.0%}  $ back per $1 {r['back']:4.2f}  (starts {r['n']})"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S])
    T = {"KZ": trades(S, KZ, KZ.BASE), "AF": trades(S, AF, AF.BASE)}; T["KZ+AF"] = T["KZ"] + T["AF"]
    for b, t in T.items():
        p = np.array([x[2] for x in t]); y = yr[[x[0] for x in t]]
        say(f"{b:6} {len(t):4d} trades 2020-26 | win {100 * np.mean(p > 0):.1f}% | avg {p.mean():+.2f} pts | per year " + " ".join(f"{yy}:{(y == yy).sum()}" for yy in range(2020, 2027)))
    full = lambda y0, y1: [i for i in range(N) if y0 <= yr[i] <= y1]
    ST = {"2023-24": full(2023, 2024), "2025": full(2025, 2025), "2020-22": full(2020, 2022)}
    say(f"\nstart days: " + ", ".join(f"{k} {len(v)}" for k, v in ST.items()) + " (2025 starts run out of data sooner -> conservative)")
    for an in ("Pro", "Flex"):
        acc = A.ACC[an]; say(f"\n===== Lucid {an} (${acc['price']:.0f})")
        for b in T:
            say(f"  --- {b}")
            res = {m: {p: study(days_list(N, T[b], m), ST[p], acc) for p in ST} for m in SIZES}
            for m in SIZES: say(f"    {m} MNQ | 2023-24 {row(res[m]['2023-24'])}")
            m = max(SIZES, key=lambda z: res[z]["2023-24"]["net"])
            say(f"    CHOSEN on 2023-24: {m} MNQ")
            for p in ("2025", "2020-22"): say(f"      judge {p:7}: {row(res[m][p])}")
    open(os.path.join(H, "propbook_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
