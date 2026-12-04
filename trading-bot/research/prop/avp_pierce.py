"""AVP pierce-and-reverse at 10:00 NY - the real trade (from avp_event.py, round 32).
Rule:
  1. AVP zone (calibrated ladder; L1 only, or all zones L1-L3 + blue)
  2. its FIRST touch of the day (from 09:30 NY) happens 09:45-10:05 NY, price coming from outside the zone
  3. within 30 min price trades through the whole zone (beyond the far edge)
  4. limit order at the far edge in the reversal direction (pierced upward -> short at the top edge) - filled there
  5. stop = s x S beyond the entry, target = r x stop; exit after 90 min (or 15:55) at the price if neither is hit
  one trade a day (the first). In the fill minute only the stop counts. Cost 0.5 pt. Every trade counts.
Variants fixed in advance: stop 0.2 / 0.4 / 0.6 S x target 1 / 1.5 / 2 x stop x zones L1 / all = 18.
CHOOSE on 2011-2024, JUDGE on 2025-26 only. CONTROL: the chosen variant on zones moved 0.3-0.7 S (20 runs).
    python prop\\avp_pierce.py     (~5-15 min)  -> prop\\avp_pierce_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones, J
R0, W0, W1, EXITMAX, COST = J(9, 30), J(9, 45), J(10, 5), J(15, 55), 0.5
SETS = {"L1": ["L1+", "L1-"], "all": ["L1+", "L1-", "L2+", "L2-", "L3+", "L3-", "B"]}
STOPS, RATIOS = (0.2, 0.4, 0.6), (1.0, 1.5, 2.0)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def setup(s, Z, names):
    """-> (fill minute, entry price, side) of the day's first qualifying pierce, or None"""
    h, l, c = s["h"], s["l"], s["c"]; best = None
    for n in names:
        lo, hi = Z[n]
        for m in range(R0, W1):
            if h[m] >= lo and l[m] <= hi:
                if m < W0 or lo <= c[m - 1] <= hi: break                    # first touch must be in the window, from outside
                side = -1 if c[m - 1] < lo else 1; far = hi if side == -1 else lo
                for k in range(m, min(m + 30, EXITMAX)):
                    if (h[k] > far) if side == -1 else (l[k] < far):
                        if best is None or k < best[0]: best = (k, far, side)
                        break
                break
    return best


def trade(s, k, e, side, sl, tp):
    h, l, c = s["h"], s["l"], s["c"]; end = min(k + 90, EXITMAX)
    for j in range(k, end):
        if ((h[j] - e) if side == -1 else (e - l[j])) >= sl: return (-sl - COST) / sl
        if j > k and ((e - l[j]) if side == -1 else (h[j] - e)) >= tp: return (tp - COST) / sl
    return ((c[end - 1] - e) * side - COST) / sl


def run(S, days, zset, sk, rk, shift=None):
    out = []
    for i in days:
        Z, Sd = zones(S[i], shift); st = setup(S[i], Z, SETS[zset])
        if st: k, e, side = st; out.append((i, trade(S[i], k, e, side, sk * Sd, rk * sk * Sd), sk * Sd))
    return out


def stat(rows, yr, y0, y1):
    x = [(r, sl) for i, r, sl in rows if y0 <= yr[i] <= y1]
    if len(x) < 8: return None
    r = np.array([a for a, _ in x]); sl = np.array([b for _, b in x])
    return dict(n=len(r), win=np.mean(r > 0), R=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r)) + 1e-12), pts=(r * sl).mean(), sl=np.median(sl), tot=r.sum())


def cell(d): return f"{d['n']:3d} {d['win']:4.0%} {d['R']:+.2f}R (t{d['t']:+4.1f}) {d['pts']:+5.1f}pt" if d else f"{'-':>31}"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S]); days = list(range(1, N))
    PER = [("2011-18", 2011, 2018), ("2019-22", 2019, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
    say(f"AVP pierce & reverse, 10:00 NY. Days {N} ({S[0]['d']:%Y-%m-%d} .. {S[-1]['d']:%Y-%m-%d}). Cells: trades, win, avg R (t), pts per trade.")
    say(f"{'zones':5} {'stop':>5} {'tgt':>4} | " + " | ".join(f"{p:^31}" for p, _, _ in PER) + f" | {'2011-24 (choose)':^31} | stop pts now")
    res = {}
    for zset, sk, rk in itertools.product(SETS, STOPS, RATIOS):
        rows = run(S, days, zset, sk, rk); res[(zset, sk, rk)] = rows
        cs = [stat(rows, yr, a, b) for _, a, b in PER]; ch = stat(rows, yr, 2011, 2024); now = stat(rows, yr, 2025, 2026)
        say(f"{zset:5} {sk:4.1f}S {rk:3.1f}x | " + " | ".join(cell(c) for c in cs) + f" | {cell(ch)} | {now['sl'] if now else float('nan'):5.0f}")
    pick = max(res, key=lambda k: (stat(res[k], yr, 2011, 2024) or {"R": -9})["R"])
    ch, jd = stat(res[pick], yr, 2011, 2024), stat(res[pick], yr, 2025, 2026)
    say(f"\nCHOSEN on 2011-24: zones {pick[0]}, stop {pick[1]} S, target {pick[2]} x stop -> 2011-24 {cell(ch)}")
    say(f"JUDGED on 2025-26 (never used to choose): {cell(jd)}   total {jd['tot'] if jd else 0:+.1f} R")
    pl = [stat(run(S, days, pick[0], pick[1], pick[2], np.random.default_rng(700 + r)), yr, 2025, 2026) for r in range(20)]
    plR = np.array([p["R"] if p else np.nan for p in pl]); plA = [stat(run(S, days, pick[0], pick[1], pick[2], np.random.default_rng(800 + r)), yr, 2011, 2024) for r in range(10)]
    say(f"CONTROL, zones moved 0.3-0.7 S: 2025-26 mean {np.nanmean(plR):+.2f}R (real beats {np.mean(jd['R'] > plR) if jd else 0:.0%} of 20) | "
        f"2011-24 mean {np.nanmean([p['R'] for p in plA if p]):+.2f}R")
    say("\nPASSES if: the chosen variant is > 0 on 2025-26, beats >= 90% of moved-zone runs, and its neighbours (same zones,")
    say("other stop/target) are mostly positive too. Then: paper trade it from now. 1R = the stop; 'pts' = points per trade (1 MNQ = $2/pt).")
    open(os.path.join(H, "avp_pierce_results.txt"), "w").write("\n".join(OUT) + "\n")
