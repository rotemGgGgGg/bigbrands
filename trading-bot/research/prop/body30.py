"""BODY 30 - the user's rule on NQ: a 1-minute candle whose BODY is >= 30 pts (close - open) -> long at its close; a body
<= -30 -> short. Stops, targets and holding time are the dials. Everything below is fixed BEFORE the run.

  entry    the close of the signal candle (cost 0.5 pt covers the slippage into the next minute)
  target   5, 8, 10, 15, 20, 30, 40, 60 pts          stop  5, 8, 10, 15, 20, 30, 40, 60 pts
  hold     at most 15 min / 60 min / to the flat time (15:55 NY), then out at that minute's close
  session  RTH = signals 09:30-15:54 | ETH = signals 18:00-15:54 (both flat at 15:55)
  one trade at a time (a signal while in a trade is skipped); 1-min order unknown -> stop before target in the same minute
  8 x 8 x 3 x 2 = 384 variants

THREE VERSIONS, chosen on 2023-24 only (n >= 100), each judged ONCE on 2025-26:
  V1 PROP / STREAK  highest win rate among the variants with avg > 0 after cost   (long winning streaks, small daily swings)
  V2 DURABLE        highest t-stat among the variants with win rate >= 55 %         (holds up: good odds and good edge)
  V3 BEST           highest t-stat overall                                          (best edge per unit of noise)
  gate for each: avg > 0, t >= 2, n >= 100, above the 95th pct of 200 random-side twins (same entries, same exits,
  coin-flip side). 2020-22 = information only. Reported for each: win rate, avg, $, longest / average winning streak,
  longest losing streak, average loss, worst drawdown.

    python prop\\body30.py               (~1-5 min)  -> prop\\body30_results.txt + prop\\body30_grid.csv
    python prop\\body30.py --csv FILE    a 1-min csv with date,ny,o,h,l,c (information only)
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
BODY, COST = float(os.environ.get("BODY_PTS", 30)), 0.5          # BODY_PTS: engine tests only
TGTS = STOPS = (5, 8, 10, 15, 20, 30, 40, 60)
HOLDS = (15, 60, None)
SESS = {"RTH": J(9, 30), "ETH": 0}; FLAT = J(15, 55)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def signals(S, sess_start):
    """-> per signal: day index, year, minute, side, and for BOTH sides the first minute (offset) each stop / target is hit
    and the closes along the way (so any variant and the random-side twins are cheap)"""
    sig = []
    for di, s in enumerate(S):
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]
        body = c - o
        for m in np.nonzero(np.abs(body[sess_start:FLAT]) >= BODY)[0] + sess_start:
            e = c[m]; hh, ll, cc = h[m + 1:FLAT + 1], l[m + 1:FLAT + 1], c[m + 1:FLAT + 1]
            if not len(cc): continue
            first = {}
            for sd in (1, -1):
                fav = (hh - e) if sd == 1 else (e - ll); adv = (e - ll) if sd == 1 else (hh - e)
                first[sd] = ({t: (np.argmax(fav >= t) if (fav >= t).any() else 10 ** 6) for t in TGTS},
                             {x: (np.argmax(adv >= x) if (adv >= x).any() else 10 ** 6) for x in STOPS})
            sig.append(dict(di=di, y=s["d"].year, m=m, side=1 if body[m] > 0 else -1, e=e, cc=cc, first=first))
    return sig


def trade(g, side, tgt, stop, hold):
    """-> (pts before cost, exit minute) for one signal"""
    ft, fs = g["first"][side][0][tgt], g["first"][side][1][stop]; n = len(g["cc"])
    lim = n - 1 if hold is None else min(hold - 1, n - 1)
    if fs <= ft and fs <= lim: return -stop, g["m"] + 1 + fs
    if ft < fs and ft <= lim: return tgt, g["m"] + 1 + ft
    return (g["cc"][lim] - g["e"]) * side, g["m"] + 1 + lim


def book(sig, years, tgt, stop, hold, rng=None):
    out, busy = [], (-1, -1)
    for g in sig:
        if not years[0] <= g["y"] <= years[1]: continue
        if (g["di"], g["m"]) <= busy: continue                      # still in the previous trade
        sd = g["side"] if rng is None else (1 if rng.random() < 0.5 else -1)
        p, xm = trade(g, sd, tgt, stop, hold); out.append((g["y"], p - COST)); busy = (g["di"], xm)
    return np.array(out, float).reshape(-1, 2)


def runs(win):
    w, l, cur, k = [], [], None, 0
    for x in win:
        if x == cur: k += 1
        else:
            if cur is not None: (w if cur else l).append(k)
            cur, k = x, 1
    if cur is not None: (w if cur else l).append(k)
    return np.array(w or [0]), np.array(l or [0])


def stats(B):
    p = B[:, 1] if len(B) else np.array([]); n = len(p)
    if n < 2: return dict(n=n, win=np.nan, avg=np.nan, t=np.nan, tot=np.nan)
    sd = p.std(ddof=1); return dict(n=n, win=100 * (p > 0).mean(), avg=p.mean(), t=p.mean() / sd * np.sqrt(n) if sd > 0 else np.nan, tot=p.sum())


def detail(B):
    p = B[:, 1]; w, l = runs(p > 0); loss = p[p <= 0]; eq = np.cumsum(p); dd = (eq - np.maximum.accumulate(eq)).min()
    return (f"win streak longest {w.max()}, avg {w.mean():.1f} | lose streak longest {l.max()} | avg loss {loss.mean() if len(loss) else 0:+.1f} pts"
            f" | worst drawdown {dd:+.0f} pts = MNQ ${2 * dd:+,.0f} / NQ ${20 * dd:+,.0f}")


def fmt(st):
    return f"n {st['n']:5d}  win {st['win']:5.1f}%  avg {st['avg']:+6.2f} pts (MNQ ${2 * st['avg']:+.2f})  total {st['tot']:+7.0f}  t {st['t']:+5.2f}" if st["n"] > 1 else f"n {st['n']}"


def load_csv(f):
    df = pd.read_csv(f); t = pd.DatetimeIndex(pd.to_datetime(df["date"] + " " + df["ny"])); df.index = t
    df["sess"] = (t + pd.Timedelta(hours=6)).normalize(); S = []
    for d, g in df.groupby("sess"):
        if len(g) < 600 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=1380, freq="1min")); r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        S.append(dict(d=d, **{k: r[k].values.astype(float) for k in "ohlc"}))
    return S


if __name__ == "__main__":
    if "--csv" in sys.argv:
        S = load_csv(sys.argv[sys.argv.index("--csv") + 1]); yy = (S[0]["d"].year, S[-1]["d"].year)
        say(f"CSV {S[0]['d'].date()} .. {S[-1]['d'].date()} - information only")
        for sn, a in SESS.items():
            sig = signals(S, a); say(f"{sn}: {len(sig)} signals")
            best = sorted(((stats(book(sig, yy, t, x, h)), t, x, h) for t, x, h in itertools.product(TGTS, STOPS, HOLDS)), key=lambda r: -r[0]["avg"])
            for st, t, x, h in best[:5]: say(f"  target {t:2d} stop {x:2d} hold {str(h or 'flat'):>4}: {fmt(st)}")
        sys.exit()
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ"); S = [s for s in dfr_zones.load() if s["d"].year >= 2020]
    say(f"BODY 30 on NQ: 1-min body >= {BODY:.0f} pts -> trade its direction at its close. cost {COST} pt. {len(S)} sessions 2020-26\n")
    rows, SIG = [], {}
    for sn, a in SESS.items():
        SIG[sn] = sig = signals(S, a)
        say(f"{sn}: {len(sig)} signals 2020-26 ({sum(g['y'] in (2023, 2024) for g in sig)} in 2023-24)")
        for t, x, h in itertools.product(TGTS, STOPS, HOLDS):
            rows.append(dict(session=sn, target=t, stop=x, hold=h or "flat", **stats(book(sig, (2023, 2024), t, x, h))))
    G = pd.DataFrame(rows); G.to_csv(os.path.join(H, "body30_grid.csv"), index=False); G = G[G.n >= 100]
    say(f"\n2023-24: {len(G)} variants with n >= 100; {int((G.avg > 0).sum())} positive after cost\n")
    say("top 10 by t-stat on 2023-24:")
    for _, r in G.sort_values("t", ascending=False).head(10).iterrows():
        say(f"  {r.session} target {r.target:2d} stop {r.stop:2d} hold {str(r.hold):>4}: n {r.n:5.0f} win {r.win:5.1f}% avg {r.avg:+6.2f} t {r.t:+5.2f}")
    picks = {}
    pos = G[G.avg > 0]
    picks["V1 PROP / STREAK (highest win rate with avg > 0)"] = (pos if len(pos) else G).sort_values("win", ascending=False).iloc[0]
    w55 = G[G.win >= 55]
    picks["V2 DURABLE (highest t with win >= 55 %)"] = (w55 if len(w55) else G).sort_values("t", ascending=False).iloc[0]
    picks["V3 BEST (highest t overall)"] = G.sort_values("t", ascending=False).iloc[0]
    if not len(pos): say("\n(no variant was positive on 2023-24: V1 falls back to the highest win rate overall)")
    if not len(w55): say("(no variant had win >= 55 %: V2 falls back to the highest t overall)")
    for name, r in picks.items():
        h = None if r.hold == "flat" else int(r.hold); sig = SIG[r.session]; t, x = int(r.target), int(r.stop)
        A, Bk, Ck = (book(sig, y, t, x, h) for y in ((2023, 2024), (2025, 2026), (2020, 2022)))
        sb = stats(Bk); rng = np.random.default_rng(11)
        tw = np.array([stats(book(sig, (2025, 2026), t, x, h, rng))["avg"] for _ in range(200)]); p95 = np.nanpercentile(tw, 95)
        gate = sb["n"] >= 100 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95
        say(f"\n===== {name}: {r.session}, target {t}, stop {x}, hold {r.hold}")
        say(f"  2023-24 (chosen): {fmt(stats(A))}")
        say(f"  2025-26 (JUDGE):  {fmt(sb)}")
        say(f"     {detail(Bk) if len(Bk) else ''}")
        say(f"     random-side twins: median {np.nanmedian(tw):+.2f}, 95th pct {p95:+.2f}")
        say(f"     GATE: avg>0 {sb['avg'] > 0} | t>=2 {sb['t'] >= 2} | beats twins {sb['avg'] > p95}  ->  {'PASS' if gate else 'FAIL'}")
        say(f"  2020-22 (info):   {fmt(stats(Ck))}")
        if len(Bk): say("  by year: " + " | ".join(f"{y}: {stats(Bk[Bk[:, 0] == y])['avg']:+.2f}" for y in sorted(set(Bk[:, 0].astype(int)))))
    open(os.path.join(H, "body30_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
