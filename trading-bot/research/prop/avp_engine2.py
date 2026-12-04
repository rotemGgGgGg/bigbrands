"""AVP ENGINE v2 - is the engine trustworthy, and what does the trade really look like?
PART A - SELF-CHECKS (the engine tests itself):
  A1 reproduce    NQ L1 10:00 trades must equal avp_pierce.py's, day by day
  A2 look-ahead   every feature is recomputed with all prices AFTER the minute before the fill replaced by junk -> must
                  not change (else the feature peeks into the future)
  A3 random walk  same zones, prices replaced by a random walk with each day's real 1-min volatility -> expect <= 0
  A4 moved zones  the book on zones moved 0.3-0.7 S (20 runs) -> real must beat them
  A5 other times  the same rule in 13:45-14:05 and 14:45-15:05 (is 10:00 special?)
PART B - INFORMATION:
  B1 groups 2023-26 with $ per MNQ / NQ at today's stop    B2 cost stress 0.5 / 1.0 / 1.5 pts
  B3 MFE / MAE: how far trades go for / against before the stop; % reaching 0.5 / 1 / 1.5 / 2 / 3 R; minutes to outcome
  B4 breakdown: side, zone, weekday                        B5 Monte Carlo: 5,000 one-year books -> P(losing year),
  drawdown at 0.5 / 1 / 2 % risk per trade                 B6 month-by-month R of the book
Book = 'clean' (NQ L1 10:00) and 'v1' (NQ all zones 10:00 + 11-13). 2023-26 only, as always.
    python prop\\avp_engine2.py     (~15-40 min)  -> prop\\avp_engine2_results.txt + prop\\avp_engine2_trades.csv
"""
import os, sys, importlib, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones, J
import avp_engine as E
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
WINS = {"10:00": E.WINS["10:00"], "11-13": E.WINS["11-13"]}
BOOKS = {"clean NQ L1 10:00": [("L1", "10:00")], "v1 NQ all 10:00+11-13": [("all", "10:00"), ("all", "11-13")]}


def load(sym="NQ"):
    os.environ["EDGE_SYMBOL"] = sym
    import dfr_zones; importlib.reload(dfr_zones); return dfr_zones.load()


def path_info(s, k, e, side, sl, tp, end, cost):
    """-> (R, mfe R, mae R, minutes to outcome). fill minute: stop only (as the engine)"""
    h, l, c = s["h"], s["l"], s["c"]; mfe = mae = 0.0
    for j in range(k, end):
        adv = (e - l[j]) if side == 1 else (h[j] - e); fav = (h[j] - e) if side == 1 else (e - l[j])
        mae = max(mae, min(adv, sl))
        if adv >= sl: return (-sl - cost) / sl, mfe / sl, 1.0, j - k
        if j > k:
            mfe = max(mfe, fav)
            if fav >= tp: return (tp - cost) / sl, mfe / sl, mae / sl, j - k
    return ((c[end - 1] - e) * side - cost) / sl, mfe / sl, mae / sl, end - k


def trades(S, wins, sets, years=(2023, 2026), shift=None, costs=(0.5,)):
    rows = []
    for i in range(6, len(S)):
        s = S[i]
        if not years[0] <= s["d"].year <= years[1]: continue
        Z, Sd = zones(s, shift)
        for zs in sets:
            for wn, win in wins.items():
                st = E.setup(s, Z, E.SETS[zs], win)
                if not st: continue
                k, far, side, m, zn = st; sl = 0.4 * Sd; end = min(k + 90, E.EXITMAX)
                r = dict(i=i, date=s["d"].strftime("%Y-%m-%d"), year=s["d"].year, zones=zs, window=wn, zone=zn, side="BUY" if side == 1 else "SELL",
                         dow=s["d"].weekday(), stop_pts=sl, k=k, far=far, sd=side, m=m)
                for cst in costs:
                    R, mfe, mae, t = path_info(s, k, far, side, sl, 1.5 * sl, end, cst); r[f"R{cst}"] = R
                    if cst == costs[0]: r.update(mfe=mfe, mae=mae, mins=t)
                rows.append(r)
    return pd.DataFrame(rows)


def st(x):
    x = pd.Series(x).dropna()
    if len(x) < 10: return None
    return dict(n=len(x), win=(x > 0).mean(), R=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12), tot=x.sum())


def cell(d): return f"{d['n']:4d} {d['win']:4.0%} {d['R']:+.2f}R (t{d['t']:+4.1f}) {d['tot']:+6.1f}R" if d else f"{'-':>32}"


