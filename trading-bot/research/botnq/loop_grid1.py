"""Loop iteration 1: grid over N / bias / pick / entry / trades per window for bot_rule.signals."""
import itertools, pandas as pd, bot_rule as R
from charts import load
X = load(); T = pd.read_csv("trades_fixed.csv"); days = sorted(T.date.unique()); Xd = R.day_frames(X, days); rows = []
for N, bt, pick, entry, mw in itertools.product((15, 30, 60), (None, "15min", "1h"), (0, 1, 2), ("level", "close", "fvg"), (1, 2)):
    P = dict(R.P0, N=N, bias_tf=bt, pick=pick, entry=entry, max_win=mw)
    S = {d: R.signals(X, d, P) for d in days}; h, n, p = R.score(S, T, Xd, reps=200)
    rows.append((N, bt or "-", pick, entry, mw, h, n, round(n / len(days), 1), p))
D = pd.DataFrame(rows, columns=["N", "bias", "pick", "entry", "per_win", "hits", "signals", "per_day", "p"])
D["prec"] = (D.hits / D.signals).round(2); D = D.sort_values(["p", "hits"], ascending=[True, False])
D.to_csv("loop_grid1.csv", index=False); print(len(D), "rules"); print(D.head(15).to_string(index=False))
print(f"p<0.01: {(D.p < 0.01).sum()} (luck ~{0.01 * len(D):.1f}) | p<0.05: {(D.p < 0.05).sum()} (luck ~{0.05 * len(D):.1f})")
