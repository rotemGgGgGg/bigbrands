"""THE ALGO v1 - the full dollar backtest behind Edge Lab's 'The Algo' page. Writes research/lab/algo.json.

Rules (frozen; this is RDM with an emergency stop - research/creative/d_confirm.py, d_risk.py):
  09:45 New York. 'Today' = the 09:44 close vs the 09:00 open. 'Yesterday' = yesterday's RTH candle (09:30 open -> 15:59 close).
  If they point opposite ways -> enter in TODAY's direction at the 09:44 close. One trade a day, NQ, 1 contract.
  Emergency stop 1.00% (100 bp) from the entry, filled 1 tick worse. Otherwise flat at the 15:45 close.
Costs: 1 NQ point per round trip ($20: commission + slippage), plus 1 tick on a stop fill.
Split shown: 2012-2019 / 2020-2026. NOT a blind test: the family was found on 2012-2021 data (theory factory) and the 1%
stop was picked from d_risk.py's table over all years. Data: Databento NQ.v.0 1-minute (2011 only feeds yesterday).

    python lab\\algo_build.py           (writes lab/algo.json; then republish the page)
"""
import os, sys, json, math, datetime as dt, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr"))
PT, COST, TICK, STOP, EOD = 20.0, 1.0, 0.25, 0.01, 1305
IS_YEARS, OOS_FROM = (2012, 2019), 2020


def signals(S):
    """-> list of (i, d) for every trade day i (S = sessions 18:00-17:00 NY, minute 0 = 18:00)."""
    out = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if (s["d"] - y["d"]).days > 4: continue
        ys = np.sign(float(y["c"][1319]) - float(y["o"][930]))
        ts = np.sign(float(s["c"][944]) - float(s["o"][900]))
        if ys != 0 and ts != 0 and ts != ys: out.append((i, int(ts)))
    return out


def trade(s, d):
    """-> (entry, exit, net points, stopped)."""
    e = float(s["c"][944]); st = e * (1 - d * STOP)
    lo, hi = s["l"][945:EOD + 1], s["h"][945:EOD + 1]
    hit = np.flatnonzero(lo <= st) if d > 0 else np.flatnonzero(hi >= st)
    if len(hit): x = st - d * TICK; stopped = True
    else: x = float(s["c"][EOD]); stopped = False
    return e, x, d * (x - e) - COST, stopped


def metrics(T, days):
    """T: DataFrame of trades (day, usd, side); days: every session date in the window (for daily Sharpe)."""
    if not len(T): return {}
    u = T.usd.values; w, l = u[u > 0], u[u <= 0]
    daily = pd.Series(0.0, index=pd.DatetimeIndex(days)); daily.loc[T.day] = T.set_index("day").usd.groupby(level=0).sum()
    eq = daily.cumsum(); dd = eq - eq.cummax()
    under, run = 0, 0
    for v in dd.values: run = run + 1 if v < 0 else 0; under = max(under, run)
    m = daily.groupby([daily.index.year, daily.index.month]).sum(); m = m[m.index.isin(set(zip(T.day.dt.year, T.day.dt.month)))]
    y = T.groupby(T.day.dt.year).usd.sum()
    neg = daily[daily < 0]
    return dict(net=round(float(u.sum())), trades=int(len(u)), pf=round(float(w.sum() / -l.sum()), 2) if l.sum() < 0 else None,
                win=round(100 * len(w) / len(u), 1), avg=round(float(u.mean())), avg_win=round(float(w.mean())) if len(w) else None,
                avg_loss=round(float(l.mean())) if len(l) else None, payoff=round(float(w.mean() / -l.mean()), 2) if len(w) and len(l) else None,
                sharpe=round(float(daily.mean() / daily.std() * math.sqrt(252)), 2), sortino=round(float(daily.mean() / neg.std() * math.sqrt(252)), 2) if len(neg) > 1 else None,
                t=round(float(u.mean() / u.std(ddof=1) * math.sqrt(len(u))), 2), maxdd=round(float(dd.min())), underwater=int(under),
                months_pos=round(100 * float((m > 0).mean()), 0), best_month=round(float(m.max())), worst_month=round(float(m.min())),
                years_pos=int((y > 0).sum()), years=int(len(y)), long_net=round(float(T[T.side > 0].usd.sum())), short_net=round(float(T[T.side < 0].usd.sum())),
                stops=int(T.stopped.sum()), worst_trade=round(float(u.min())), best_trade=round(float(u.max())))


