"""Streaks of the 95 %-win variant of candle30 (ETH, 3-min candle, no stop, target 10, cost 0.5): longest and average
winning streak, losing streaks, and what one loss costs. Information only - the rule already failed (round 45).
    python prop\\candle30_streaks.py   -> prop\\candle30_streaks.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import candle30 as C
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def runs(win):
    """-> lengths of the winning runs and of the losing runs, in order"""
    w, l, cur, k = [], [], None, 0
    for x in win:
        if x == cur: k += 1
        else:
            if cur is not None: (w if cur else l).append(k)
            cur, k = x, 1
    if cur is not None: (w if cur else l).append(k)
    return np.array(w), np.array(l)


if __name__ == "__main__":
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ"); S = dfr_zones.load()
    tf, stop, sess = 3, None, "ETH"
    say(f"candle30 variant: {sess} {tf}m candle, no stop, target {C.TGT:.0f}, cost {C.COST}  (pts per NQ; MNQ $ = x2, NQ $ = x20)\n")
    for years in ((2020, 2022), (2023, 2024), (2025, 2026)):
        R = C.book(S, years, tf, stop, sess); p = R[:, 2] - C.COST; win = p > 0
        w, l = runs(win); losses = p[~win]
        say(f"===== {years[0]}-{years[1]}: {len(p)} trades, win {100 * win.mean():.1f} %, avg {p.mean():+.2f} pts, total {p.sum():+.0f} pts")
        say(f"  winning streak: longest {w.max() if len(w) else 0}, average {w.mean():.1f}, median {np.median(w):.0f}")
        say(f"  losing streak:  longest {l.max() if len(l) else 0}, average {l.mean():.2f}")
        if len(losses):
            say(f"  one loss: average {losses.mean():+.1f} pts (MNQ ${2 * losses.mean():+,.0f}, NQ ${20 * losses.mean():+,.0f}), "
                f"median {np.median(losses):+.1f}, worst {losses.min():+.1f} pts (NQ ${20 * losses.min():+,.0f})")
            say(f"  one average loss erases {-losses.mean() / (C.TGT - C.COST):.0f} wins")
        eq = np.cumsum(p); dd = (eq - np.maximum.accumulate(eq)).min()
        say(f"  worst drawdown {dd:+.0f} pts (MNQ ${2 * dd:+,.0f}, NQ ${20 * dd:+,.0f})\n")
    open(os.path.join(H, "candle30_streaks.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
