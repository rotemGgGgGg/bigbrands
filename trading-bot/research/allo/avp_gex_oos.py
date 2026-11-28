"""Pre-registered H1 / H2 (see PREREG_GEX.md). Settings are frozen; only the date window is an argument.

    python allo/avp_gex_oos.py 2026-08-01 2026-11-27     # discovery period (already seen)
    python allo/avp_gex_oos.py 2026-05-01 2026-07-31     # judgement period: run ONCE
"""
import sys, numpy as np, pandas as pd
import avp_bt2 as bt, avp_gex as gx

H, T, RATIO, COST = 30, 2.0, gx.RATIO, 1.0


def breakouts(s, lo, hi, a, b):
    c = s["c5"]; out = []
    side = -1 if c[a] < lo else (1 if c[a] > hi else 0)
    for i in range(a + 1, b - 1):
        if side == -1 and c[i] > hi: out.append((i, 1, c[i], lo - 2 * bt.TICK))
        elif side == 1 and c[i] < lo: out.append((i, -1, c[i], hi + 2 * bt.TICK))
        if c[i] < lo: side = -1
        elif c[i] > hi: side = 1
    return out


def run(s, zone_sigs, targets=None):
    """zone_sigs: list of signal lists (one per zone). One position at a time, one trade per zone."""
    cands = sorted((x + (zi,)) for zi, sigs in enumerate(zone_sigs) for x in sigs)
    used = set(); free = 0; out = []; end = bt.WIN["RTH"][1]
    for i, d, e, st, zi in cands:
        if i < free or zi in used: continue
        R = abs(e - st)
        if R <= 0: continue
        if targets is None: TT = T
        else:
            far = [abs(x - e) / R for x in targets if (x - e) * d >= 2 * R]
            TT = min(far) if far else 4.0
        tp = e + d * TT * R; res = None
        for j in range((i + 1) * 5, end):
            if (d == -1 and s["h1"][j] >= st) or (d == 1 and s["l1"][j] <= st): res = -1.0; break
            if (d == -1 and s["l1"][j] <= tp) or (d == 1 and s["h1"][j] >= tp): res = TT; break
        if res is None: j = end - 1; res = d * (s["c1"][j] - e) / R
        out.append(res - COST / R); used.add(zi); free = j // 5 + 1
    return out


def stat(r):
    r = np.array(r)
    return len(r), (r.mean() if len(r) else np.nan), (r.mean() / r.std(ddof=1) * np.sqrt(len(r)) if len(r) > 2 else np.nan)


if __name__ == "__main__":
    d0, d1 = pd.Timestamp(sys.argv[1]), pd.Timestamp(sys.argv[2])
    S = [s for s in bt.sessions() if d0 <= s["d"] <= d1]
    a, b = bt.WIN["RTH"][0] // 5, bt.WIN["RTH"][1] // 5
    lv, flip = {}, {}
    for s in S:
        try:
            _, res = gx.levels(str(s["d"].date()), 0.22); r = res.get("<=7d") or res.get("all")
            lv[s["d"]] = [x * RATIO for x in [r["put"], r["call"]] + list(r["flips"][:1])]
            if r["flips"]: flip[s["d"]] = r["flips"][0] * RATIO
        except SystemExit: pass
    S = [s for s in S if s["d"] in lv]
    print(f"{len(S)} sessions with levels, {S[0]['d'].date()} .. {S[-1]['d'].date()}")
    rng = np.random.default_rng(11)

    # H1
    h1 = sum((run(s, [breakouts(s, x - H, x + H, a, b) for x in lv[s["d"]]]) for s in S), [])
    n, m, t = stat(h1); pl = []
    for k in range(200):
        r = []
        for s in S:
            off = rng.choice([-1, 1]) * rng.uniform(150, 600)
            r += run(s, [breakouts(s, x + off - H, x + off + H, a, b) for x in lv[s["d"]]])
        pl.append(np.mean(r) if r else np.nan)
    pl = np.array(pl); p = (np.sum(pl >= m) + 1) / (np.sum(~np.isnan(pl)) + 1)
    print(f"H1 breakout at option levels : trades {n:4d}  avg {m:+.3f}R  t {t:5.2f}  | placebo mean {np.nanmean(pl):+.3f}R  p = {p:.3f}"
          f"  -> {'PASS' if m > 0 and p < 0.05 else 'fail'}")

    # H2
    days = [s for s in S if s["d"] in flip]
    def h2(labels):
        r = []
        for s, pos in zip(days, labels):
            lo, hi = s["closes"][0] - H, s["closes"][0] + H
            r += run(s, [bt.signals(s, lo, hi, a, b) if pos else breakouts(s, lo, hi, a, b)])
        return r
    lab = [s["closes"][0] > flip[s["d"]] for s in days]
    real = h2(lab); n, m, t = stat(real)
    pl = np.array([np.mean(h2(list(rng.permutation(lab)))) for _ in range(200)])
    p = (np.sum(pl >= m) + 1) / (len(pl) + 1)
    print(f"H2 gamma regime on blue zone : trades {n:4d}  avg {m:+.3f}R  t {t:5.2f}  | shuffled mean {np.nanmean(pl):+.3f}R  p = {p:.3f}"
          f"  -> {'PASS' if m > 0 and p < 0.05 else 'fail'}   (positive-gamma days {sum(lab)}/{len(lab)})")

    # H3
    def h3(shift_fn):
        r = []
        for s in S:
            off = shift_fn(); blue = s["closes"][0]; L = lv[s["d"]]
            if not any(abs(x - blue) <= 60 for x in L): continue
            lo, hi = blue + off - H, blue + off + H
            tg = [x + off for x in L] + [round((blue + off) / 100 + k) * 100 for k in range(-15, 16)]
            r += run(s, [bt.signals(s, lo, hi, a, b)], targets=tg)
        return r
    real = h3(lambda: 0.0); n, m, t = stat(real)
    pl = np.array([np.mean(x) if (x := h3(lambda: rng.choice([-1, 1]) * rng.uniform(150, 600))) else np.nan for _ in range(200)])
    p = (np.sum(pl >= m) + 1) / (np.sum(~np.isnan(pl)) + 1)
    print(f"H3 allo style (confluence)   : trades {n:4d}  avg {m:+.3f}R  t {t:5.2f}  | placebo mean {np.nanmean(pl):+.3f}R  p = {p:.3f}"
          f"  -> {'PASS' if m > 0 and p < 0.05 else 'fail'}")
