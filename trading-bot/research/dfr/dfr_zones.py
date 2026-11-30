"""DFR x AVP zones: does a DFR level react differently when it sits INSIDE an AVP zone?

DFR  : Asia range 21:00-00:00 NY (H, L, R = H - L); levels U_k = H + k*R, D_k = L - k*R, k = 1, 2, 2.5, 4.
Zones: blue = previous 17:00 close +/- 0.15%; ladder L1/L2/L3 = VWAP(D-1, 16:00) +/- k*S, half-height 0.1*S.
Cell  : level k x zone type (blue / L1 / L2 / L3 / none = the level is in no zone at all).
Event : first touch of the level between 00:00 and 15:45 (the level must be on the far side of price at 00:00).
Bracket from the level, X = 0.5*R or 1.0*R: BOUNCE if price comes back X first, BREAK if it goes X further first;
neither by 15:45 -> marked to the 15:45 close. Fade result in R = +1 / -1 / partial, minus 1 pt cost; break = the opposite.
Selection on 2011-19 (best cell, fade or break, >= 100 events), judged once on 2020-26, plus placebo (zones moved
150-600 pt at random). Pass = 2020-26 t >= 3.0, >= 100 events, placebo p < 0.05.

    python dfr/dfr_zones.py       (~5-10 minutes)
"""
import os, itertools, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
SYMBOL = os.environ.get("EDGE_SYMBOL", "NQ").upper()      # NQ (default), ES, YM, RTY - set EDGE_SYMBOL to switch market
COST, HP, K = 1.0, 0.0015, (1.0, 2.0, 2.5, 4.0)
ZT = ("blue", "L1", "L2", "L3", "none")
A0, A1, T0, T1 = 180, 360, 360, 1305           # session minutes (18:00 = 0): Asia 21:00-00:00, trade 00:00-15:45


def load():
    z = np.load(DATA + f"databento/{SYMBOL}.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k] for k in "ohlcv"}, index=t)
    df["sess"] = (df.index + pd.Timedelta(hours=6)).normalize()
    S, prev, hist = [], None, []
    for d, g in df.groupby("sess"):
        if len(g) < 600 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=1380, freq="1min"))
        r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        o, h, l, c, v = (r[k].values.astype(float) for k in "ohlcv"); v = np.nan_to_num(v)
        tp = (h + l + c) / 3; vv = v[:1320]
        if vv.sum() <= 0: vv = np.ones_like(vv)          # no volume (HistData ES proxy): time-weighted VWAP
        vw = (tp[:1320] * vv).sum() / max(vv.sum(), 1); sg = np.sqrt((vv * (tp[:1320] - vw) ** 2).sum() / max(vv.sum(), 1))
        if prev is not None and len(hist) >= 3:
            S.append(dict(d=d, o=o.astype(np.float32), v=v.astype(np.float32), h=h.astype(np.float32), l=l.astype(np.float32), c=c.astype(np.float32),
                          C=prev[0], M=prev[1], Sx=1.10 * np.mean(hist[-3:])))
        prev = (g.c.iloc[-1], vw); hist.append(sg)
    return S


def zones(s, off):
    C = s["C"] + off; M = s["M"] + off; Sx = s["Sx"]; H = HP * s["C"]; h = 0.1 * Sx
    out = {"blue": [(C - H, C + H)]}
    for k in (1, 2, 3): out[f"L{k}"] = [(M + k * Sx - h, M + k * Sx + h), (M - k * Sx - h, M - k * Sx + h)]
    return out


def events(s, off=0.0):
    """-> list of (k, zone type, fade result at X=0.5R, fade result at X=1R)"""
    h, l, c = s["h"], s["l"], s["c"]
    aH, aL = h[A0:A1].max(), l[A0:A1].min(); R = aH - aL
    if R <= 0: return []
    Z = zones(s, off); p0 = c[A1 - 1]; out = []
    for k, side in itertools.product(K, (1, -1)):
        lv = aH + k * R if side == 1 else aL - k * R
        if (side == 1 and p0 >= lv) or (side == -1 and p0 <= lv): continue
        hit = np.nonzero(h[T0:T1] >= lv)[0] if side == 1 else np.nonzero(l[T0:T1] <= lv)[0]
        if not len(hit): continue
        m = T0 + hit[0]
        zt = next((n for n in ("blue", "L1", "L2", "L3") if any(lo <= lv <= hi for lo, hi in Z[n])), "none")
        res = []
        for X in (0.5 * R, 1.0 * R):
            back, fwd = lv - side * X, lv + side * X; r = None
            for j in range(m + 1, T1):
                b = (l[j] <= back) if side == 1 else (h[j] >= back)
                f = (h[j] >= fwd) if side == 1 else (l[j] <= fwd)
                if b and f: r = 0.0; break                         # same minute: unknown order -> flat
                if b: r = 1.0; break
                if f: r = -1.0; break
            if r is None: r = float(np.clip(side * (lv - c[T1 - 1]) / X, -1, 1))
            res.append(r - COST / X)
        out.append((k, zt, res[0], res[1], COST / (0.5 * R), COST / R))
    return out


