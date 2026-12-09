"""THE NEW BOOK in plain numbers (round 72 book: OLD + NB + ASIA-VXN + R31 + R40 + R54 + R58; weights as 71b).
Prints: return / drawdown by risk level and account size, win rate, risk : reward, trades a year - for the whole book
and for each leg. Nothing is chosen here; it only describes the book.
    python prop\\book_stats.py     (~20-40 min) -> prop\\book_stats_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5
from algo4 import dd
A3 = A5.A3
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
BOOK = A5.OLD + ["NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
LEVELS = (("careful", 0.05), ("normal", 0.10), ("bold", 0.15), ("aggressive", 0.20))
ACCOUNTS = (10_000, 25_000, 50_000, 100_000)


def rr(x):
    w, l = x[x > 0], x[x < 0]; return (w.mean() / -l.mean()) if len(w) and len(l) else np.nan


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S); F = A3.frame(A5.legs(S, D, 1.0))
    r10 = A5.combine(F, BOOK); r10 = r10[r10.index.year >= 2012]; yrs = len(set(r10.index.year))
    say(f"THE NEW BOOK - {r10.index[0].date()} .. {r10.index[-1].date()} ({yrs} years) | legs: {' + '.join(BOOK)} | cost 1 pt NQ\n")
    say("== RETURN BY RISK LEVEL (risk level = how much the book swings in a year)")
    say("  level       swing/yr | avg day at risk | return/yr | worst year | max drawdown | worst day")
    for nm, v in LEVELS:
        r = r10 * (v / 0.10); y = r.groupby(r.index.year).apply(lambda z: (1 + z).prod() - 1)
        say(f"  {nm:10}  {100 * v:5.0f}%   | {100 * v / np.sqrt(252):5.2f}%          | {100 * A5.ann(r):+6.1f}%  | {100 * y.min():+6.1f}%   | {100 * dd(r):+6.1f}%      | {100 * r.min():+5.2f}%")
    say("\n== IN DOLLARS (normal level, 10 % swing a year)")
    y = r10.groupby(r10.index.year).apply(lambda z: (1 + z).prod() - 1)
    for a in ACCOUNTS:
        say(f"  account ${a:>7,}: average year ${a * A5.ann(r10):>+9,.0f} | worst year ${a * y.min():>+9,.0f} | max drawdown ${a * dd(r10):>+9,.0f} | worst day ${a * r10.min():>+8,.0f}")
    act = r10[r10 != 0]; m = r10.groupby([r10.index.year, r10.index.month]).sum()
    say("\n== THE WHOLE BOOK")
    say(f"  winning days {100 * np.mean(act > 0):.1f}% | risk : reward (average winning day / average losing day) 1 : {rr(act):.2f}")
    say(f"  winning months {100 * np.mean(m > 0):.1f}% | winning years {int((y > 0).sum())}/{len(y)} | Sharpe {A3.shp(r10, 2012, 2026):+.2f}")
    say("\n== EACH LEG (a trade = a day the leg traded; win rate and risk : reward per trade, after cost)")
    say("  leg        trades/yr | win rate | risk : reward | share of the book's risk")
    for k in BOOK:
        x = F[k][(F.index.year >= 2012) & (F[k] != 0)]
        say(f"  {k:9}  {len(x) / yrs:8.0f}  | {100 * np.mean(x > 0):6.1f}%  | 1 : {rr(x):.2f}        | {100 / len(BOOK):.0f}%")
    tot = sum(((F[k] != 0) & (F.index.year >= 2012)).sum() for k in BOOK) / yrs
    say(f"  ALL LEGS   {tot:8.0f} trades a year (about {tot / 252:.1f} a trading day)")
    say("\n== YEAR BY YEAR (normal level)")
    say("  " + " | ".join(f"{k}: {100 * v:+.0f}%" for k, v in y.items()))
    open(os.path.join(H, "book_stats_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
