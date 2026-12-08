"""FIB x 369 - is '369' (Tesla) the secret of the 10:42 fib rule? 10:42 Israel = 03:42 New York, and 3+4+2 = 9.
The rule as the user gave it (fib1042.py): leg from the anchor candle to the candle 7 minutes later, limit at 0.5, stop
2 pts beyond the leg start, target back to the leg end (fib 0), run to 15:55 NY. Fixed BEFORE the run.
Test: run it with EVERY anchor minute 03:00-04:20 NY (81 anchors). A minute is '369' when the digit sum of its NY time
(h:mm, e.g. 3:42 -> 3+4+2) reduces to 3, 6 or 9. If 369 is the secret, 369 anchors must beat the others in BOTH
2023-26 and 2020-22 (never used), and 3:42 itself must rank near the top.
    python prop\\fib369.py     (~3-6 min) -> prop\\fib369_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import fib1042 as F
J = F.J; P = (0.5, 2, "fib0", "flatNY")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def root(n):
    while n > 9: n = sum(int(ch) for ch in str(n))
    return n


def run(S, days, a):
    out = []
    for i in days:
        r = F.trade(S[i], a, a + 7, *P)
        if r is not None: out.append(r - F.COST)
    return np.array(out)


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); yr = np.array([s["d"].year for s in S])
    per = {"2023-26": [i for i in range(len(S)) if yr[i] >= 2023], "2020-22": [i for i in range(len(S)) if 2020 <= yr[i] <= 2022]}
    say("FIB x 369 - the 10:42 rule (0.5 of the 7-minute leg) with every NY anchor minute 03:00-04:20 (pts per NQ after cost)\n")
    rows = []
    for a in range(J(3, 0), J(4, 21)):
        hh, mm = divmod((a + 18 * 60) % 1440, 60); is369 = root(hh + sum(int(c) for c in f"{mm:02d}")) in (3, 6, 9)
        rows.append((f"{hh}:{mm:02d}", is369, *(run(S, per[p], a).mean() for p in per)))
    for p_i, p in enumerate(per):
        a = np.array([r[2 + p_i] for r in rows if r[1]]); b = np.array([r[2 + p_i] for r in rows if not r[1]])
        say(f"{p}: 369 anchors avg {a.mean():+.2f} ({len(a)} minutes) | other anchors {b.mean():+.2f} ({len(b)}) | 369 better: {a.mean() > b.mean()}")
    for p_i, p in enumerate(per):
        order = sorted(rows, key=lambda r: -r[2 + p_i]); rank = [r[0] for r in order].index("3:42") + 1
        say(f"{p}: 3:42 ranks {rank} of {len(rows)} (avg {next(r for r in rows if r[0] == '3:42')[2 + p_i]:+.2f}); top 5: " + ", ".join(f"{r[0]}{'*' if r[1] else ''} {r[2 + p_i]:+.2f}" for r in order[:5]))
    say("\n(* = 369 minute) Secret = 369 beats the rest in both periods AND 3:42 in the top 10 in both.")
    open(os.path.join(H, "fib369_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
