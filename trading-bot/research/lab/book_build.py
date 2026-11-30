"""THE BOOK - every LIVE, proven strategy combined into one algo. Writes research/lab/book.json (The Algo page reads it).

Legs (registry status LIVE, permutation p < 0.01):
  RDM     - NQ, the morning disagrees with yesterday -> go with today (trades.json 'rdm', normalised R)
  Gotobi  - USDJPY/EURJPY/GBPJPY gotobi-day fix flow (trades.json 'gotobi', normalised R)
Left out on purpose: RDM 1:10 and RDM Runner enter on the SAME signal as RDM (same days, same side) - adding them
would double one bet, not diversify. Everything WATCH or DEAD is out.
Weights: equal RISK - each leg scaled so its daily P&L has the same standard deviation on 2012-2019 (fixed there, then
kept). Units: 'book R' = 1 is the average absolute daily P&L of the combined book in 2012-2019.
Reported: per leg and combined - Sharpe (daily, annualised), years positive, max drawdown, correlation, 2012-19 vs
2020-26. No new fitting beyond the 2012-19 volatility scaling.

    python lab\\book_build.py        (runs anywhere - needs only lab/trades.json)
"""
import os, json, math, datetime as dt, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
LEGS = {"rdm": "RDM · NQ", "gotobi": "Gotobi · JPY"}


def daily(T, key):
    s = pd.Series(T[key]["r"], index=pd.to_datetime(T[key]["t"]).normalize())
    return s.groupby(level=0).sum()


def stats(x):
    x = x.astype(float); eq = x.cumsum(); dd = float((eq - eq.cummax()).min())
    y = x.groupby(x.index.year).sum(); sd = x.std()
    return dict(sharpe=round(float(x.mean() / sd * math.sqrt(252)), 2) if sd > 0 else None, total=round(float(x.sum()), 1),
                maxdd=round(dd, 1), years_pos=int((y > 0).sum()), years=int(len(y)), worst_year=round(float(y.min()), 1),
                best_year=round(float(y.max()), 1), days=int((x != 0).sum()))


def build(T):
    D = pd.DataFrame({k: daily(T, k) for k in LEGS})
    idx = pd.bdate_range(D.index.min(), D.index.max()); D = D.reindex(idx).fillna(0.0)
    IS = D.index.year <= 2019
    w = {k: 1.0 / D.loc[IS, k].std() for k in LEGS}
    W = D * pd.Series(w); book = W.sum(axis=1); unit = book[IS].abs().mean(); W, book = W / unit, book / unit
    per = lambda s: dict(all=stats(s), is_=stats(s[s.index.year <= 2019]), oos=stats(s[s.index.year >= 2020]))
    yrs = {int(y): {k: round(float(W[k][W.index.year == y].sum()), 1) for k in LEGS} | {"book": round(float(book[book.index.year == y].sum()), 1)} for y in sorted(set(W.index.year))}
    C = pd.concat([book.cumsum().rename("book")] + [W[k].cumsum() for k in LEGS], axis=1); step = max(1, len(C) // 1200)
    curve = [[d.strftime("%Y-%m-%d")] + [round(float(x), 2) for x in row] for d, row in zip(C.index[::step], C.values[::step])]
    return dict(name="The Book", built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                legs=[dict(id=k, name=n, weight=round(float(w[k] / sum(w.values())), 3)) for k, n in LEGS.items()],
                left_out=["RDM 1:10 and RDM Runner: same signal as RDM (would double one bet)", "WATCH and DEAD strategies"],
                units="book R (1 = average absolute daily P&L of the book in 2012-2019)",
                corr=round(float(D.loc[(D != 0).any(axis=1)].corr().iloc[0, 1]), 3),
                book=per(book), leg_stats={k: per(W[k]) for k in LEGS}, years=yrs, curve=curve, curve_keys=["book"] + list(LEGS),
                daily=dict(start=book.index[0].strftime("%Y-%m-%d"), dates=[d.strftime("%Y-%m-%d") for d in book.index[book != 0]],
                           r=[round(float(v), 3) for v in book[book != 0].values], n_days=int(len(book))),
                months={str(y): [round(float(v), 1) for v in book[book.index.year == y].groupby(book[book.index.year == y].index.month).sum().reindex(range(1, 13)).fillna(0).values]
                        for y in sorted(set(book.index.year))})


if __name__ == "__main__":
    B = build(json.load(open(os.path.join(H, "trades.json"))))
    json.dump(B, open(os.path.join(H, "book.json"), "w"), separators=(",", ":"))
    b = B["book"]
    print(f"weights {[(l['name'], l['weight']) for l in B['legs']]} | corr {B['corr']}")
    for name, s in [("BOOK", b)] + [(k, B["leg_stats"][k]) for k in LEGS]:
        print(f"  {name:7} Sharpe all {s['all']['sharpe']} | 2012-19 {s['is_']['sharpe']} | 2020-26 {s['oos']['sharpe']} | years + {s['all']['years_pos']}/{s['all']['years']} | max DD {s['all']['maxdd']} R | total {s['all']['total']} R")
