"""NOISE BAND intraday momentum on NQ (round 39). Source: Zarattini, Aziz & Barbon (2024) 'Beat the Market: An Effective
Intraday Momentum Strategy for S&P500 ETF (SPY)' + the video's 5-min version. Nothing is invented: what the video does not
say becomes a small grid FIXED HERE, chosen on 2023-24 and judged on 2025-26. Years before 2023 = information only.

NOISE AREA (the paper): open = 09:30 open. For each minute t, sigma_t = mean over the last 14 days of |close_t / open - 1|.
  upper = max(open, prev RTH close) x (1 + sigma_t), lower = min(open, prev RTH close) x (1 - sigma_t)   (gap-adjusted)
A  PAPER: checked at 10:00, 10:30 .. 15:30 (bar closes, executed at the next minute's open). Long above upper, short below
   lower; trailing stop for a long = max(upper, VWAP), short = min(lower, VWAP), checked at the same marks; flat 15:55.
   Shown in points per NQ contract and in % of notional (1x) per day, cost 0.5 pt per round trip.
B  VIDEO (5-min bars, entries 09:40-15:00, at the next bar's open): BUY when all hold on a 5-min close:
     close > MA and MA rising | close > highest high of the previous 8 bars | Efficiency Ratio > 0.4 | close > upper band
   SELL the mirror. Stop 2 x average candle range (ACR), trailing 3.5 x ACR from the best close; flat 15:55; one position.
   GRID (unknown in the video): MA SMA / EMA x length 20 / 50 x ER period 10 / 20 x ACR period 14 / 20 = 16 variants.
   Results in R (1R = 2 x ACR at entry). Cost 0.5 pt per round trip.
C  CONTROLS: B's chosen variant with only the noise band (no MA / breakout / ER) - do the filters add anything?
   and the same entry times with a RANDOM side (20 runs) - is the direction worth anything?
PASS for B = the variant chosen on 2023-24 has 2025-26 avg R > 0 with t >= 2 AND beats the random-side runs (>= 95%).
    python prop\\noise_band.py     (~10-30 min)  -> prop\\noise_band_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1600, FLAT, COST, LB = J(9, 30), J(16, 0), J(15, 55), 0.5, 14
MARKS = [J(10, 0) + 30 * i for i in range(12)]                       # 10:00 .. 15:30
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def prep(S):
    """per day: RTH arrays from 09:30, noise sigma per minute (last 14 days only), prev close, VWAP"""
    D = []; hist = []; prevc = None
    for s in S:
        o, h, l, c, v = (np.asarray(s[k][O930:C1600], float) for k in "ohlcv")
        op = o[0]; mv = np.abs(c / op - 1)
        d = None
        if prevc is not None and len(hist) >= LB:
            sig = np.mean(hist[-LB:], axis=0)
            vv = np.where(v > 0, v, 1.0); tp = (h + l + c) / 3; vw = np.cumsum(tp * vv) / np.cumsum(vv)
            d = dict(d=s["d"], y=s["d"].year, o=o, h=h, l=l, c=c, vw=vw, up=max(op, prevc) * (1 + sig), lo=min(op, prevc) * (1 - sig))
        D.append(d); hist.append(mv); prevc = c[-1]
    return [d for d in D if d is not None]


def paper(d, cost=COST):
    """-> list of trade points for one day (version A)"""
    o, c = d["o"], d["c"]; pos = 0; e = 0.0; out = []
    for mk in MARKS:
        t = mk - O930 - 1                                              # bar that closes at the mark
        if t + 1 >= len(o): break
        px = c[t]; nxt = o[t + 1]
        if pos == 1 and px < max(d["up"][t], d["vw"][t]): out.append(nxt - e - cost); pos = 0
        if pos == -1 and px > min(d["lo"][t], d["vw"][t]): out.append(e - nxt - cost); pos = 0
        if pos == 0:
            if px > d["up"][t]: pos, e = 1, nxt
            elif px < d["lo"][t]: pos, e = -1, nxt
    if pos: x = c[FLAT - O930 - 1]; out.append((x - e) * pos - cost)
    return out


def bars5(d):
    """5-min bars from 09:30: (o, h, l, c, end minute index), and the band at each bar's last minute"""
    n = (len(d["c"]) // 5) * 5; o = d["o"][:n:5]; h = d["h"][:n].reshape(-1, 5).max(1); l = d["l"][:n].reshape(-1, 5).min(1)
    c = d["c"][4:n:5]; last = np.arange(4, n, 5)
    return o, h, l, c, last, d["up"][last], d["lo"][last]


def ma(x, n, kind):
    if kind == "SMA": return np.array([x[max(0, i - n + 1):i + 1].mean() for i in range(len(x))])
    a = 2 / (n + 1); out = np.empty(len(x)); out[0] = x[0]
    for i in range(1, len(x)): out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def video_day(d, prior, v, filters=True, rng=None, cost=COST):
    """-> list of trade R for one day (version B). prior = the previous days' 5-min closes / ranges for warm-up"""
    kind, n_ma, n_er, n_acr = v
    o, h, l, c, last, up, lo = bars5(d)
    C = np.r_[prior["c"], c]; HH = np.r_[prior["h"], h]; LL = np.r_[prior["l"], l]; R = np.r_[prior["r"], h - l]; off = len(prior["c"])
    M = ma(C, n_ma, kind); out = []; pos = 0
    t40, t1500, tflat = (J(9, 40) - O930) // 5, (J(15, 0) - O930) // 5, (FLAT - O930) // 5
    for i in range(len(c)):
        g = off + i
        if pos:
            ex = None
            if (l[i] <= stp) if pos == 1 else (h[i] >= stp): ex = stp
            elif i >= tflat - 1: ex = c[i]
            if ex is not None: out.append(((ex - e) * pos - cost) / risk); pos = 0
            else:
                best = max(best, c[i]) if pos == 1 else min(best, c[i])
                trail = best - pos * 3.5 * acr; stp = max(stp, trail) if pos == 1 else min(stp, trail)
            continue
        if not (t40 - 1 <= i < t1500) or i + 1 >= len(o) or g < max(n_ma, n_er, n_acr, 8) + 1: continue
        acr = R[g - n_acr + 1:g + 1].mean()
        if acr <= 0: continue
        er = abs(C[g] - C[g - n_er]) / (np.abs(np.diff(C[g - n_er:g + 1])).sum() + 1e-12)
        side = 0
        for sd in (1, -1):
            band = c[i] > up[i] if sd == 1 else c[i] < lo[i]
            if not filters: ok = band
            else:
                ok = band and er > 0.4 and ((C[g] > M[g] and M[g] > M[g - 1] and C[g] > HH[g - 8:g].max()) if sd == 1 else
                                            (C[g] < M[g] and M[g] < M[g - 1] and C[g] < LL[g - 8:g].min()))
            if ok: side = sd; break
        if side:
            if rng is not None: side = rng.choice([-1, 1])
            pos = side; e = o[i + 1]; risk = 2 * acr; stp = e - pos * 2 * acr; best = e
    if pos: out.append(((c[min(tflat - 1, len(c) - 1)] - e) * pos - cost) / risk)
    return out


def run_video(D, v, years, filters=True, seed=None):
    rng = np.random.default_rng(seed) if seed is not None else None; rows = []; prior = None
    for d in D:
        o, h, l, c, *_ = bars5(d)
        if prior is not None and years[0] <= d["y"] <= years[1]:
            rows += [(d["y"], r) for r in video_day(d, prior, v, filters, rng)]
        keep = 120
        prior = dict(c=np.r_[prior["c"], c][-keep:] if prior else c, h=np.r_[prior["h"], h][-keep:] if prior else h,
                     l=np.r_[prior["l"], l][-keep:] if prior else l, r=np.r_[prior["r"], h - l][-keep:] if prior else h - l)
    return rows


def st(rows, y0, y1):
    x = np.array([r for y, r in rows if y0 <= y <= y1])
    if len(x) < 10: return None
    return dict(n=len(x), win=np.mean(x > 0), R=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12), tot=x.sum())


