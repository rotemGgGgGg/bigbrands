"""NOISE BAND ENGINE (round 40) - the paper version (noise_band.py part A) made tradable on NQ, plus its fit with AVP.
N1 ROBUSTNESS, pass/fail FIXED HERE before the run: lookback 14 -> 11 / 17 days, check every 30 -> 15 / 60 min,
   cost 0.5 -> 1.0 / 2.0 pts, first check 10:00 -> 10:15 / 09:45. PASS = every variant keeps the 2023-26 mean day > 0
   and >= half of the base. Plus RANDOM SIDE (same entry minutes, coin side, 20 runs): base must beat >= 95%.
N2 SIZING (the paper): leverage = min(cap, target / 14-day daily vol); day return = leverage x points / open price.
   target 1% / 2% daily vol x cap 2 / 4. Per year %, Sharpe, max drawdown. MNQ count on a $50,000 account.
N3 MONTE CARLO: 5,000 one-year paths from 20-day blocks of real 2023-26 days -> median, bad (5%) year, drawdown.
N4 WITH AVP v1 (avp_proof.py book, 2023-26): daily correlation, and the combined book (noise band at the chosen sizing
   + AVP at 0.5% risk a trade) vs each alone.
Choose nothing on 2025-26. Years before 2023 are shown for information.
    python prop\\noise_engine.py     (~10-25 min)  -> prop\\noise_engine_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1600, FLAT = J(9, 30), J(16, 0), J(15, 55)
BASE = dict(lb=14, every=30, cost=0.5, first=J(10, 0))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def prep(S, lb):
    D = []; hist = []; prevc = None; rets = []
    for s in S:
        o, h, l, c, v = (np.asarray(s[k][O930:C1600], float) for k in "ohlcv")
        op = o[0]; mv = np.abs(c / op - 1)
        if prevc is not None and len(hist) >= max(lb, 14):
            sig = np.mean(hist[-lb:], axis=0); vv = np.where(v > 0, v, 1.0); tp = (h + l + c) / 3
            D.append(dict(d=s["d"], y=s["d"].year, o=o, c=c, vw=np.cumsum(tp * vv) / np.cumsum(vv),
                          up=max(op, prevc) * (1 + sig), lo=min(op, prevc) * (1 - sig), dvol=float(np.std(rets[-14:], ddof=1))))
        if prevc is not None: rets.append(c[-1] / prevc - 1)
        hist.append(mv); prevc = c[-1]
    return D


def day_pts(d, p, rng=None):
    """-> (points for the day, number of trades) - the paper's rule"""
    o, c = d["o"], d["c"]; pos = 0; e = 0.0; tot = 0.0; n = 0
    for mk in range(p["first"], J(15, 31), p["every"]):
        t = mk - O930 - 1
        if t + 1 >= len(o): break
        px, nxt = c[t], o[t + 1]
        if pos == 1 and px < max(d["up"][t], d["vw"][t]): tot += nxt - e - p["cost"]; pos = 0
        if pos == -1 and px > min(d["lo"][t], d["vw"][t]): tot += e - nxt - p["cost"]; pos = 0
        if pos == 0:
            sd = 1 if px > d["up"][t] else -1 if px < d["lo"][t] else 0
            if sd:
                if rng is not None: sd = int(rng.choice([-1, 1]))
                pos, e = sd, nxt; n += 1
    if pos: tot += (c[FLAT - O930 - 1] - e) * pos - p["cost"]
    return tot, n


def days(D, p, rng=None):
    r = [(d["d"], d["y"], *day_pts(d, p, rng), d["o"][0], d["dvol"]) for d in D]
    return pd.DataFrame(r, columns=["date", "year", "pts", "n", "open", "dvol"])


def pct(T): return T.pts / T.open                                     # 1x notional day return


def lev(T, target, cap): return np.minimum(cap, target / T.dvol.clip(lower=1e-4))


def stats(r):
    r = np.asarray(r); eq = np.cumprod(1 + r); dd = (eq / np.maximum.accumulate(eq) - 1).min()
    return dict(ann=(eq[-1] ** (252 / len(r)) - 1) if len(r) else 0, sh=r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252), dd=dd)


def tstat(x): x = np.asarray(x); return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12)


def mc(r, n=5000, block=20, seed=3):
    rng = np.random.default_rng(seed); r = np.asarray(r); k = int(np.ceil(252 / block)); L = len(r) - block
    starts = rng.integers(0, L, (n, k))
    yr = np.empty(n); dd = np.empty(n)
    for i in range(n):
        x = np.concatenate([r[s:s + block] for s in starts[i]])[:252]; eq = np.cumprod(1 + x)
        yr[i] = eq[-1] - 1; dd[i] = (eq / np.maximum.accumulate(eq) - 1).min()
    return yr, dd


