"""MMXM v2 - the author's model as both lessons describe it, on one timeframe at a time (1 / 2 / 3 / 5 min).

Lesson 1 (entry model) + lesson 2 (bias and continuation):
  - structure shift: a bar BODY closes beyond the last confirmed swing point (fractal) -> MSS / BOS
  - displacement: the leg into that close left at least one FVG
  - entry: limit at the FVG nearest to the broken level, on the far side of it (long: the nearest gap BELOW the level;
    none below -> the nearest above). He also joins every later break of structure in the trend (BOS) the same way.
  - stop beyond candle #1 of that gap; he trades it with limits, so the fill is the first touch after the break bar
  - option 'sweep': the leg must first take the opposite swing (liquidity) - the full MMXM; without it = any BOS
Output: signals (fill minute, entry price, side, stop) for matcher2-style scoring against his trades.
"""
import numpy as np


def tf_bars(x, tf):
    g = (x.index // tf) * tf
    b = x.groupby(g).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    b["end"] = b.index + tf - 1
    return b


def signals(x, tf, frac=1, sweep=False, edge="near", wait=30):
    b = tf_bars(x, tf); o, h, l, c, en = b.o.values, b.h.values, b.l.values, b.c.values, b.end.values
    n = len(b); out = []
    for d in (1, -1):
        H, L = (h, l) if d == 1 else (-l, -h)
        O, C = (o, c) if d == 1 else (-o, -c)
        last_brk = -1
        for k in range(2 * frac + 2, n):
            # last swing high confirmed before bar k (needs `frac` bars after it, all before k)
            sh = [j for j in range(max(frac, k - 60), k - frac) if H[j] >= H[j - frac:j].max() and H[j] >= H[j + 1:j + frac + 1].max()]
            if not sh: continue
            j = sh[-1]; lvl = H[j]
            if not (max(O[k], C[k]) > lvl and max(O[k - 1], C[k - 1]) <= lvl) or j <= last_brk: continue
            lo_leg = int(np.argmin(L[j:k + 1])) + j                       # the low of the leg before the break
            if sweep:
                sl = [i for i in range(max(frac, j - 60), j) if L[i] <= L[i - frac:i].min() and L[i] <= L[i + 1:i + frac + 1].min()]
                if not sl or not L[lo_leg] < L[sl[-1]]: continue           # the leg took the previous swing low first
            G = [(m, H[m - 2], L[m], L[m - 2]) for m in range(lo_leg + 2, k + 1) if L[m] > H[m - 2]]   # bullish gaps in the leg
            if not G: continue                                              # no displacement
            below = [g for g in G if g[2] <= lvl]
            g = max(below, key=lambda g: g[2]) if below else min(G, key=lambda g: g[1])
            e = g[2] if edge == "near" else (g[1] + g[2]) / 2
            st = g[3]
            if e - st < 2: continue
            last_brk = j
            seg = x.loc[en[k] + 1: en[k] + wait * tf]
            lo = seg.l.values if d == 1 else -seg.h.values
            hit = np.flatnonzero(lo <= e)
            if len(hit): out.append((int(seg.index[hit[0]]), d * e, d, d * st))
    return sorted(out)
