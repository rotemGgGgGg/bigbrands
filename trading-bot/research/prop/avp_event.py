"""Do AVP zones show reversals? An event study - no entry, stop or target, just the claim itself.
AVP = the user's calibrated ladder (mu = yesterday's 18:00->16:00 VWAP, S = 0.59 x mean VWAP sigma of 3 sessions,
zones mu +- k S +- 0.10 S, k = 1..3; blue = previous close x (1 +- 0.0011)).
Event = the first touch of a zone in the day (09:30-15:30 NY), approached from one side (the minute before is outside).
Question, from two reference points:
  TOUCH   from the near edge at the touch: does price go X in the REVERSAL direction before X in the continuation?
  PIERCE  after price trades through the whole zone (within 30 min of the touch), from the far edge: X back the
          reversal way before X further?
X = 0.10 S / 0.20 S / 0.40 S (~8 / 16 / 32 pts at today's S). The touch minute itself is skipped; a minute that hits both
sides counts for neither. Horizon 90 min. NOTE: by the time the touch minute closes, price is already inside the zone,
so even random prices give ~40%, not 50% (dry run) - the DIFFERENCE vs moved zones is the measure, not 50%.
CONTROL: the same events at MOVED zones (every zone shifted 0.3-0.7 S up or down at random, 10 runs).
AVP shows reversals only if real > 50% AND real > moved zones, in every period.
Split by period, time of the touch (incl. the 09:45-10:05 window), zone type.
    python prop\\avp_event.py     (~10-30 min)  -> prop\\avp_event_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones, J
R0, R1530, R16 = J(9, 30), J(15, 30), J(16, 0)
XS = (0.10, 0.20, 0.40)
BUCKETS = [("09:30-09:45", J(9, 30), J(9, 45)), ("09:45-10:05", J(9, 45), J(10, 5)), ("10:05-11:00", J(10, 5), J(11, 0)),
           ("11:00-13:00", J(11, 0), J(13, 0)), ("13:00-15:30", J(13, 0), J(15, 30))]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def race(h, l, j0, ref, rev, x):
    """rev = -1: reversal is down. -> 1 reversal first, 0 continuation first, None neither / both in one minute"""
    for j in range(j0, min(j0 + 90, R16)):
        dn, up = l[j] <= ref - x, h[j] >= ref + x
        if dn and up: return None
        if dn or up: return 1 if (dn and rev == -1) or (up and rev == 1) else 0
    return None


def events(s, Z, S):
    h, l, c = s["h"], s["l"], s["c"]; out = []
    for name, (lo, hi) in Z.items():
        kind = name[:2] if name != "B" else "B"
        for m in range(R0, R1530):
            if h[m] >= lo and l[m] <= hi:
                pc = c[m - 1]
                if lo <= pc <= hi: break
                rev = -1 if pc < lo else 1; near, far = (lo, hi) if rev == -1 else (hi, lo)
                rec = dict(kind=kind, m=m, touch=[race(h, l, m + 1, near, rev, x * S) for x in XS], pierce=[None] * len(XS))
                for k in range(m, min(m + 30, R1530)):
                    if (h[k] > far) if rev == -1 else (l[k] < far):
                        rec["pierce"] = [race(h, l, k + 1, far, rev, x * S) for x in XS]; break
                out.append(rec); break
    return out


def collect(S, days, shift=None):
    ev = []
    for i in days:
        Z, Sd = zones(S[i], shift)
        for e in events(S[i], Z, Sd): e["i"] = i; ev.append(e)
    return ev


def rate(ev, ref, xi):
    v = [e[ref][xi] for e in ev if e[ref][xi] is not None]
    return (np.mean(v), len(v)) if len(v) >= 20 else (np.nan, len(v))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S])
    PER = [("2011-18", 2011, 2018), ("2019-22", 2019, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
    days = [i for i in range(1, N)]
    say(f"AVP reversal event study. Days {N} ({S[0]['d']:%Y-%m-%d} .. {S[-1]['d']:%Y-%m-%d}).")
    real = collect(S, days)
    moved = [collect(S, days, np.random.default_rng(300 + r)) for r in range(10)]
    say(f"Events (first zone touches): real {len(real)}; moved zones {np.mean([len(m) for m in moved]):.0f} per run.")
    say("\nCells: % reversal first (real) | moved zones mean | difference   [n real]   - judge the difference, not 50%")

    def table(title, sel):
        say(f"\n== {title}")
        say(f"   {'':22}" + "".join(f"{f'X = {x:.2f} S':^34}" for x in XS))
        for ref in ("touch", "pierce"):
            for lab, y0, y1 in PER:
                cells = []
                for xi in range(len(XS)):
                    r, n = rate([e for e in real if y0 <= yr[e["i"]] <= y1 and sel(e)], ref, xi)
                    mv = np.nanmean([rate([e for e in mm if y0 <= yr[e["i"]] <= y1 and sel(e)], ref, xi)[0] for mm in moved])
                    cells.append(f"{r:5.1%} | {mv:5.1%} | {r - mv:+5.1%} [{n:4d}]  " if n >= 20 else f"{'-':^34}")
                say(f"   {ref:6} {lab:15}" + "".join(cells))

    table("ALL zones, all times", lambda e: True)
    for lab, a, b in BUCKETS: table(f"ALL zones, touch {lab}", lambda e, a=a, b=b: a <= e["m"] < b)
    for kind in ("L1", "L2", "L3", "B"): table(f"zone {kind}, all times", lambda e, k=kind: e["kind"] == k)
    table("zone L1, touch 09:45-10:05", lambda e: e["kind"] == "L1" and J(9, 45) <= e["m"] < J(10, 5))
    say("\nRead: AVP shows reversals where 'real' is above the moved zones (difference > 0) in every period (random prices: ~0).")
    say("A difference of +3% or more with n in the hundreds, the same sign in all four periods, is worth building a trade on.")
    open(os.path.join(H, "avp_event_results.txt"), "w").write("\n".join(OUT) + "\n")
