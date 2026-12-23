"""Trades for the payout simulator: Eliav's two range bots (touch entry) and two controls, for a grid of exits.
  bot     first touch of each side of 00:00-06:00 (until 10:00) and 09:00-10:05 (until 13:00)
  random  the same number of trades on the same days, at a random minute of the same trading window, random side
  clock   07:00, 09:35 and 11:00 New York every day, random side
bars  : 23 Oct 2023 - 15 Dec 2025, 1-minute, stop first in a bar     -> selection
ticks : 16 Dec 2025 - 11 Dec 2026, real MNQ ticks, target needs one tick through -> judgement
Each trade: day, entry minute, exit minute, points, best open profit, worst open loss, blocked by the funded news rule, target hit.
    python gen.py bars | python gen.py ticks 0..3 | python gen.py join     -> BT_TMP/pay_bars.bin, pay_ticks.bin + .json"""
import os, sys, glob, json, pickle, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); TMP = os.environ["BT_TMP"]
from gap_dates import NFP, CPI, FOMC
TPS, SLS, TX = (2, 3, 4, 6, 10, 20, 40), (20, 30, 40, 60, 80), (0, 30); SEEDS = 12; EX = [(a, b, c) for a in TPS for b in SLS for c in TX]; CLOCK = (420, 575, 660)
WIN = {1: (0, 360, 600), 2: (540, 605, 780)}; T1 = {**{d: 510 for d in NFP | CPI}}
def blocked(d, m0, m1): return any(x is not None and m0 <= x + 2 and m1 >= x - 2 for x in (T1.get(d), 840 if d in FOMC else None))
def rnd(seed, i, bot):                                                                  # the same draw for bars and ticks
    r = np.random.default_rng([seed, i, bot]); return int(r.integers(WIN[bot][1], WIN[bot][2])), int(r.choice([-1, 1])), int(r.integers(WIN[bot][1], WIN[bot][2])), int(r.choice([-1, 1]))
def coin(seed, i, j): return int(np.random.default_rng([seed, i, 100 + j]).choice([-1, 1]))
if sys.argv[1] == "bars":
    import big_base as B
    from big_base import Z, DAYS
    I = [i for i in range(len(DAYS)) if pd.Timestamp("2023-10-23") <= DAYS[i] <= pd.Timestamp("2025-12-15")]; E = []; cnt = {}
    for bot in (1, 2):
        a, b, u = WIN[bot]
        for di, s, m, px, rg in B.signals(a, b, u, 0):
            if int(di) in I: E.append(("bot", 0, bot, int(di), int(m), int(s), px)); cnt[(int(di), bot)] = cnt.get((int(di), bot), 0) + 1
    for (di, bot), c in cnt.items():
        for sd in range(SEEDS):
            r = rnd(sd, DAYS[di].toordinal(), bot); E += [("random", sd, bot, di, r[2 * j], r[2 * j + 1], None) for j in range(c)]
    for di in I:
        for sd in range(SEEDS): E += [("clock", sd, 0, di, m, coin(sd, DAYS[di].toordinal(), j), None) for j, m in enumerate(CLOCK)]
    out = []
    for q0 in range(0, len(E), 4000):
        e = E[q0:q0 + 4000]; di = np.array([x[3] for x in e]); m = np.array([x[4] for x in e]); s = np.array([x[5] for x in e])[:, None]; W = 960 - m; T_ = W.max(); ix = (m + 360)[:, None] + np.arange(T_); bad = ix >= 1320; ix = np.minimum(ix, 1319); g = lambda k: np.where(bad, np.nan, Z[k][di[:, None], ix])
        h, l, c, o = g("h"), g("l"), g("c"), Z["o"][di, m + 360]; touch = np.array([x[0] == "bot" for x in e]); px = np.array([x[6] if x[6] is not None else np.nan for x in e]); px = np.where(touch, px, o); ok = np.isfinite(px); px = px[:, None]
        f = np.nan_to_num(np.where(s > 0, h - px, px - l), nan=-1e9); a = np.nan_to_num(np.where(s > 0, px - l, h - px), nan=-1e9); cl = pd.DataFrame((c - px) * s).ffill(axis=1).values; a[touch, 0] = np.maximum(0, -cl[touch, 0]); F, G = np.maximum(np.maximum.accumulate(f, 1), 0), np.maximum(np.maximum.accumulate(a, 1), 0); n = np.arange(len(e)); last = W - 1
        for xi, (tp, sl, tx) in enumerate(EX):
            fi = lambda M: np.where(M.any(1), M.argmax(1), 10**6); A, B_ = fi(F >= tp), fi(G >= sl); lim = np.minimum(last, tx if tx else 10**6); k = np.minimum(np.minimum(A, B_), lim); win = (A < B_) & (A <= lim); los = (B_ <= A) & (B_ <= lim); p = np.where(win, tp, np.where(los, -sl, cl[n, k])); mf = np.where(win, tp, np.minimum(F[n, k], tp)); ma = np.where(los, sl, np.minimum(G[n, k], sl))
            out.append(pd.DataFrame(dict(kind=[x[0] for x in e], seed=[x[1] for x in e], bot=[x[2] for x in e], ex=xi, day=di, m0=m, m1=m + k, p=p, mf=mf, ma=ma, win=win))[ok])
    D = pd.concat(out); D["date"] = DAYS[D.day.values]; D.to_pickle(os.path.join(TMP, "pay_bars.pkl")); print(len(D), D.groupby("kind").size().to_dict())