def cell(d, u="R"): return f"{d['n']:5d} {d['win']:4.0%} {d['R']:+.3f}{u} (t{d['t']:+4.1f}) {d['tot']:+8.1f}{u}" if d else f"{'-':>38}"


if __name__ == "__main__":
    import avp_engine2 as E2
    S = E2.load("NQ"); D = prep(S)
    say(f"NOISE BAND on NQ {D[0]['d']:%Y-%m-%d} .. {D[-1]['d']:%Y-%m-%d} ({len(D)} days). Cells: n, win, avg (t), total.")
    PER = [("2011-22 info", 2011, 2022), ("2023-24 choose", 2023, 2024), ("2025-26 judge", 2025, 2026)]

    say("\n## A  PAPER version (points per NQ contract per trade; day % at 1x notional)")
    rowsA = [(d["y"], p) for d in D for p in paper(d)]
    dayA = [(d["y"], sum(paper(d)) / d["o"][0] * 100) for d in D]
    for nm, a, b in PER: say(f"{nm:15} trades {cell(st(rowsA, a, b), 'pt')} | days {cell(st(dayA, a, b), '%')}")
    for y in sorted({d['y'] for d in D}):
        x = np.array([r for yy, r in dayA if yy == y]); sh = x.mean() / (x.std(ddof=1) + 1e-12) * np.sqrt(252)
        say(f"   {y}: year {x.sum():+6.1f}% (1x)  Sharpe {sh:+.2f}  days {len(x)}")

    say("\n## B  VIDEO version - 16 variants (R, 1R = 2 x ACR)")
    say(f"{'MA':3} {'len':>3} {'ER':>3} {'ACR':>3} | " + " | ".join(f"{p:^38}" for p, _, _ in PER))
    V = list(itertools.product(("SMA", "EMA"), (20, 50), (10, 20), (14, 20))); res = {}
    for v in V:
        res[v] = run_video(D, v, (2011, 2026))
        say(f"{v[0]:3} {v[1]:3d} {v[2]:3d} {v[3]:3d} | " + " | ".join(f"{cell(st(res[v], a, b)):38}" for _, a, b in PER))
    pick = max(V, key=lambda v: (st(res[v], 2023, 2024) or {"R": -9})["R"])
    jd = st(res[pick], 2025, 2026)
    say(f"\nCHOSEN on 2023-24: {pick} -> 2025-26 {cell(jd)}")

    say("\n## C  CONTROLS for the chosen variant (2025-26)")
    nb = run_video(D, pick, (2023, 2026), filters=False)
    say(f"noise band only (no MA/breakout/ER): 2023-24 {cell(st(nb, 2023, 2024))} | 2025-26 {cell(st(nb, 2025, 2026))}")
    rnd = np.array([(st(run_video(D, pick, (2025, 2026), seed=100 + r), 2025, 2026) or {"R": np.nan})["R"] for r in range(20)])
    beats = float(np.mean(jd["R"] > rnd)) if jd else 0.0
    say(f"random side, same entries (20 runs): mean {np.nanmean(rnd):+.3f}R, 95th pct {np.nanpercentile(rnd, 95):+.3f}R -> chosen beats {beats:.0%}")
    ok = bool(jd and jd["R"] > 0 and jd["t"] >= 2 and beats >= 0.95)
    say(f"\nVERDICT B (fixed before the run): {'PASS' if ok else 'FAIL'} - 2025-26 avg {jd['R'] if jd else float('nan'):+.3f}R, t {jd['t'] if jd else float('nan'):+.1f}, beats random {beats:.0%}")
    open(os.path.join(H, "noise_band_results.txt"), "w").write("\n".join(OUT) + "\n")
