"""AVP 10:00 pierce - user idea (27 Jul 2026 in Replay): put the STOP INSIDE THE NEXT AVP ZONE beyond the entry (the next
level is support / resistance), target = ratio x that stop. Same signal as avp_pierce.py (L1 zone, first touch 09:45-10:05
NY from outside, pierced within 30 min, limit at the far edge, reversal direction, 90 min, 0.5 pt cost, every trade counts).
Next zone = the nearest AVP zone (L1-L3 or blue, not the traded one) entirely beyond the entry on the stop side.
Variants (fixed in advance):
  place     near (2 pts inside its near edge) | mid (its middle) | far (2 pts beyond its far edge)
  cap       the stop may be at most 1.0 S or 1.5 S away; else 'skip' the trade or 'fixed' (fall back to 0.4 S)
  target    1.0 / 1.5 / 2.0 x stop
  baseline  the current rule: stop 0.4 S
CHOOSE on 2023-24, JUDGE on 2025-26 (the user's window). CONTROL: chosen variant on moved zones (20 runs).
    python prop\\avp_pierce2.py     (~5-15 min)  -> prop\\avp_pierce2_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones
from avp_pierce import setup, trade, SETS
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PLACES, CAPS, MODES, RATIOS = ("near", "mid", "far"), (1.0, 1.5), ("skip", "fixed"), (1.0, 1.5, 2.0)


def next_stop(Z, e, side, place):
    """stop price inside the next zone beyond the entry on the stop side (side = trade direction), or None"""
    best = None
    for lo, hi in Z.values():
        if side == 1 and hi < e - 1 and (best is None or hi > best[1]): best = (lo, hi)
        if side == -1 and lo > e + 1 and (best is None or lo < best[0]): best = (lo, hi)
    if best is None: return None
    lo, hi = best
    if side == 1: return {"near": hi - 2, "mid": (lo + hi) / 2, "far": lo - 2}[place]
    return {"near": lo + 2, "mid": (lo + hi) / 2, "far": hi + 2}[place]


def run(S, days, v, shift=None):
    out = []
    for i in days:
        Z, Sd = zones(S[i], shift); st = setup(S[i], Z, SETS["L1"])
        if not st: continue
        k, e, side = st
        if v[0] == "base": sl = 0.4 * Sd; rk = v[1]
        else:
            place, cap, mode, rk = v; sp = next_stop(Z, e, side, place); sl = abs(e - sp) if sp is not None else None
            if sl is None or sl > cap * Sd:
                if mode == "skip": continue
                sl = 0.4 * Sd
        out.append((i, trade(S[i], k, e, side, sl, rk * sl), sl))
    return out


def stat(rows, yr, y0, y1):
    x = [(r, sl) for i, r, sl in rows if y0 <= yr[i] <= y1]
    if len(x) < 8: return None
    r = np.array([a for a, _ in x]); sl = np.array([b for _, b in x])
    return dict(n=len(r), win=np.mean(r > 0), R=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r)) + 1e-12), pts=(r * sl).mean(), sl=np.median(sl), tot=r.sum())


def cell(d): return f"{d['n']:3d} {d['win']:4.0%} {d['R']:+.2f}R (t{d['t']:+4.1f}) {d['pts']:+5.1f}pt sl {d['sl']:3.0f}" if d else f"{'-':>38}"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S]); days = [i for i in range(1, N) if yr[i] >= 2023]
    V = [("base", r) for r in RATIOS] + list(itertools.product(PLACES, CAPS, MODES, RATIOS))
    say(f"AVP 10:00 pierce, stop inside the next zone. {len(V)} variants. Cells: trades, win, avg R (t), pts a trade, median stop pts.")
    say(f"{'variant':30} | {'2023-24 (choose)':^38} | {'2025-26 (judge)':^38} | {'2023-26':^38}")
    res = {}
    for v in V:
        rows = run(S, days, v); res[v] = rows
        name = f"base stop 0.4S tgt {v[1]}x" if v[0] == "base" else f"{v[0]:4} cap {v[1]}S {v[2]:5} tgt {v[3]}x"
        say(f"{name:30} | {cell(stat(rows, yr, 2023, 2024)):38} | {cell(stat(rows, yr, 2025, 2026)):38} | {cell(stat(rows, yr, 2023, 2026)):38}")
    pick = max(res, key=lambda k: (stat(res[k], yr, 2023, 2024) or {"R": -9})["R"])
    a, b = stat(res[pick], yr, 2023, 2024), stat(res[pick], yr, 2025, 2026)
    say(f"\nCHOSEN on 2023-24: {pick} -> {cell(a)}")
    say(f"JUDGED on 2025-26: {cell(b)}   total {b['tot'] if b else 0:+.1f} R")
    base = stat(res[("base", 1.5)], yr, 2025, 2026); say(f"current rule (stop 0.4 S, 1.5x) on 2025-26: {cell(base)}")
    pl = np.array([(stat(run(S, days, pick, np.random.default_rng(900 + r)), yr, 2025, 2026) or {"R": np.nan})["R"] for r in range(20)])
    say(f"CONTROL moved zones 2025-26: mean {np.nanmean(pl):+.2f}R, chosen beats {np.mean(b['R'] > pl) if b else 0:.0%} of 20")
    say("\nThe new stop is better only if the chosen variant beats the current rule on 2025-26 (it was never used to choose).")
    open(os.path.join(H, "avp_pierce2_results.txt"), "w").write("\n".join(OUT) + "\n")