elif sys.argv[1] == "ticks":
    TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); z = np.load(sorted(glob.glob(os.path.join(TD, "MNQ *.Last.npz")))[int(sys.argv[2])]); t, p = z["t"], z["p"].astype(np.float32); at = lambda d, m: int(np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value)); rows = []
    d0, d1 = (pd.Timestamp(int(x), tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize() for x in (t[0], t[-1]))
    def play(d, base, kind, sd, bot, n, s, e, vol):
        if n >= e: return                                                               # this contract file has no ticks left that day
        p0 = float(p[n]); L = 30000
        while True:
            x = (p[n:min(e, n + L)] - p0) * s; F, G = np.maximum.accumulate(x), np.maximum.accumulate(-x)
            if n + L >= e or (F[-1] >= 40.25 and G[-1] >= 80): break
            L *= 4
        tt = t[n:n + len(x)]; end = len(x) - 1; q30 = int(np.searchsorted(tt, t[n] + 1800 * 10**9)); mi = lambda k: (int(tt[k]) - base) / 6e10; m0 = mi(0)
        A = {a: int(np.searchsorted(F, a + .25)) for a in TPS}; B_ = {b: int(np.searchsorted(G, b)) for b in SLS}
        for xi, (tp, sl, tx) in enumerate(EX):
            a, b = A[tp], B_[sl]; k = min(a, b, end); win = a < b and a <= end; los = b <= a and b <= end
            if tx and q30 < k: k, win, los = q30, False, False
            v = tp if win else float(x[k]); rows.append((kind, sd, bot, xi, d, m0, mi(k), v, tp if win else min(max(float(F[k]), 0), tp), max(float(G[k]), 0), win, vol))
    for d in pd.bdate_range(d0, d1):
        e = at(d, 960); vol = e - at(d, 0); base = (d.tz_localize("America/New_York")).tz_convert("UTC").value
        if vol < 20000: continue
        for bot, (a, b, u) in WIN.items():
            i, j, k = at(d, a), at(d, b), at(d, u)
            if j - i < 100 or k - j < 100: continue
            hi, lo = float(p[i:j].max()), float(p[i:j].min()); w = p[j:k]; c = 0
            for s, hit in ((1, w >= hi), (-1, w <= lo)):
                if hit.any(): c += 1; play(d, base, "bot", 0, bot, j + int(hit.argmax()), s, e, vol)
            for sd in range(SEEDS):
                r = rnd(sd, d.toordinal(), bot)
                for q in range(c): play(d, base, "random", sd, bot, at(d, r[2 * q]), r[2 * q + 1], e, vol)
        for sd in range(SEEDS):
            for j, m in enumerate(CLOCK): play(d, base, "clock", sd, 0, at(d, m), coin(sd, d.toordinal(), j), e, vol)
    pd.DataFrame(rows, columns="kind seed bot ex date m0 m1 p mf ma win vol".split()).to_pickle(os.path.join(TMP, f"pay_t{sys.argv[2]}.pkl")); print(len(rows))
else:
    T = pd.concat([pd.read_pickle(os.path.join(TMP, f"pay_t{i}.pkl")) for i in range(4)]); T = T[T.vol == T.groupby("date").vol.transform("max")]
    for nm, D in (("bars", pd.read_pickle(os.path.join(TMP, "pay_bars.pkl"))), ("ticks", T[T.date >= "2025-12-16"])):
        days = pd.DatetimeIndex(sorted(D.date.unique())); D = D.assign(di=days.get_indexer(D.date)); key = D[["date", "m0", "m1"]].values; ev = {d for d in set(T1) | FOMC}; D["bl"] = 0; q = D.date.isin(ev).values; D.loc[q, "bl"] = [int(blocked(a, b, c)) for a, b, c in D.loc[q, ["date", "m0", "m1"]].values] if q.any() else 0
        D = D.sort_values(["kind", "seed", "ex", "di", "m0"], kind="stable"); meta, off = [], 0; C = D[["di", "m0", "m1", "p", "mf", "ma", "bl", "win", "bot"]].astype(np.float32).values; b = np.flatnonzero(np.r_[True, (D.kind.values[1:] != D.kind.values[:-1]) | (D.seed.values[1:] != D.seed.values[:-1]) | (D.ex.values[1:] != D.ex.values[:-1])]); b = np.r_[b, len(D)]
        K, S, X = D.kind.values, D.seed.values, D.ex.values
        for i, j in zip(b[:-1], b[1:]): meta.append(dict(kind=K[i], seed=int(S[i]), tp=EX[X[i]][0], sl=EX[X[i]][1], tx=EX[X[i]][2], a=int(i), b=int(j)))
        C.tofile(os.path.join(TMP, f"pay_{nm}.bin")); json.dump(dict(days=[str(x.date()) for x in days], cols=9, sets=meta), open(os.path.join(TMP, f"pay_{nm}.json"), "w"))
        s = D[(D.kind == "bot")]; print(nm, len(days), days[0].date(), days[-1].date(), len(meta), "sets; news-blocked", int(s[s.ex == 0].bl.sum()), "of", len(s[s.ex == 0]))
        for kd in ("bot", "random", "clock"): q = D[(D.kind == kd)]; print("  ", kd, {f"+{EX[x][0]}/-{EX[x][1]}": f"{g.p.mean():+.2f} pts, win {np.mean(g.p > 0):.1%}" for x, g in q[q.ex.isin([EX.index((3, 60, 0)), EX.index((10, 40, 0)), EX.index((40, 40, 0))])].groupby("ex")})
