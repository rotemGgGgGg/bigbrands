"""MMXM (ICT Market Maker Model) on 5-minute NQ, as the author describes it in his YouTube lesson (transcript, 2026-12-02):
  1. price reacts from a big gap (weekly / daily / 4H FVG; a 1H gap for continuation)      [context - not used here yet]
  2. inside the zone: a stop run - price takes the low that started a meaningful up-leg (long) / the high (short)
  3. turtle soup or SMT                                                                      [SMT needs ES - not used yet]
  4. displacement: a strong move the other way that opens FVGs
  5. MSS: a 5-minute candle BODY closes beyond the last swing point of the leg that took the liquidity
  6. back to the FVG: limit at the nearest FVG on the far side of the MSS level (long: the nearest one BELOW it; none
     below -> the nearest above). Stop beyond candle #1 of that FVG.
Swing point = 5-minute fractal (a high above the 2 bars on each side). 'Meaningful leg' = the swing that was swept made
a move of at least LEG points afterwards (not 2-3 candles).
This file is the detector only; botnq/match.py lines it up with the author's published trades.
"""
import numpy as np

LEG, LOOK, MSS_MAX, FILL_MAX = 25.0, 36, 12, 24          # points, 5m bars back for swings, bars sweep->MSS, bars MSS->fill


def bars5(o, h, l, c, t):
    """1-minute arrays (t = minute labels) -> 5-minute arrays aligned on t % 5 == 0."""
    k = len(c) // 5 * 5
    r = lambda a: a[:k].reshape(-1, 5)
    return r(o)[:, 0], r(h).max(1), r(l).min(1), r(c)[:, -1], [t[i] for i in range(0, k, 5)]


def swings(h, l, i0, i1):
    """fractal swing highs / lows with index in [i0, i1) (needs 2 bars each side, known 2 bars later)."""
    H = [j for j in range(max(i0, 2), min(i1, len(h) - 2)) if h[j] > max(h[j - 2], h[j - 1]) and h[j] >= max(h[j + 1], h[j + 2])]
    L = [j for j in range(max(i0, 2), min(i1, len(l) - 2)) if l[j] < min(l[j - 2], l[j - 1]) and l[j] <= min(l[j + 1], l[j + 2])]
    return H, L


def fvgs(h, l, a, b, d):
    """FVGs whose 3rd candle closes in [a, b]: d=+1 bullish (l[k] > h[k-2]) -> (k, bottom, top, candle1 low)."""
    out = []
    for k in range(max(a, 2), b + 1):
        if d == 1 and l[k] > h[k - 2]: out.append((k, h[k - 2], l[k], l[k - 2]))
        if d == -1 and h[k] < l[k - 2]: out.append((k, h[k], l[k - 2], h[k - 2]))
    return out


def signals(o, h, l, c, start=0, end=None):
    """-> list of dicts (d, sweep bar, mss bar, entry, stop, fvg bar). Long and short, every setup in [start, end)."""
    end = end or len(c); out = []
    for d in (1, -1):
        hh, ll = (h, l) if d == 1 else (-l, -h)                  # mirror: a short is a long on the negated chart
        oo, cc = (o, c) if d == 1 else (-o, -c)
        for s in range(max(start, 4), end):
            Hs, Ls = swings(hh, ll, s - LOOK, s - 1)
            Ls = [j for j in Ls if j + 2 <= s - 1 and hh[j:s].max() - ll[j] >= LEG]        # a meaningful leg came off it
            if not Ls or not ll[s] < ll[Ls[-1]] or ll[s] > ll[Ls[-1] + 1:s].min(): continue   # s takes that low, first
            Hd = [j for j in Hs if j > Ls[-1] and j + 2 <= s]
            if not Hd: continue
            lvl = hh[Hd[-1]]                                                                  # last swing high of the down-leg
            m = next((k for k in range(s + 1, min(s + 1 + MSS_MAX, end)) if max(oo[k], cc[k]) > lvl), None)
            if m is None or ll[s + 1:m + 1].min() < ll[s]: continue                          # body above it, sweep low holds
            G = fvgs(hh, ll, s + 1, m, 1)
            if not G: continue                                                               # no displacement
            below = [g for g in G if g[2] <= lvl]
            g = max(below, key=lambda g: g[2]) if below else min(G, key=lambda g: g[1])
            e, st = g[2], g[3]
            if e - st < 4: continue
            f = next((k for k in range(m + 1, min(m + 1 + FILL_MAX, end)) if ll[k] <= e), None)
            out.append(dict(d=d, sweep=s, mss=m, fvg=g[0], fill=f, entry=d * e, stop=d * st))
    return sorted(out, key=lambda x: x["mss"])
