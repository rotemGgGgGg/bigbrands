"""Noise Band (allo settings) with the paper's volatility sizing (Zarattini-Aziz-Barbon 2024):
weight = min(4, target daily vol / realised daily vol of the last 14 sessions). Rule from the paper, not tuned.
Compared with fixed 1x on % returns. Target 2% (paper) and 1% shown; nothing is chosen on 2020-26.

    python allo/nb_sizing.py
"""
import numpy as np, pandas as pd
import noise_band as nb

if __name__ == "__main__":
    D = nb.days(); r = nb.run(D, "allo", start=25)
    cl = pd.Series([x[4][-1] for x in D], index=[x[0] for x in D])
    vol = cl.pct_change().rolling(14).std().shift(1).reindex(r.index)      # known before the day starts
    ret = r.pts / r.open
    print("Noise Band sizing            | 2011-19 Sharpe   t   maxDD%  avg lev | 2020-26 Sharpe   t   maxDD%  avg lev")
    for name, w in (("fixed 1x", pd.Series(1.0, index=r.index)),
                    ("vol target 1%, cap 4x", (0.01 / vol).clip(upper=4)),
                    ("vol target 2%, cap 4x", (0.02 / vol).clip(upper=4))):
        x = (ret * w).dropna(); line = f"  {name:27}"
        for a, b in ((2011, 2019), (2020, 2026)):
            y = x[(x.index.year >= a) & (x.index.year <= b)]; eq = (1 + y).cumprod()
            dd = (eq / eq.cummax() - 1).min() * 100; lv = w.reindex(y.index).mean()
            line += f" | {y.mean() / y.std() * np.sqrt(252):6.2f} {y.mean() / y.std() * np.sqrt(len(y)):5.2f} {dd:7.1f} {lv:7.2f}"
        print(line)
