"""Where did the OTE edge go? Old scan (before the 2026-11-29 audit) vs ote_core.scan on the same sessions.

Every base trade (entry 0.705, stop A - 2 ticks, target B + 0.27 x leg, NY 09:30-15:45, 1 pt cost, independent trades)
is put in one of three groups, matched by (day, entry minute, direction, A, B):
  BOTH      - found by the old and the new scan (must have identical results)
  OLD ONLY  - removed by the audit (expected: legs whose A and B are in the same minute)
  NEW ONLY  - added by the audit (expected: a fill in a bar that also passed A)
The new scan includes rule 6 (a limit only rests on the right side of the market), so trades whose entry price was already
crossed when the leg became known are in OLD ONLY too.
If n x avgR of the three groups adds up to the old and the new totals, the change is fully explained.

    python dfr/ote_diff.py
"""
import numpy as np
from dfr_zones import load
import ote_core as K
import ote_zones as OZ

TICK, EOD = 0.25, 1305


def scan_old(s, level=0.705, thru=2, w0=930, w1=1305):
    """the pre-audit logic, kept only for this comparison: leg killed before the fill check; same-minute legs traded."""
    h, l = s["h"], s["l"]; th = K.TH_PCT * s["C"]; out = []
    state, piv, pivT = 0, None, None; hi, lo, hiT, loT = h[K.T0], l[K.T0], K.T0, K.T0; legs = {1: None, -1: None}
    for j in range(K.T0, EOD):
        for d in (1, -1):
            g = legs[d]
            if g is None or g[2]: continue
            A, B, _, jA, jB = g; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * level * size
            if (d == 1 and l[j] <= e - thru * TICK) or (d == -1 and h[j] >= e + thru * TICK):
                g[2] = True
                if w0 <= j < w1: out.append(dict(j=j, d=d, A=A, B=B, jA=jA, jB=jB, size=size, th=th, e=e))
        if state == 1:
            if h[j] > hi: hi, hiT = h[j], j; legs[1] = [piv, hi, False, pivT, hiT]
            if l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        elif state == -1:
            if l[j] < lo: lo, loT = l[j], j; legs[-1] = [piv, lo, False, pivT, loT]
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
        else:
            if h[j] > hi: hi, hiT = h[j], j
            if l[j] < lo: lo, loT = l[j], j
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
            elif l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


def R(s, ev):
    pts, risk, _ = K.base_trade(s, ev, 0.27, "A", TICK, EOD)
    return pts / risk - 1.0 / risk


if __name__ == "__main__":
    S = load(); idx = [k for k, s in enumerate(S) if s["d"].year >= 2020 and k >= 20]
    groups = {"BOTH": [], "OLD ONLY": [], "NEW ONLY": []}; why_old, why_new = {}, {}; mismatch = 0
    old_tot, new_tot = [], []
    for k in idx:
        s = S[k]; O = scan_old(s); N = K.scan(s)
        key = lambda e: (e["j"], e["d"], round(float(e["A"]), 4), round(float(e["B"]), 4))
        om = {key(e): e for e in O}; nm = {key(e): e for e in N}
        for e in O: old_tot.append((s["d"].year, R(s, e)))
        for e in N: new_tot.append((s["d"].year, R(s, e)))
        for kk, e in om.items():
            if kk in nm:
                r1, r2 = R(s, e), R(s, nm[kk]); mismatch += abs(r1 - r2) > 1e-9; groups["BOTH"].append((s["d"].year, r1))
            else:
                groups["OLD ONLY"].append((s["d"].year, R(s, e)))
                pc = s["c"][e["j"] - 1]; through = (e["d"] == 1 and pc <= e["e"]) or (e["d"] == -1 and pc >= e["e"])
                w = "A and B in the same minute" if e["jA"] == e["jB"] else ("price already through the entry (rule 6)" if through else "other (leg history changed)")
                why_old[w] = why_old.get(w, 0) + 1
        for kk, e in nm.items():
            if kk not in om:
                groups["NEW ONLY"].append((s["d"].year, R(s, e)))
                l, h = s["l"][e["j"]], s["h"][e["j"]]
                passed = (e["d"] == 1 and l < e["A"]) or (e["d"] == -1 and h > e["A"])
                w = "fill bar also passed A" if passed else "other (leg history changed)"; why_new[w] = why_new.get(w, 0) + 1
    f = lambda x, a, b: (lambda v: (len(v), float(np.mean(v)) if v else float("nan"), float(np.sum(v))))([r for y, r in x if a <= y <= b])
    print(" group      |        2020-23: n    avgR      sumR |        2024-26: n    avgR      sumR")
    for g, x in (("OLD scan", old_tot), ("NEW scan", new_tot), *groups.items()):
        a, b = f(x, 2020, 2023), f(x, 2024, 2026)
        print(f" {g:10} | {a[0]:14d} {a[1]:+.3f} {a[2]:+9.0f} | {b[0]:14d} {b[1]:+.3f} {b[2]:+9.0f}")
    print(f"\n removed by the audit: {why_old}\n added by the audit:   {why_new}")
    print(f" trades in BOTH with different results: {mismatch} (must be 0)")
    ob, nb = sum(r for _, r in old_tot), sum(r for _, r in new_tot)
    both = sum(r for _, r in groups["BOTH"]); oo = sum(r for _, r in groups["OLD ONLY"]); nn = sum(r for _, r in groups["NEW ONLY"])
    print(f" check: OLD total {ob:+.1f} = BOTH {both:+.1f} + OLD ONLY {oo:+.1f}   (difference {ob - both - oo:+.4f}, must be ~0)")
    print(f"        NEW total {nb:+.1f} = BOTH {both:+.1f} + NEW ONLY {nn:+.1f}   (difference {nb - both - nn:+.4f}, must be ~0)")
