"""Loop #11: are the stories a winners-only sample? On the 2m break set (loop #9 best ceiling: every fresh 2m break of
the prior 30 min, close entry, his windows), label each signal WIN if +TP comes before -SL (1m bars, same-bar = loss).
If his posted trades are the bot's winners, the matched signals should be wins and the selection 'winners only'
should cut the extras a lot while keeping his trades."""
import pandas as pd
from charts import load, agg
import bot_rule as br
X1 = load(); T = pd.read_csv("trades_fixed.csv"); days = sorted(T.date.unique()); Xd = br.day_frames(X1, days)
X = agg(X1, "2min")
def outcome(d0, il, px, s, tp, sl):
    t = d0 + pd.Timedelta(minutes=il - 420 + 2)          # after the 2m bar closes
    F = X1[(X1.index >= t) & (X1.index < t + pd.Timedelta("90min"))]
    for r in F.itertuples():
        up, dn = (r.h - px, px - r.l) if s == 1 else (px - r.l, r.h - px)
        if dn >= sl: return False
        if up >= tp: return True
    return False
def is_hit(d, il, px, s):
    return any((1 if t.side == "long" else -1) == s and int(t.t0[:2]) * 60 + int(t.t0[3:]) - 3 <= il <= int(t.t1[:2]) * 60 + int(t.t1[3:]) + 3
               and abs(px - t.epx) <= 12 for t in T[T.date == d].itertuples())
for N in (30, 60):
    P = dict(windows=((330, 450), (565, 755)), bias_tf=None, N=N // 2, pick=0, max_win=99, entry="close")
    S0 = {d: br.signals(X, d, P) for d in days}
    for tp, sl in ((15, 30), (20, 40), (15, 60)):
        rows = [(d, il, px, s, is_hit(d, il, px, s), outcome(pd.Timestamp(d), il, px, s, tp, sl)) for d, v in S0.items() for il, px, s in v]
        D = pd.DataFrame(rows, columns=["d", "il", "px", "s", "hit", "win"])
        Sw = {d: [(il, px, s) for _, il, px, s, h, w in D[D.d == d].itertuples(index=False) if w] for d in days}
        h, n, p = br.score(Sw, T, Xd, reps=200)
        print(f"N{N} TP{tp}/SL{sl}: matched signals win {D[D.hit].win.mean():.0%} | extras win {D[~D.hit].win.mean():.0%} | "
              f"winners-only: {h}/21 hits at {n / len(days):.1f}/day (p {p:.3f})")
