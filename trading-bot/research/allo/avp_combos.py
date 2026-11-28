"""AVP (blue zone, his counter-close mechanic) as the BASE, confirmed by each of allo's other indicators - one at a time,
then all helpful ones together. NQ 5m RTH 2011-2026, stop far side + 2 ticks, 2R, flat 15:45, cost 1 pt.
A confirmation is KEPT only if it raises the 2011-19 average R; 2020-26 judges it; placebo on the final combination.

    python allo/avp_combos.py
"""
import numpy as np
import noise_band as nb, indicators as ind, test_all as ta

HALF_BLUE = 0.0015                                   # blue zone +/- 0.15% (~45 pt at 30,000: the best width earlier)


def noise_state(D, i, t):
    """+1 above the Noise Band upper band, -1 below the lower band, 0 inside (allo's settings) at RTH minute t."""
    d, o, h, l, c, v = D[i]; op = o[0]; pc = D[i - 1][4][-1]
    sig = np.mean([np.abs(D[j][4][t - 1] / D[j][1][0] - 1) for j in range(i - 14, i)])
    up = max(op, pc) * (1 + sig); lo = min(op, pc) * (1 - sig); px = c[t - 1]
    return 1 if px > up else (-1 if px < lo else 0)


def near(ctx, i, kind, center, op, dist=0.002):
    return any(abs((lo + hi) / 2 - center) <= dist * op for lo, hi, a, b in ind.levels(ctx, i, kind))


def confirmations(ctx):
    D = ctx.D
    return {
        "Noise Band agrees (not against the fade)": lambda i, t, d, c0: noise_state(D, i, t) != -d,
        "Noise Band inside (no momentum)": lambda i, t, d, c0: noise_state(D, i, t) == 0,
        "IV Wall within 0.2% of the zone": lambda i, t, d, c0: near(ctx, i, "ivwalls", c0, D[i][1][0]),
        "Omega wall within 0.2%": lambda i, t, d, c0: near(ctx, i, "omega", c0, D[i][1][0]),
        "10AM level within 0.2%": lambda i, t, d, c0: near(ctx, i, "am10", c0, D[i][1][0]),
        "4H EQ within 0.2%": lambda i, t, d, c0: near(ctx, i, "eq4h", c0, D[i][1][0]),
        "same side as 10:00 price": lambda i, t, d, c0: ind.f_am10(ctx, i, t, d),
        "same side as 4H EQ": lambda i, t, d, c0: ind.f_eq4h(ctx, i, t, d),
        "weekly bias agrees": lambda i, t, d, c0: ind.f_weekly(ctx, i, t, d),
        "VXN above 1y median": lambda i, t, d, c0: ind.f_vxn_high(ctx, i, t, d),
        "VXN below 1y median": lambda i, t, d, c0: not ind.f_vxn_high(ctx, i, t, d),
        "opening volume high": lambda i, t, d, c0: ind.f_volume(ctx, i, t, d),
    }


def run(ctx, rule=None, shift=None, rng=None, days=None):
    D = ctx.D; out = []
    for i in (days or range(25, len(D))):
        op = D[i][1][0]; c0 = D[i - 1][4][-1]
        if shift: c0 += rng.choice([-1, 1]) * rng.uniform(0.005, 0.02) * op
        zone = [(c0 - HALF_BLUE * op, c0 + HALF_BLUE * op, 0, 390)]
        allow = None if rule is None else (lambda t, d, i=i, c0=c0: rule(i, t, d, c0))
        out += [(D[i][0].year, r) for r in ta.trades(D[i], zone, "fade", allow)]
    return out


def st(r, a, b):
    x = np.array([v for y, v in r if a <= y <= b])
    return (len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 10 else (len(x), np.nan, np.nan)


if __name__ == "__main__":
    D = nb.days(); ctx = ind.Ctx(D)
    base = run(ctx); b_is, b_oos = st(base, 2011, 2019), st(base, 2020, 2026)
    print("AVP blue-zone fade + one confirmation        |  2011-19: n  avgR     t   |  2020-26: n  avgR     t")
    print(f"  {'AVP alone':42} | {b_is[0]:5d} {b_is[1]:+.3f} {b_is[2]:5.2f} | {b_oos[0]:5d} {b_oos[1]:+.3f} {b_oos[2]:5.2f}")
    kept = []
    for name, f in confirmations(ctx).items():
        r = run(ctx, f); a, b = st(r, 2011, 2019), st(r, 2020, 2026)
        keep = a[0] >= 100 and a[1] > b_is[1]
        if keep: kept.append(f)
        print(f"  {name:42} | {a[0]:5d} {a[1]:+.3f} {a[2]:5.2f} | {b[0]:5d} {b[1]:+.3f} {b[2]:5.2f}  {'KEEP' if keep else ''}", flush=True)
    if kept:
        allf = lambda i, t, d, c0: all(f(i, t, d, c0) for f in kept)
        r = run(ctx, allf); a, b = st(r, 2011, 2019), st(r, 2020, 2026)
        rng = np.random.default_rng(3); oos = [i for i in range(25, len(D)) if D[i][0].year >= 2020]
        pl = np.array([np.nanmean([v for y, v in run(ctx, allf, True, rng, oos)] or [np.nan]) for _ in range(30)])
        p = (np.sum(pl >= b[1]) + 1) / (np.sum(~np.isnan(pl)) + 1)
        print(f"  {'AVP + ALL KEPT':42} | {a[0]:5d} {a[1]:+.3f} {a[2]:5.2f} | {b[0]:5d} {b[1]:+.3f} {b[2]:5.2f}  placebo p {p:.2f}")
