"""AVP 10:00 pierce - round 3 (user ideas from Replay, 29 Jul 2026 + targets). Same signal as avp_pierce.py (L1, first touch
09:45-10:05 NY from outside, pierced within 30 min, reversal direction). Base trade: limit at the far edge, stop 0.4 S,
target 1.5 x stop, 90 min, 0.5 pt cost.
CLOSE RULE (price action: a 1-min candle that CLOSES well beyond the zone has broken it). d = how far beyond counts:
  any close beyond / 2 pts / 0.05 S / 0.10 S.  Looked at the close of the minute the limit filled (the pierce minute).
  A confirm   no limit: wait for that close; beyond by > d -> no trade; else enter AT THE CLOSE (same stop / target prices)
  B cut       limit as usual; if that close is beyond by > d -> get out at the close (small loss instead of the full stop)
  C break     only when that close is beyond by > d: trade WITH the break at the close, stop 0.4 S, target 1.5 x
TARGETS on the base trade:  mu = the ladder centre (~2.75 x stop; 1.5 x if the centre is behind the entry) | half = half off at 1.5 x, stop to entry, rest to mu
CHOOSE on 2023-24, JUDGE on 2025-26.
    python prop\\avp_pierce3.py     (~5-10 min)  -> prop\\avp_pierce3_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones
from avp_pierce import setup, SETS, EXITMAX, COST
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def sim(s, k0, e, side, stp, tgt, end, fill_minute_target=False):
    """from minute k0 (the entry minute if a limit fill), stop / target PRICES -> points after cost"""
    h, l, c = s["h"], s["l"], s["c"]
    for j in range(k0, end):
        if (l[j] <= stp) if side == 1 else (h[j] >= stp): return (stp - e) * side - COST
        if (j > k0 or fill_minute_target) and ((h[j] >= tgt) if side == 1 else (l[j] <= tgt)): return (tgt - e) * side - COST
    return (c[end - 1] - e) * side - COST


def day(s, Z, S, v):
    """-> (points, risk points) for one day and variant v, or None"""
    st = setup(s, Z, SETS["L1"])
    if not st: return None
    k, far, side = st; c = s["c"]; sl = 0.4 * S; end = min(k + 90, EXITMAX)
    stp, tgt = far - side * sl, far + side * 1.5 * sl
    kind = v[0]; d = {"any": 0.0, "2pt": 2.0, "0.05S": 0.05 * S, "0.10S": 0.10 * S}.get(v[1], 0.0) if len(v) > 1 else 0.0
    beyond = (far - c[k]) * side > d                                    # the pierce minute closed past the far edge by > d
    if kind == "base": return sim(s, k, far, side, stp, tgt, end), sl
    if kind == "A":
        if beyond: return None
        e = c[k]; r = (e - stp) * side
        if r <= 0.5: return None
        return sim(s, k + 1, e, side, stp, tgt, end), r
    if kind == "B":
        if beyond:
            if (s["l"][k] <= stp) if side == 1 else (s["h"][k] >= stp): return (stp - far) * side - COST, sl
            return (c[k] - far) * side - COST, sl
        return sim(s, k, far, side, stp, tgt, end), sl
    if kind == "C":
        if not beyond: return None
        e = c[k]; sd = -side
        return sim(s, k + 1, e, sd, e - sd * sl, e + sd * 1.5 * sl, end), sl
    mu = (Z["L1+"][0] + Z["L1+"][1]) / 2 - S
    if (mu - far) * side <= 1.5 * sl: mu = tgt                          # centre not in the trade's direction (or nearer) -> 1.5 x
    if kind == "mu": return sim(s, k, far, side, stp, mu, end), sl
    if kind == "half":
        h, l = s["h"], s["l"]; p1 = None
        for j in range(k, end):
            if p1 is None:
                if (l[j] <= stp) if side == 1 else (h[j] >= stp): return (stp - far) * side - COST, sl
                if j > k and ((h[j] >= tgt) if side == 1 else (l[j] <= tgt)): p1 = (tgt - far) * side; k2 = j
            else:
                if (l[j] <= far) if side == 1 else (h[j] >= far): return 0.5 * p1 - COST, sl
                if (h[j] >= mu) if side == 1 else (l[j] <= mu): return 0.5 * p1 + 0.5 * (mu - far) * side - COST, sl
        last = (c[end - 1] - far) * side
        return (0.5 * p1 + 0.5 * last if p1 is not None else last) - COST, sl


def stat(rows, yr, y0, y1):
    x = [(p, r) for i, p, r in rows if y0 <= yr[i] <= y1]
    if len(x) < 8: return None
    p = np.array([a for a, _ in x]); R = np.array([a / b for a, b in x])
    return dict(n=len(R), win=np.mean(R > 0), R=R.mean(), t=R.mean() / (R.std(ddof=1) / np.sqrt(len(R)) + 1e-12), pts=p.mean(), tot=R.sum())


def cell(d): return f"{d['n']:3d} {d['win']:4.0%} {d['R']:+.2f}R (t{d['t']:+4.1f}) {d['pts']:+5.1f}pt" if d else f"{'-':>31}"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S]); days = [i for i in range(1, N) if yr[i] >= 2023]
    V = [("base",)] + [(k, d) for k in ("A", "B", "C") for d in ("any", "2pt", "0.05S", "0.10S")] + [("mu",), ("half",)]
    say("AVP 10:00 pierce - close rule and targets. Cells: trades, win, avg R (t), points a trade (1 contract).")
    say(f"{'variant':12} | {'2023-24 (choose)':^31} | {'2025-26 (judge)':^31} | {'2023-26':^31}")
    res = {}
    for v in V:
        rows = []
        for i in days:
            Z, Sd = zones(S[i]); x = day(S[i], Z, Sd, v)
            if x: rows.append((i, x[0], x[1]))
        res[v] = rows
        say(f"{' '.join(v):12} | {cell(stat(rows, yr, 2023, 2024)):31} | {cell(stat(rows, yr, 2025, 2026)):31} | {cell(stat(rows, yr, 2023, 2026)):31}")
    for fam in (("A", "B"), ("mu", "half")):
        cands = [v for v in V if v[0] in fam]
        pick = max(cands, key=lambda v: (stat(res[v], yr, 2023, 2024) or {"R": -9})["R"])
        say(f"\nbest of {'/'.join(fam)} on 2023-24: {' '.join(pick)} -> 2025-26 {cell(stat(res[pick], yr, 2025, 2026))}   vs base {cell(stat(res[('base',)], yr, 2025, 2026))}")
    say("\nC (trade the break) is a separate trade: it adds to the base only if it is positive on BOTH 2023-24 and 2025-26.")
    say("A / B / targets replace the base only if the one chosen on 2023-24 beats the base on 2025-26.")
    open(os.path.join(H, "avp_pierce3_results.txt"), "w").write("\n".join(OUT) + "\n")
