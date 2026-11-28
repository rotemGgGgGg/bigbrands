"""[Superseded by ote_core.py for fills/exits: this early test fills on a touch and drops same-bar fill+stop cases.
Its conclusion - zones add nothing to OTE - was confirmed with ote_core in ote_mega.py PART B.]
OTE x zones: does an OTE retracement (0.62-0.79) react differently when the OTE band overlaps a zone?

Legs  : zigzag on 1-minute bars from 00:00 to 15:45 NY, reversal threshold 0.25% of price. A leg A -> B (A = last
        confirmed pivot, B = extreme since) counts once it is >= 0.25%. It stays valid until price passes A or B.
Event : first touch of the 0.705 level of a valid leg (the leg's OTE band = 0.62-0.79). Entry at 0.705, one event per leg.
Zone  : the OTE band [0.62, 0.79] overlaps blue (prev 17:00 close +/- 0.15%), DFR (Asia 21:00-00:00 high/low and
        extensions 1, 2, 2.5, 4 ranges), ladder L1/L2/L3 (VWAP(D-1,16:00) +/- k*S, half 0.1*S), else none.
Metrics (cost 1 pt each, flat 15:45):
  bracket : +/- 0.25 x leg from the entry, bounce first = +1, break first = -1   (50% bounce = no relation)
  ote_B   : stop at A (leg origin), target B (the leg extreme)                  (~2.4R)
  ote_ext : stop at A, target B + 0.27 x leg                                    (~3.3R)
Selection on 2011-19 among real zones (>= 100 events), judged once on 2020-26, placebo with zones moved 150-600 pt.

    python dfr/ote_zones.py       (~5-10 minutes)
"""
import itertools, numpy as np
from dfr_zones import load, zones

TH, COST, T0, T1, A0, A1 = 0.0025, 1.0, 360, 1305, 180, 360
ZT = ("blue", "DFR", "L1", "L2", "L3", "none")
MET = ("bracket", "ote_B", "ote_ext")


def zone_type(s, Z, dfr, lo, hi):
    if any(a <= hi and b >= lo for a, b in Z["blue"]): return "blue"
    if any(lo <= x <= hi for x in dfr): return "DFR"
    for n in ("L1", "L2", "L3"):
        if any(a <= hi and b >= lo for a, b in Z[n]): return n
    return "none"


def outcome(h, l, c, j0, d, e, st, tp):
    R = abs(e - st)
    if R <= 0: return None
    for j in range(j0, T1):
        hs = (l[j] <= st) if d == 1 else (h[j] >= st)
        ht = (h[j] >= tp) if d == 1 else (l[j] <= tp)
        if hs: return -1.0 - COST / R                          # stop first if both in the same minute
        if ht: return (tp - e) * d / R - COST / R
    return (c[T1 - 1] - e) * d / R - COST / R


def events(s, off=0.0):
    h, l, c = s["h"], s["l"], s["c"]
    aH, aL = h[A0:A1].max(), l[A0:A1].min(); R = aH - aL
    dfr = [aH + off, aL + off] + [aH + off + k * R for k in (1, 2, 2.5, 4)] + [aL + off - k * R for k in (1, 2, 2.5, 4)]
    Z = zones(s, off); th = TH * s["C"]; out = []
    state, piv = 0, None                                        # state +1 up / -1 down; piv = last confirmed pivot
    hi, lo = h[T0], l[T0]
    legs = {1: None, -1: None}                                  # d -> [A, B, used]
    for j in range(T0, T1):
        for d in (1, -1):                                       # event check with the legs as they were before this bar
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A):
                g[2] = True; continue                               # passed the origin: leg dead
            e = B - d * 0.705 * size
            if (d == 1 and l[j] <= e) or (d == -1 and h[j] >= e):
                g[2] = True
                band = sorted((B - d * 0.62 * size, B - d * 0.79 * size))
                zt = zone_type(s, Z, dfr, band[0], band[1])
                X = 0.25 * size
                res = [outcome(h, l, c, j + 1, d, e, e - d * X, e + d * X),
                       outcome(h, l, c, j + 1, d, e, A - d * 0.5, B),
                       outcome(h, l, c, j + 1, d, e, A - d * 0.5, B + d * 0.27 * size)]
                if None not in res: out.append((zt, *res))
        # zigzag update (after the event check)
        if state == 1:
            if h[j] > hi:
                hi = h[j]; legs[1] = [piv, hi, False]               # new extreme = a new, longer leg
            if l[j] <= hi - th:                                     # pivot high confirmed
                state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        elif state == -1:
            if l[j] < lo:
                lo = l[j]; legs[-1] = [piv, lo, False]
            if h[j] >= lo + th:                                     # pivot low confirmed
                state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
        else:
            hi, lo = max(hi, h[j]), min(lo, l[j])
            if h[j] >= lo + th: state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
            elif l[j] <= hi - th: state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        for d in (1, -1):                                           # a leg whose extreme was passed while not active is dead
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


def stat(x):
    x = np.asarray(x)
    if len(x) < 2: return len(x), np.nan, np.nan, np.nan
    return len(x), 100 * (x > 0).mean(), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


if __name__ == "__main__":
    S = load(); print(f"{len(S)} sessions {S[0]['d'].date()} .. {S[-1]['d'].date()}", flush=True)
    E = [(s["d"].year, e) for s in S for e in events(s)]
    print(f"{len(E)} OTE touches\n")
    print(" zone  metric   |  2011-19:  n   win%   avgR     t  |  2020-26:  n   win%   avgR     t")
    rows = []
    for zt, (mi, m) in itertools.product(ZT, enumerate(MET)):
        a = stat([e[1 + mi] for y, e in E if y <= 2019 and e[0] == zt]); b = stat([e[1 + mi] for y, e in E if y >= 2020 and e[0] == zt])
        rows.append((zt, m, a, b))
        print(f" {zt:5} {m:8} | {a[0]:6d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:6.2f}  | {b[0]:6d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:6.2f}", flush=True)
    print(f"\nPositive in 2020-26 with t >= 2: {sum(1 for r in rows if r[3][0] >= 30 and r[3][3] >= 2)} of {len(rows)} (chance alone ~{len(rows) * 0.025:.1f})")
    ok = [r for r in rows if r[0] != "none" and r[2][0] >= 100 and np.isfinite(r[2][2])]
    if not ok: print("no zone cell with >= 100 events in 2011-19"); raise SystemExit
    zt, m, a, b = max(ok, key=lambda r: r[2][2])
    print(f"BEST ON 2011-19: OTE in {zt}, {m}: 2011-19 {a[2]:+.3f}R t {a[3]:.2f} (n {a[0]})  ->  2020-26 {b[2]:+.3f}R t {b[3]:.2f} (n {b[0]})")
    if b[0] >= 100 and b[2] > 0 and b[3] >= 3.0:
        rng = np.random.default_rng(6); mi = MET.index(m); oos = [s for s in S if s["d"].year >= 2020]; pl = []
        for _ in range(30):
            r = [e[1 + mi] for s in oos for e in events(s, rng.choice([-1, 1]) * rng.uniform(150, 600)) if e[0] == zt]
            pl.append(np.mean(r) if r else np.nan)
        pl = np.array(pl); p = (np.sum(pl >= b[2]) + 1) / (np.sum(np.isfinite(pl)) + 1)
        print(f"PLACEBO (zones moved at random): mean {np.nanmean(pl):+.3f}R, p = {p:.3f} -> {'PASS' if p < 0.05 else 'fail'}")
    else:
        print("-> fails before the placebo (needs 2020-26 t >= 3.0 and >= 100 events)")
