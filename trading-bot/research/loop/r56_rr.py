"""Round 56 risk : reward - average winning night vs average losing night, from loop/r56_trades.csv (r56_deep.py).
    python loop\\r56_rr.py
"""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
A = pd.read_csv(os.path.join(H, "r56_trades.csv"), parse_dates=["session_date"])


def row(nm, x):
    w, l = x[x > 0], x[x <= 0]
    print(f"{nm:10} nights {len(x):5d} | win {100 * len(w) / len(x):4.1f}% | avg win ${w.mean():+8.2f} | avg loss ${l.mean():+8.2f}"
          f" | risk:reward 1 : {w.mean() / -l.mean():.2f} | biggest win ${w.max():+8.0f} | biggest loss ${l.min():+8.0f}")


u = A["usd_per_MNQ"]; y = A["session_date"].dt.year
print("1 MNQ, after cost, no stop (risk:reward = average winning night / average losing night)\n")
row("2012-26", u); row("2012-19", u[y <= 2019]); row("2020-26", u[y >= 2020])
for k in sorted(set(y)): row(str(k), u[y == k])
