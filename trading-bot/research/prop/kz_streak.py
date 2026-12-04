"""Kill-zone wall (frozen rule): longest win streak, longest losing streak, and the trade list in order.
    python prop\\kz_streak.py    -> prop\\kz_streak_results.txt"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from kz_validate import events, BASE
from hunt2 import paths, trade


def streaks(w):
    best = {True: 0, False: 0}; cur = 0; prev = None
    for x in w:
        cur = cur + 1 if x == prev else 1; prev = x; best[x] = max(best[x], cur)
    return best[True], best[False]


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); L_ = []
    for y0, y1 in ((2023, 2026), (2020, 2022), (2020, 2026)):
        ev = events(S, y0, y1, BASE); P = paths(S, ev)
        r = [trade(p[0], BASE["tp"], BASE["sl"])[0] for p in P if p[0] is not None]; w = [x > 0 for x in r]
        bw, bl = streaks(w)
        L_.append(f"NQ {y0}-{y1}: {len(r)} trades | win {np.mean(w):.1%} | longest win streak {bw} | longest losing streak {bl}")
        if (y0, y1) == (2023, 2026):
            L_.append("  sequence (W/L): " + "".join("W" if x else "L" for x in w))
    open(os.path.join(H, "kz_streak_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