def book(T, legs): return T[np.logical_or.reduce([(T.zones == z) & (T.window == w) for z, w in legs])].sort_values(["date", "window"])


def walk(S, seed):
    rng = np.random.default_rng(seed); out = []
    for s in S:
        c = s["c"].astype(float); sd = np.nanstd(np.diff(c)) / 2.0 or 0.25; n = len(c)
        x = c[0] + np.cumsum(rng.normal(0, sd, (n, 4)).ravel()).reshape(n, 4); o = np.r_[c[0], x[:-1, 3]]
        t = dict(s); t.update(o=o, h=np.maximum(x.max(1), o), l=np.minimum(x.min(1), o), c=x[:, 3]); out.append(t)
    return out


if __name__ == "__main__":
    S = load("NQ"); N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"AVP ENGINE v2 - NQ {S[0]['d']:%Y-%m-%d} .. {S[-1]['d']:%Y-%m-%d}. Trades 2023-26. Cells: n, win, avg R (t), total R.")
    T = trades(S, WINS, ("L1", "all"), costs=(0.5, 1.0, 1.5))

    say("\n######## PART A - SELF-CHECKS")
    import avp_pierce as AP
    ref = {i: r for i, r, _ in AP.run(S, [i for i in range(1, N) if yr[i] >= 2023], "L1", 0.4, 1.5)}
    mine = book(T, [("L1", "10:00")]).set_index("i")["R0.5"].to_dict()
    same = sum(1 for i in ref if i in mine and abs(ref[i] - mine[i]) < 1e-9)
    CK = {}
    CK["A1"] = dict(ref=len(ref), engine=len(mine), same=same, ok=same == len(ref) == len(mine))
    say(f"A1 reproduce: avp_pierce {len(ref)} trades, engine {len(mine)}, identical {same} -> {'OK' if same == len(ref) == len(mine) else 'MISMATCH'}")
    rng = np.random.default_rng(1); bad = {}; tested = 0
    for _, r in T.sample(min(60, len(T)), random_state=1).iterrows():
        s0 = S[int(r.i)]; Z, Sd = zones(s0); k = int(r.k)
        s = dict(s0); s.update({key: s0[key].astype(float) for key in "ohlcv"})          # same precision on both sides
        S1 = list(S); S1[int(r.i)] = s
        f0 = E.features(S1, int(r.i), Z, Sd, k, r.far, int(r.sd), int(r.m)); G0 = E.fvg_flags(E.gaps(s), int(r.sd), *Z[r.zone], k)
        t = dict(s)
        for key in "ohlcv":
            a = s[key].copy(); a[k:] = rng.uniform(a.min() * 0.9, a.max() * 1.1, len(a) - k); t[key] = a
        S2 = list(S); S2[int(r.i)] = t
        f1 = E.features(S2, int(r.i), Z, Sd, k, r.far, int(r.sd), int(r.m)); G1 = E.fvg_flags(E.gaps(t), int(r.sd), *Z[r.zone], k)
        tested += 1
        for key in f0:
            if not (np.isclose(f0[key], f1[key], rtol=1e-6, atol=1e-6) or (np.isnan(f0[key]) and np.isnan(f1[key]))): bad[key] = bad.get(key, 0) + 1
        if G0 != G1: bad["fvg"] = bad.get("fvg", 0) + 1
    CK["A2"] = dict(tested=tested, ok=not bad, leaks=bad)
    say(f"A2 look-ahead: {tested} trades, future prices replaced -> " + ("OK, no feature changed" if not bad else "LEAK in " + ", ".join(f"{k} ({v})" for k, v in bad.items())))
    W = trades(walk(S, 7), WINS, ("L1", "all"))
    CK["A3"] = {name: dict(walk=(st(book(W, legs)["R0.5"]) or {}).get("R"), real=st(book(T, legs)["R0.5"])["R"]) for name, legs in BOOKS.items()}
    for name, legs in BOOKS.items():
        say(f"A3 random walk, {name:22}: {cell(st(book(W, legs)['R0.5']))}   (real: {cell(st(book(T, legs)['R0.5']))})")
    for name, legs in BOOKS.items():
        real = st(book(T, legs)["R0.5"])["R"]
        pl = np.array([(st(book(trades(S, WINS, ("L1", "all"), shift=np.random.default_rng(500 + r)), legs)["R0.5"]) or {"R": np.nan})["R"] for r in range(20)])
        CK.setdefault("A4", {})[name] = dict(real=real, moved=float(np.nanmean(pl)), p95=float(np.nanpercentile(pl, 95)), beats=float(np.mean(real > pl)))
        say(f"A4 moved zones, {name:22}: real {real:+.2f}R vs moved mean {np.nanmean(pl):+.2f}R, 95th pct {np.nanpercentile(pl, 95):+.2f}R -> real beats {np.mean(real > pl):.0%}")
    for wn, win in (("13:45-14:05", (J(13, 45), J(14, 5))), ("14:45-15:05", (J(14, 45), J(15, 5)))):
        Tt = trades(S, {"x": win}, ("L1", "all"))
        for zs in ("L1", "all"):
            g = Tt[Tt.zones == zs] if len(Tt) else Tt
            d5 = st(g["R0.5"]) if len(g) else None; CK.setdefault("A5", []).append(dict(window=wn, zones=zs, n=d5["n"] if d5 else 0, R=d5["R"] if d5 else None))
            say(f"A5 same rule at {wn}, {zs:3}: {cell(st(g['R0.5']) if len(g) else None)}")

    say("\n######## PART B - INFORMATION")
    now = T[T.year == T.year.max()].stop_pts.median()
    say(f"B1 groups 2023-26 (today's stop ~{now:.0f} pts = ${now * 2:.0f} per MNQ, ${now * 20:.0f} per NQ):")
    for (zs, wn), g in T.groupby(["zones", "window"]):
        d = st(g["R0.5"]); yrs = (pd.to_datetime(g.date).max() - pd.to_datetime(g.date).min()).days / 365.25 or 1
        say(f"   {zs:3} {wn:6} {cell(d)} | ~{d['n'] / yrs:.0f} trades/yr, ~{d['tot'] / yrs:+.1f} R/yr = ${d['tot'] / yrs * now * 2:,.0f}/yr per MNQ" if d else f"   {zs} {wn} -")
    say("B2 cost stress (pts per trade):")
    for name, legs in BOOKS.items():
        B = book(T, legs); say(f"   {name:22} " + " | ".join(f"{c}: {cell(st(B[f'R{c}']))}" for c in (0.5, 1.0, 1.5)))
    for name, legs in BOOKS.items():
        B = book(T, legs); stopped = B[B.mae >= 1.0]
        say(f"B3 {name}: reach before the stop - " + "  ".join(f"{x}R {np.mean(B.mfe >= x):.0%}" for x in (0.5, 1.0, 1.5, 2.0, 3.0))
            + f" | stopped {len(stopped) / len(B):.0%}, of them went +0.5R first {np.mean(stopped.mfe >= 0.5):.0%}"
            + f" | median minutes: wins {B[B['R0.5'] > 0].mins.median():.0f}, losses {B[B['R0.5'] < 0].mins.median():.0f}")
    for name, legs in BOOKS.items():
        B = book(T, legs); say(f"B4 {name}:")
        for col in ("side", "zone", "dow"):
            say("   " + col + ": " + "  ".join(f"{v}: {d['n']} {d['R']:+.2f}R" for v, g in B.groupby(col) if (d := st(g['R0.5']))))
    for name, legs in BOOKS.items():
        B = book(T, legs); r = B["R0.5"].values; yrs = (pd.to_datetime(B.date).max() - pd.to_datetime(B.date).min()).days / 365.25; n1 = int(len(r) / yrs)
        rng = np.random.default_rng(9); sims = rng.choice(r, (5000, n1))
        tot = sims.sum(1); line = f"B5 {name}: {n1} trades a year -> P(losing year) {np.mean(tot < 0):.0%}, median {np.median(tot):+.1f} R, 5th pct {np.percentile(tot, 5):+.1f} R"
        for risk in (0.005, 0.01, 0.02):
            eq = np.cumprod(1 + sims * risk, axis=1); dd = (eq / np.maximum.accumulate(eq, axis=1) - 1).min(1)
            line += f" | {risk:.1%} risk: median {np.median(eq[:, -1]) - 1:+.0%}, worst-5% drawdown {np.percentile(dd, 5):.0%}"
        say(line)
    for name, legs in BOOKS.items():
        B = book(T, legs); mon = B.assign(mo=B.date.str[:7]).groupby("mo")["R0.5"].sum()
        eq = np.cumsum(B["R0.5"].values); streak = mx = 0
        for x in B["R0.5"].values: streak = streak + 1 if x < 0 else 0; mx = max(mx, streak)
        say(f"B6 {name}: total {eq[-1]:+.1f} R, max drawdown {(eq - np.maximum.accumulate(eq)).min():.1f} R, longest losing streak {mx}, months up {np.mean(mon > 0):.0%}")
        say("   " + " ".join(f"{m[2:]}:{v:+.0f}" for m, v in mon.items()))
    import json, datetime
    def bk(name, legs, bid):
        B = book(T, legs); r = B["R0.5"].values; d = st(r); eq = np.cumsum(r); yrs = (pd.to_datetime(B.date).max() - pd.to_datetime(B.date).min()).days / 365.25
        streak = mx = 0
        for x in r: streak = streak + 1 if x < 0 else 0; mx = max(mx, streak)
        mon = B.assign(y=B.date.str[:4], mo=B.date.str[5:7].astype(int)).groupby(["y", "mo"])["R0.5"].sum()
        months = {y: [round(float(mon.get((y, m), 0.0)), 2) for m in range(1, 13)] for y in sorted(set(B.date.str[:4]))}
        ys = [dict(year=int(y), n=int(len(g)), R=round(float(g["R0.5"].sum()), 2), win=round(float((g["R0.5"] > 0).mean() * 100), 1), avg=round(float(g["R0.5"].mean()), 3)) for y, g in B.groupby("year")]
        brk = {c: {str(v): dict(n=int(len(g)), R=round(float(g["R0.5"].mean()), 3)) for v, g in B.groupby(c)} for c in ("side", "zone", "dow")}
        rng2 = np.random.default_rng(9); n1 = int(len(r) / yrs); sims = rng2.choice(r, (5000, n1)); tot = sims.sum(1); risk = {}
        for rk in (0.005, 0.01, 0.02):
            e2 = np.cumprod(1 + sims * rk, axis=1); dd2 = (e2 / np.maximum.accumulate(e2, axis=1) - 1).min(1)
            risk[str(rk)] = dict(median=round(float(np.median(e2[:, -1]) - 1) * 100, 1), p5=round(float(np.percentile(e2[:, -1], 5) - 1) * 100, 1), dd5=round(float(np.percentile(dd2, 5)) * 100, 1))
        stopped = B[B.mae >= 1.0]
        return dict(id=bid, name=name, n=d["n"], win=round(d["win"] * 100, 1), R=round(d["R"], 3), t=round(d["t"], 2), tot=round(float(eq[-1]), 1),
                    maxdd=round(float((eq - np.maximum.accumulate(eq)).min()), 1), streak=mx, months_up=round(float(np.mean(mon > 0)) * 100, 0),
                    trades_yr=round(len(r) / yrs, 1), R_yr=round(float(eq[-1]) / yrs, 1), costs={str(c): round(float(B[f"R{c}"].mean()), 3) for c in (0.5, 1.0, 1.5)},
                    reach={str(x): round(float(np.mean(B.mfe >= x)) * 100, 0) for x in (0.5, 1.0, 1.5, 2.0, 3.0)}, stopped=round(len(stopped) / len(B) * 100, 0),
                    stopped_half=round(float(np.mean(stopped.mfe >= 0.5)) * 100, 0), min_win=float(B[B["R0.5"] > 0].mins.median()), min_loss=float(B[B["R0.5"] < 0].mins.median()),
                    breakdown=brk, years=ys, months=months, curve=[[dt, round(float(v), 2)] for dt, v in zip(B.date, eq)], trades=[round(float(x), 3) for x in r],
                    mc=dict(n_year=n1, p_losing=round(float(np.mean(tot < 0)) * 100, 1), median=round(float(np.median(tot)), 1), p5=round(float(np.percentile(tot, 5)), 1),
                            p95=round(float(np.percentile(tot, 95)), 1), risk=risk))
    groups = [dict(zones=zs, window=wn, n=d["n"], win=round(d["win"] * 100, 1), R=round(d["R"], 3), t=round(d["t"], 2), tot=round(d["tot"], 1))
              for (zs, wn), g in T.groupby(["zones", "window"]) if (d := st(g["R0.5"]))]
    J_ = dict(generated=datetime.date.today().isoformat(), stop_pts=round(float(now), 1), years="2023-2026",
              books=[bk(n, l, b) for (n, l), b in zip(BOOKS.items(), ("clean", "v1"))], checks=CK, groups=groups)
    lab = os.path.join(H, "..", "lab"); os.makedirs(lab, exist_ok=True)
    json.dump(J_, open(os.path.join(lab, "avp.json"), "w"), default=float)
    say(f"Edge Lab data -> research/lab/avp.json (AVP Pierce page)")
    T.drop(columns=["i", "k", "sd", "m"]).to_csv(os.path.join(H, "avp_engine2_trades.csv"), index=False)
    say("\nTrust the engine only if A1 = OK, A2 = OK, A3 <= 0, A4 real beats >= 90%. B shows what the trade looks like.")
    open(os.path.join(H, "avp_engine2_results.txt"), "w").write("\n".join(OUT) + "\n")
