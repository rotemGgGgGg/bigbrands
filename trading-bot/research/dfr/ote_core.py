"""OTE core - the ONE place where OTE legs, fills and exits are computed. Every OTE script uses this.

Legs: zigzag on 1-minute bars from 00:00 NY (session minute 360), reversal threshold 0.25% of the previous 17:00 close.
  A leg runs from the last confirmed pivot A to the running extreme B. A new extreme starts a new (longer) leg.
Entry: a limit at `level` (0.705) of a leg of at least the threshold, filled only if price trades `thru` ticks through.
Rules that keep the backtest honest (each one fixed a real bug found on 2026-11-28/29):
  1. A leg whose A and B are in the SAME minute is never traded: inside one bar the order of high and low is unknown.
  2. A bar that reaches the limit is a FILL even if the same bar also runs past A; the stop check then decides it.
     (Before: such a bar killed the leg first, so a fill that was stopped at once in a spike was silently skipped.)
  3. The fill minute is checked for the stop (a loss if touched); the target is never taken in the fill minute.
  4. Inside any later minute the stop is checked before the target.
  5. A leg is only used once; it dies when price passes A, or when its extreme is passed while the zigzag points the
     other way.
  6. A limit only exists on the right side of the market: a long limit needs the previous minute's close ABOVE the entry
     (a short: below). If price is already through the entry when the leg is known, there is no resting order - no trade.
Session minutes: 0 = 18:00 NY, 930 = 09:30, 1305 = 15:45.
"""
import numpy as np

TH_PCT, TICK, T0 = 0.0025, 0.25, 360


def scan(s, level=0.705, thru=2, w0=930, w1=1305, eod=1305, tick=TICK):
    """All OTE fills of one session with entry minute in [w0, w1). Returns dicts: j, d, A, B, jA, jB, size, th, e."""
    h, l, c = s["h"], s["l"], s["c"]; th = TH_PCT * s["C"]; out = []
    state, piv, pivT = 0, None, None
    hi, lo, hiT, loT = h[T0], l[T0], T0, T0
    legs = {1: None, -1: None}                                       # d -> [A, B, used, jA, jB]
    for j in range(T0, eod):
        for d in (1, -1):                                            # entries use legs as they were BEFORE this bar
            g = legs[d]
            if g is None or g[2]: continue
            A, B, _, jA, jB = g; size = abs(B - A)
            if size < th: continue
            if jA == jB: g[2] = True; continue                       # rule 1
            e = B - d * level * size
            fill = (l[j] <= e - thru * tick) if d == 1 else (h[j] >= e + thru * tick)
            if fill:                                                 # rule 2: a fill first, the stop check decides later
                g[2] = True
                resting = (c[j - 1] > e) if d == 1 else (c[j - 1] < e)   # rule 6
                if resting and w0 <= j < w1: out.append(dict(j=j, d=d, A=A, B=B, jA=jA, jB=jB, size=size, th=th, e=e))
            elif (d == 1 and l[j] < A) or (d == -1 and h[j] > A):
                g[2] = True                                          # passed the origin without a fill: leg dead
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
        for d in (1, -1):                                            # rule 5
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


def exit_trade(s, j, d, e, st, tp, eod=1305):
    """Gross points and exit minute of a trade filled at minute j (rules 3 and 4). tp=None: hold to the close."""
    h, l, c = s["h"], s["l"], s["c"]
    if (d == 1 and l[j] <= st) or (d == -1 and h[j] >= st): return (st - e) * d, j
    sh, sl = h[j + 1:eod], l[j + 1:eod]
    ks = np.flatnonzero(sl <= st if d == 1 else sh >= st); ks = int(ks[0]) if len(ks) else None
    kt = None
    if tp is not None:
        kt = np.flatnonzero(sh >= tp if d == 1 else sl <= tp); kt = int(kt[0]) if len(kt) else None
    if ks is not None and (kt is None or ks <= kt): return (st - e) * d, j + 1 + ks
    if kt is not None: return (tp - e) * d, j + 1 + kt
    return (float(c[eod - 1]) - e) * d, eod - 1


def base_trade(s, ev, target_ext=0.27, stop="A", tick=TICK, eod=1305):
    """stop 'A' = 2 ticks beyond the leg origin, 'half' = half-way between entry and A. Returns (gross pts, R pts, exit minute)."""
    d, e, A, B, size = ev["d"], ev["e"], ev["A"], ev["B"], ev["size"]
    st = A - d * 2 * tick if stop == "A" else e - d * 0.5 * abs(e - A)
    tp = B + d * target_ext * size
    pts, xm = exit_trade(s, ev["j"], d, e, st, tp, eod)
    return pts, abs(e - st), xm


def one_at_a_time(rows):
    """rows sorted by entry minute within a day, each with 'j' and 'xm'; a new entry only after the last exit minute."""
    out, free = [], -1
    for r in rows:
        if r["j"] > free: out.append(r); free = r["xm"]
    return out