if __name__ == "__main__":
    import avp_engine2 as E2
    S = E2.load("NQ"); D = prep(S, BASE["lb"])
    say(f"NOISE BAND ENGINE - NQ {D[0]['d']:%Y-%m-%d} .. {D[-1]['d']:%Y-%m-%d} ({len(D)} days). Paper rule, 1x unless stated.")
    T = days(D, BASE); new = T.year >= 2023; base = pct(T)[new].mean()

    say("\n## N1 robustness (mean day % at 1x | t) - fail if <= 0 or < half of base")
    say(f"{'variant':22} | {'2011-22':^18} | {'2023-24':^18} | {'2025-26':^18} | {'2023-26':^18}")
    def row(nm, X, flag=""):
        r = pct(X); seg = lambda a, b: f"{r[(X.year >= a) & (X.year <= b)].mean() * 100:+.4f}% t{tstat(r[(X.year >= a) & (X.year <= b)]):+4.1f}"
        say(f"{nm:22} | {seg(2011, 2022):18} | {seg(2023, 2024):18} | {seg(2025, 2026):18} | {seg(2023, 2026):18}{flag}")
    row("base", T); N1 = True
    for key, vals in (("lb", (11, 17)), ("every", (15, 60)), ("cost", (1.0, 2.0)), ("first", (J(9, 45), J(10, 15)))):
        for v in vals:
            p = dict(BASE, **{key: v}); X = days(prep(S, v) if key == "lb" else D, p); m = pct(X)[X.year >= 2023].mean()
            bad = m <= 0 or m < base / 2; N1 &= not bad
            nm = f"{key} {v}" if key != "first" else f"first {(v + 18 * 60) // 60 % 24:02d}:{v % 60:02d}"
            row(nm, X, "  <- FAIL" if bad else "")
    rnd = np.array([pct(days(D, BASE, np.random.default_rng(700 + i)))[new].mean() for i in range(20)])
    beat = float(np.mean(base > rnd))
    say(f"random side (20 runs) 2023-26: mean {rnd.mean() * 100:+.4f}%, 95th {np.percentile(rnd, 95) * 100:+.4f}% -> base beats {beat:.0%}")
    N1 &= beat >= 0.95
    say(f"N1 {'PASS' if N1 else 'FAIL'}")

    say("\n## N2 sizing (the paper: leverage = min(cap, target / 14-day vol))")
    say(f"{'target':>6} {'cap':>3} | {'2011-22 ann / Sharpe / maxDD':^30} | {'2023-26 ann / Sharpe / maxDD':^30} | median lev | MNQ on $50k")
    for tg in (0.01, 0.02):
        for cap in (2, 4):
            r = lev(T, tg, cap) * pct(T); a, b = stats(r[~new]), stats(r[new]); L = lev(T, tg, cap)[new]
            mnq = (50000 * L / (T.open[new] * 2)).median()
            say(f"{tg:6.0%} {cap:3d} | {a['ann']:+7.1%} {a['sh']:+5.2f} {a['dd']:+7.1%}        | {b['ann']:+7.1%} {b['sh']:+5.2f} {b['dd']:+7.1%}        | {L.median():9.2f} | {mnq:5.1f}")
    TG, CAP = 0.01, 2
    r = lev(T, TG, CAP) * pct(T); say(f"\nper year at target {TG:.0%}, cap {CAP} (chosen in advance as the smaller one):")
    for y in sorted(T.year.unique()):
        s = stats(r[T.year == y]); say(f"   {y}: {s['ann']:+7.1%}  Sharpe {s['sh']:+5.2f}  maxDD {s['dd']:+6.1%}  trades {int(T.n[T.year == y].sum())}")

    say("\n## N3 Monte Carlo, 5,000 one-year paths from 20-day blocks of 2023-26 days")
    for tg, cap in ((0.01, 2), (0.02, 4)):
        y, dd = mc((lev(T, tg, cap) * pct(T))[new].values)
        say(f"target {tg:.0%} cap {cap}: median year {np.median(y):+.1%} | bad (5%) year {np.percentile(y, 5):+.1%} | losing years {np.mean(y < 0):.0%} | "
            f"median maxDD {np.median(dd):+.1%} | bad (5%) maxDD {np.percentile(dd, 5):+.1%}")

    say("\n## N4 with AVP v1 (2023-26)")
    import avp_proof as AP
    B = AP.book(S, AP.BASE); B["date"] = [S[i]["d"] for i in B.i]
    av = B.groupby("date").R.sum()
    nb = pd.Series((lev(T, TG, CAP) * pct(T)).values, index=T.date)[new.values]
    j = pd.DataFrame({"nb": nb}).join(av.rename("avp"), how="left").fillna(0.0)
    both = j[j.avp != 0]
    say(f"days {len(j)}, AVP trade days {len(both)} | correlation on AVP days {both.nb.corr(both.avp):+.2f} | all days {j.nb.corr(j.avp):+.2f}")
    say(f"{'book':34} | {'ann':>7} | {'Sharpe':>6} | {'maxDD':>7}")
    for nm, x in (("noise band (1%, cap 2)", j.nb), ("AVP v1 at 0.5% a trade", j.avp * 0.005), ("both", j.nb + j.avp * 0.005)):
        s = stats(x.values); say(f"{nm:34} | {s['ann']:+7.1%} | {s['sh']:+6.2f} | {s['dd']:+7.1%}")
    say(f"\nVERDICT N1 robustness (fixed before the run): {'PASS' if N1 else 'FAIL'}")
    open(os.path.join(H, "noise_engine_results.txt"), "w").write("\n".join(OUT) + "\n")