def build(S):
    rows = []
    for i, d in signals(S):
        s = S[i]
        if s["d"].year < IS_YEARS[0]: continue
        e, x, pts, stp = trade(s, d)
        rows.append(dict(day=pd.Timestamp(s["d"].date()), side=d, entry=round(e, 2), exit=round(x, 2), pts=round(pts, 2), usd=round(pts * PT, 2), stopped=stp))
    T = pd.DataFrame(rows)
    alldays = [pd.Timestamp(s["d"].date()) for s in S if s["d"].year >= IS_YEARS[0]]
    isd = [d for d in alldays if d.year <= IS_YEARS[1]]; osd = [d for d in alldays if d.year >= OOS_FROM]
    Ti, To = T[T.day.dt.year <= IS_YEARS[1]], T[T.day.dt.year >= OOS_FROM]
    daily = pd.Series(0.0, index=pd.DatetimeIndex(alldays)); daily.loc[T.day] = T.set_index("day").usd.groupby(level=0).sum()
    eq = daily.cumsum(); dd = eq - eq.cummax()
    years = []
    for yv, g in T.groupby(T.day.dt.year):
        e2 = g.usd.cumsum(); d2 = e2 - e2.cummax().clip(lower=0)
        w, l = g.usd[g.usd > 0].sum(), -g.usd[g.usd <= 0].sum()
        years.append(dict(year=int(yv), data="In-sample" if yv <= IS_YEARS[1] else "Out-of-sample", trades=int(len(g)), net=round(float(g.usd.sum())),
                          win=round(100 * float((g.usd > 0).mean()), 1), pf=round(float(w / l), 2) if l > 0 else None, maxdd=round(float(min(d2.min(), 0)))))
    months = {}
    for (yv, mv), v in daily.groupby([daily.index.year, daily.index.month]).sum().items():
        months.setdefault(str(yv), [None] * 12)[mv - 1] = round(float(v))
    step = max(1, len(eq) // 1500)                                          # thin the curve for the page
    curve = [[d.strftime("%Y-%m-%d"), round(float(v)), round(float(x))] for d, v, x in zip(eq.index[::step], eq.values[::step], dd.values[::step])]
    if curve[-1][0] != eq.index[-1].strftime("%Y-%m-%d"): curve.append([eq.index[-1].strftime("%Y-%m-%d"), round(float(eq.iloc[-1])), round(float(dd.iloc[-1]))])
    return dict(
        name="The Algo", version="v1 · RDM + emergency stop", built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        market="NQ futures", size="1 NQ ($20/pt)", cost="1 NQ point per round trip ($20) + 1 tick on stop fills",
        rule=["09:45 New York: today's move (09:44 close vs the 09:00 open) against yesterday's RTH candle (09:30 → 16:00).",
              "If they disagree: enter in today's direction at the 09:44 close. One trade a day.",
              "Emergency stop 1% from the entry. Otherwise flat at 15:45."],
        split=dict(is_="2012–2019", oos="2020–" + str(T.day.dt.year.max())),
        first=T.day.min().strftime("%Y-%m-%d"), last=T.day.max().strftime("%Y-%m-%d"),
        all=metrics(T, alldays), is_=metrics(Ti, isd), oos=metrics(To, osd),
        years=years, months=months, curve=curve,
        recent=[dict(day=r.day.strftime("%Y-%m-%d"), side="Long" if r.side > 0 else "Short", entry=r.entry, exit=r.exit, usd=r.usd, stopped=bool(r.stopped))
                for r in T.tail(15).iloc[::-1].itertuples()],
        live=dict(status="paper not started", days=[]))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); A = build(S)
    json.dump(A, open(os.path.join(H, "algo.json"), "w"), separators=(",", ":"))
    a, i, o = A["all"], A["is_"], A["oos"]
    print(f"{a['trades']} trades {A['first']} .. {A['last']} | net ${a['net']:,} | PF {a['pf']} | win {a['win']}% | Sharpe {a['sharpe']} | max DD ${a['maxdd']:,}")
    print(f"  in-sample  {A['split']['is_']}: ${i['net']:,}  PF {i['pf']}  t {i['t']}  |  out-of-sample {A['split']['oos']}: ${o['net']:,}  PF {o['pf']}  t {o['t']}  DD ${o['maxdd']:,}")
    print("  years: " + "  ".join(f"{y['year']}:{y['net'] / 1000:+.1f}k" for y in A["years"]))
    print("-> lab/algo.json written. Then:  git add lab/algo.json  &  git commit -m \"algo.json\"  &  git push   (so the page and Lovable get the numbers)")
