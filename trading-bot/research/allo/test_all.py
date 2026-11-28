"""Test every rebuilt indicator of allo's chart, alone and as filters on Noise Band (NQ 1-minute, 2011-2026).

PART A - each level type alone (blue, IV Walls, Omega walls, 10AM Dist, 4H EQ):
  fade  = AVP counter-close (pop into the zone, opposing 5m candle closes back out), stop far side + 2 ticks, 2R
  break = 5m close through the zone from the other side, stop far side, 2R
  flat 15:45, cost 1 pt; 2011-2019 vs 2020-2026; placebo on 2020-26: zones shifted by random +/-0.5..2% of the open.
PART B - Noise Band (allo's settings) with one filter at a time. A filter is KEPT only if it raises the 2011-2019 Sharpe;
  2020-2026 is shown to judge it. Then all kept filters together.

    python multi/vxn.py        (once, free VXN history for IV Walls and the volatility filter)
    python allo/test_all.py
"""
import numpy as np, pandas as pd
import noise_band as nb, indicators as ind

TICK, T, COST = 0.25, 2.0, 1.0


def bars5(day):
    d, o, h, l, c, v = day
    return o[::5], h.reshape(78, 5).max(1), l.reshape(78, 5).min(1), c[4::5]


def trades(day, zones, mode, allow=None):
    o5, h5, l5, c5 = bars5(day); h1, l1, c1 = day[2], day[3], day[4]
    cands = []
    for zi, (lo, hi, a, b) in enumerate(zones):
        a5, b5 = a // 5, min(b // 5, 75)
        if b5 - a5 < 3: continue
        side = -1 if c5[a5] < lo else (1 if c5[a5] > hi else 0); touch = None
        for i in range(a5 + 1, b5):
            if mode == "fade":
                if side == -1:
                    if touch is None and h5[i] >= lo: touch = i
                    if touch is not None and touch < i and c5[i] < lo and c5[i] < o5[i]: cands.append((i, -1, c5[i], hi + 2 * TICK, zi)); touch = None
                elif side == 1:
                    if touch is None and l5[i] <= hi: touch = i
                    if touch is not None and touch < i and c5[i] > hi and c5[i] > o5[i]: cands.append((i, 1, c5[i], lo - 2 * TICK, zi)); touch = None
            else:
                if side == -1 and c5[i] > hi: cands.append((i, 1, c5[i], lo - 2 * TICK, zi))
                elif side == 1 and c5[i] < lo: cands.append((i, -1, c5[i], hi + 2 * TICK, zi))
            if c5[i] < lo:
                if side != -1: touch = None
                side = -1
            elif c5[i] > hi:
                if side != 1: touch = None
                side = 1
    out = []; used = set(); free = 0
    for i, d, e, st, zi in sorted(cands):
        if i < free or zi in used: continue
        if allow is not None and not allow(i * 5 + 5, d): continue
        R = abs(e - st)
        if R <= 0: continue
        tp = e + d * T * R; res = None
        for j in range((i + 1) * 5, 375):
            if (d == -1 and h1[j] >= st) or (d == 1 and l1[j] <= st): res = -1.0; break
            if (d == -1 and l1[j] <= tp) or (d == 1 and h1[j] >= tp): res = T; break
        if res is None: j = 374; res = d * (c1[j] - e) / R
        out.append(res - COST / R); used.add(zi); free = j // 5 + 1
    return out


def st(r):
    r = np.array(r)
    if len(r) < 10: return len(r), np.nan, np.nan
    return len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r))


def part_a(ctx):
    D = ctx.D; rng = np.random.default_rng(5)
    print("\nPART A - each level alone (avg R per trade, t)      2011-2019          |       2020-2026          | placebo 20-26")
    for kind in ("blue", "ivwalls", "omega", "am10", "eq4h"):
        Z = {i: ind.levels(ctx, i, kind) for i in range(25, len(D))}
        for mode in ("fade", "break"):
            res = {i: trades(D[i], Z[i], mode) for i in Z}
            a = st(sum((res[i] for i in Z if D[i][0].year <= 2019), []))
            b = st(sum((res[i] for i in Z if D[i][0].year >= 2020), []))
            oos = [i for i in Z if D[i][0].year >= 2020]; pl = []
            for k in range(20):
                r = []
                for i in oos:
                    op = D[i][1][0]; off = rng.choice([-1, 1]) * rng.uniform(0.005, 0.02) * op
                    r += trades(D[i], [(lo + off, hi + off, x, y) for lo, hi, x, y in Z[i]], mode)
                pl.append(np.mean(r) if r else np.nan)
            pl = np.array(pl); p = (np.sum(pl >= b[1]) + 1) / (np.sum(~np.isnan(pl)) + 1)
            print(f"  {kind:8} {mode:5} | n {a[0]:5d} {a[1]:+.3f}R t {a[2]:5.2f} | n {b[0]:5d} {b[1]:+.3f}R t {b[2]:5.2f} | p {p:.2f}", flush=True)


def sharpe(r):
    x = r.pts / r.open; return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan


def part_b(ctx):
    D = ctx.D; base = nb.run(D, "allo", start=25)
    def split(r): return sharpe(r[r.index.year <= 2019]), sharpe(r[r.index.year >= 2020]), int(r.n.sum())
    b0 = split(base)
    print(f"\nPART B - Noise Band (allo settings) + one filter      Sharpe 2011-19 | Sharpe 2020-26 | trades")
    print(f"  {'no filter':24} {b0[0]:14.2f} | {b0[1]:14.2f} | {b0[2]}")
    kept = []
    for name, f in ind.FILTERS.items():
        r = nb.run(D, "allo", start=25, allow=lambda i, t, d, f=f: f(ctx, i, t, d)); s = split(r)
        keep = s[0] > b0[0]
        if keep: kept.append(f)
        print(f"  {name:24} {s[0]:14.2f} | {s[1]:14.2f} | {s[2]:6d}   {'KEEP (better 2011-19)' if keep else 'drop'}", flush=True)
    if kept:
        r = nb.run(D, "allo", start=25, allow=lambda i, t, d: all(f(ctx, i, t, d) for f in kept)); s = split(r)
        print(f"  {'ALL KEPT FILTERS':24} {s[0]:14.2f} | {s[1]:14.2f} | {s[2]:6d}   <- judged on 2020-26")


if __name__ == "__main__":
    D = nb.days(); ctx = ind.Ctx(D)
    print(f"{len(D)} RTH days {D[0][0].date()} .. {D[-1][0].date()}; VXN days {len(ctx.v)}", flush=True)
    part_b(ctx); part_a(ctx)