def stat(x):
    x = np.asarray(x)
    if len(x) < 2: return len(x), np.nan, np.nan
    return len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


if __name__ == "__main__":
    S = load(); print(f"{len(S)} sessions {S[0]['d'].date()} .. {S[-1]['d'].date()}", flush=True)
    E = [(s["d"].year, e) for s in S for e in events(s)]
    rows = []
    print("\nBOUNCE RATE at the first touch (50% = no relation). fade avgR after 1 pt cost; break = -(fade) - 2*cost")
    print(" level zone  |  2011-19: n  bounce%  fade R  t     |  2020-26: n  bounce%  fade R  t      (X = 0.5 x Asia range)")
    for k, zt in itertools.product(K, ZT):
        for xi in (0, 1):
            a = [e[2 + xi] for y, e in E if y <= 2019 and e[0] == k and e[1] == zt]
            b = [e[2 + xi] for y, e in E if y >= 2020 and e[0] == k and e[1] == zt]
            ca = [e[4 + xi] for y, e in E if y <= 2019 and e[0] == k and e[1] == zt]
            cb = [e[4 + xi] for y, e in E if y >= 2020 and e[0] == k and e[1] == zt]
            for play in ("fade", "break"):
                ra = a if play == "fade" else [-(r + cc) - cc for r, cc in zip(a, ca)]
                rb = b if play == "fade" else [-(r + cc) - cc for r, cc in zip(b, cb)]
                rows.append(dict(k=k, zt=zt, X=("0.5R", "1R")[xi], play=play, IS=stat(ra), OOS=stat(rb)))
            if xi == 0:
                bo = lambda x, cc: 100 * np.mean([(r + c_) > 0 for r, c_ in zip(x, cc)]) if x else np.nan
                ia, ib = stat(a), stat(b)
                print(f"  -{k:<4} {zt:5} | {ia[0]:5d}  {bo(a, ca):5.1f}  {ia[1]:+.3f} {ia[2]:5.2f}  | {ib[0]:5d}  {bo(b, cb):5.1f}  {ib[1]:+.3f} {ib[2]:5.2f}", flush=True)
    ok = [r for r in rows if r["zt"] != "none" and r["IS"][0] >= 100 and np.isfinite(r["IS"][1])] or [r for r in rows if r["IS"][0] >= 2]
    best = max(ok, key=lambda r: r["IS"][1])
    print(f"\n{len(rows)} cells (level x zone x bracket x fade/break). Positive in 2020-26 with t >= 2: "
          f"{sum(1 for r in rows if r['OOS'][0] >= 30 and r['OOS'][2] >= 2)}  (chance alone ~{len(rows) * 0.025:.0f})")
    print(f"BEST ON 2011-19: level -{best['k']} in {best['zt']}, X {best['X']}, {best['play']}: "
          f"2011-19 n {best['IS'][0]} {best['IS'][1]:+.3f}R t {best['IS'][2]:.2f}  ->  2020-26 n {best['OOS'][0]} {best['OOS'][1]:+.3f}R t {best['OOS'][2]:.2f}")
    if best["OOS"][0] >= 100 and best["OOS"][1] > 0 and best["OOS"][2] >= 3.0 and best["zt"] != "none":
        rng = np.random.default_rng(4); xi = 0 if best["X"] == "0.5R" else 1; pl = []
        oos = [s for s in S if s["d"].year >= 2020]
        for _ in range(30):
            r = []
            for s in oos:
                for e in events(s, rng.choice([-1, 1]) * rng.uniform(150, 600)):
                    if e[0] == best["k"] and e[1] == best["zt"]:
                        x = e[2 + xi]; r.append(x if best["play"] == "fade" else -(x + e[4 + xi]) - e[4 + xi])
            pl.append(np.mean(r) if r else np.nan)
        pl = np.array(pl); p = (np.sum(pl >= best["OOS"][1]) + 1) / (np.sum(np.isfinite(pl)) + 1)
        print(f"PLACEBO (zones moved at random): mean {np.nanmean(pl):+.3f}R, p = {p:.3f} -> {'PASS' if p < 0.05 else 'fail'}")
    else:
        print("-> fails before the placebo (needs 2020-26 t >= 3.0, >= 100 events, and a real zone)")
