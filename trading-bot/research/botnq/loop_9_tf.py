"""Loop #9: the break rule on 2m / 3m / 5m bars (his TF column shows 2m-5m charts). Same scorer, same hit definition.
Ceiling = every fresh break 04:00-16:00 NY, no bias, no pick; then the windowed / biased / picked grid."""
import itertools, pandas as pd
from charts import load, agg
import bot_rule as br
X1 = load(); T = pd.read_csv("trades_fixed.csv"); days = sorted(T.date.unique()); Xd = br.day_frames(X1, days)
rows = []
for tf in (2, 3, 5):
    X = agg(X1, f"{tf}min")
    for mins, bias, pick, entry, win in itertools.product((30, 60), (None, "1h"), (0, 1, 2), ("level", "close"), ("all", "his")):
        if pick and win == "all": continue
        P = dict(windows=((240, 960),) if win == "all" else ((330, 450), (565, 755)), bias_tf=bias, N=mins // tf,
                 pick=pick, max_win=99 if pick == 0 else 1, entry=entry)
        S = {d: br.signals(X, d, P) for d in days}; h, n, p = br.score(S, T, Xd, reps=200)
        rows.append(dict(tf=tf, N=mins, bias=bias or "-", pick=pick, entry=entry, win=win, hits=h, per_day=round(n / len(days), 1), p=p))
D = pd.DataFrame(rows).sort_values(["hits", "p"], ascending=[False, True]); D.to_csv("loop_9_tf.csv", index=False)
print(D.head(15).to_string(index=False)); print("\nbest at <=4 signals/day:"); print(D[D.per_day <= 4].head(5).to_string(index=False))

