"""CANDLE 30 - the user's rule on NQ: when a candle has moved 30 points from its open, go with it (up = long, down = short),
target 10 points. The rule gives no stop, so stops are part of the test (pre-registered here, before any run):

  candle      1 / 3 / 5 / 15 min (clock-aligned)       trigger  price reaches candle open +/- 30 pts
  entry       at open +/- 30 (a stop order; cost covers slippage)                       target  +10 pts
  stop        10 / 20 / 30 pts (30 = back to the candle open) / none (held to the flat time)
  session     RTH 09:30-15:55 NY (flat 15:55) or ETH 18:00-15:55 (flat 15:55)
  cost        0.5 pt per trade (stress: 1.0)       one trade at a time; a new trade only on a later candle
  1-min order unknown -> conservative: in the entry minute only a CLOSE beyond the stop counts and the target does not;
  from the next minute the stop is checked before the target. Both sides hit 30 in the same minute -> skipped.

GATES (fixed now): variant chosen on 2023-24 only (best avg pts, n >= 100). Judged once on 2025-26:
  avg > 0 after 0.5 cost, t >= 2, n >= 100, and above the 95th percentile of 200 random-side twins (same entries, same
  exits, coin-flip direction). 2020-22 = information only.

    python prop\\candle30.py                 (~2-6 min)  -> prop\\candle30_results.txt
    python prop\\candle30.py --csv FILE      any 1-min csv with date,ny,o,h,l,c (e.g. botnq\\nov_full_1m.csv)
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
TFS, STOPS, SESS = (1, 3, 5, 15), (10, 20, 30, None), {"RTH": (J(9, 30), J(15, 55)), "ETH": (0, J(15, 55))}
TRIG, TGT, COST = float(os.environ.get("CANDLE_TRIG", 30)), 10.0, 0.5      # CANDLE_TRIG: engine tests only
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def load_csv(f):
    df = pd.read_csv(f); t = pd.DatetimeIndex(pd.to_datetime(df["date"] + " " + df["ny"]))
    df.index = t; df["sess"] = (t + pd.Timedelta(hours=6)).normalize(); S = []
    for d, g in df.groupby("sess"):
        if len(g) < 600 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=1380, freq="1min")); r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        S.append(dict(d=d, **{k: r[k].values.astype(float) for k in "ohlc"}))
    return S


def day_trades(s, tf, stop, sess, rng=None, fade=False):
    """-> list of (side, pts before cost) for one session. rng given = random-side twin (same triggers, coin-flip side)."""
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]; a, b = sess; out = []; m = a
    while m < b:
        c0 = a + (m - a) // tf * tf; op = o[c0]
        tt = 0.25 if fade else 0.0                       # FADE = limit order: needs a trade 1 tick through the price
        up, dn = h[m] - op >= TRIG + tt, op - l[m] >= TRIG + tt
        if not (up or dn) or (up and dn): m += 1; continue
        e = op + (1 if up else -1) * TRIG
        side = ((-1 if up else 1) if fade else (1 if up else -1)) if rng is None else (1 if rng.random() < 0.5 else -1)
        sl = e - side * stop if stop else None; tp = e + side * TGT; res = None
        if sl is not None and (c[m] - sl) * side <= 0: res = (sl - e) * side      # entry minute: close beyond the stop
        j = m + 1
        while res is None and j < b:
            if sl is not None and ((l[j] <= sl) if side == 1 else (h[j] >= sl)): res = (sl - e) * side
            elif (h[j] >= tp) if side == 1 else (l[j] <= tp): res = TGT
            j += 1
        if res is None: res = (c[b - 1] - e) * side; j = b
        out.append((side, res))
        m = a + -(-(max(j, c0 + tf) - a) // tf) * tf                    # next trade: from the next candle that starts flat
    return out


def book(S, years, tf, stop, sname, fade=False):
    rows = [(s["d"].year, sd, p) for s in S if years[0] <= s["d"].year <= years[1] for sd, p in day_trades(s, tf, stop, SESS[sname], fade=fade)]
    return np.array(rows, float).reshape(-1, 3)


def stats(R, cost=COST):
    if not len(R): return dict(n=0, win=np.nan, avg=np.nan, tot=np.nan, t=np.nan)
    p = R[:, 2] - cost; n = len(p); sd = p.std(ddof=1) if n > 1 else np.nan
    return dict(n=n, win=100 * (p > 0).mean(), avg=p.mean(), tot=p.sum(), t=p.mean() / sd * np.sqrt(n) if sd and sd > 0 else np.nan)


def twins(S, years, tf, stop, sname, k=200, seed=7):
    """random-side twins: same triggers, coin-flip direction, same exits -> avg pts after cost, k times"""
    rng = np.random.default_rng(seed); days = [s for s in S if years[0] <= s["d"].year <= years[1]]; res = []
    for _ in range(k):
        p = [r - COST for s in days for _, r in day_trades(s, tf, stop, SESS[sname], rng)]
        res.append(np.mean(p) if p else np.nan)
    return np.array(res)


def fmt(st):
    return f"n {st['n']:5d}  win {st['win']:5.1f}%  avg {st['avg']:+6.2f}  total {st['tot']:+8.0f} pts  t {st['t']:+5.2f}" if st["n"] else "n     0"


if __name__ == "__main__":
    if "--csv" in sys.argv:
        S = load_csv(sys.argv[sys.argv.index("--csv") + 1]); y0, y1 = S[0]["d"].year, S[-1]["d"].year
        say(f"CSV {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) - information only, no gate")
        for sname in SESS:
            for tf in TFS:
                for st in STOPS:
                    say(f"{sname} {tf:2d}m stop {str(st or 'none'):>4}: {fmt(stats(book(S, (y0, y1), tf, st, sname)))}")
        sys.exit()
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ"); S = dfr_zones.load()
    say(f"CANDLE 30 on NQ: trigger {TRIG:.0f} pts from the candle open, target {TGT:.0f}, cost {COST} (pts per NQ; MNQ $ = pts x 2)")
    say(f"data {S[0]['d'].date()} .. {S[-1]['d'].date()}  ({len(S)} sessions)\n")
    grid = []
    for sname in SESS:
        for tf in TFS:
            for st in STOPS:
                A = stats(book(S, (2023, 2024), tf, st, sname)); grid.append((sname, tf, st, A))
                say(f"2023-24  {sname} {tf:2d}m stop {str(st or 'none'):>4}: {fmt(A)}")
    ok = [g for g in grid if g[3]["n"] >= 100]
    say()
    if not ok: say("No variant has 100 trades on 2023-24 -> the rule is too rare to judge. STOP."); sys.exit()
    sname, tf, st, A = max(ok, key=lambda g: g[3]["avg"])
    say(f"CHOSEN on 2023-24 (best avg, n >= 100): {sname} {tf}m candle, stop {st or 'none'}  ->  {fmt(A)}")
    B = book(S, (2025, 2026), tf, st, sname); sb = stats(B); sb2 = stats(B, 1.0)
    tw = twins(S, (2025, 2026), tf, st, sname); p95 = np.nanpercentile(tw, 95)
    say(f"JUDGE 2025-26 (once):  {fmt(sb)}")
    say(f"   cost 1.0 stress:     {fmt(sb2)}")
    say(f"   random-side twins:   median {np.nanmedian(tw):+.2f}, 95th pct {p95:+.2f} avg pts")
    gate = sb["n"] >= 100 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95
    say(f"   GATE: n>=100 {sb['n'] >= 100} | avg>0 {sb['avg'] > 0} | t>=2 {sb['t'] >= 2} | beats twins {sb['avg'] > p95}  ->  {'PASS' if gate else 'FAIL'}")
    C = stats(book(S, (2020, 2022), tf, st, sname)); say(f"   2020-22 (info only): {fmt(C)}")
    if sb["n"]:
        yrs = sorted(set(B[:, 0].astype(int))); say("   by year 2025-26: " + " | ".join(f"{y}: {stats(B[B[:, 0] == y])['avg']:+.2f} avg, n {int((B[:, 0] == y).sum())}" for y in yrs))
        say(f"   $ per MNQ per trade: {2 * sb['avg']:+.2f}   per NQ: {20 * sb['avg']:+.2f}")
    open(os.path.join(H, "candle30_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
