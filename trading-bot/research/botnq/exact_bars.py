"""What is special about his 25 exact bars? Lookback broken, size of the bar, which levels it crossed - vs every other bar
of the same length that moves the same way and breaks 30 minutes in 05:45-12:45 NY on the same days.
    python botnq/exact_bars.py -> botnq/exact_bars.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import mimic_factory as MF
X = MF.load(); T = pd.read_csv(os.path.join(H, "trades_exact.csv")); o, h, l, c, v = (X[k].values for k in "ohlcv"); ix = X.index; OUT = []
def say(s=""): print(s); OUT.append(s)
ses = (ix + pd.Timedelta("6h")).normalize(); m = ix.hour * 60 + ix.minute
def info(i, n, s):                                       # bar = minutes i..i+n-1, side s; everything mirrored so that 'up' = his way
    H_, L_ = (h, l) if s == 1 else (-l, -h); O, C = s * o[i], s * c[i+n-1]; hi, lo = H_[i:i+n].max(), L_[i:i+n].min(); r = {}
    look = 0
    while look < 1380 and i - look - 1 >= 0 and H_[i-look-1] < hi: look += 1
    look0 = 0
    while look0 < 1380 and i - look0 - 1 >= 0 and H_[i-look0-1] < O: look0 += 1       # already above at its open
    r["lookback broken (min)"], r["already above at open (min)"] = look, look0
    atr = np.mean(h[i-60:i] - l[i-60:i]); r["body / 60m avg 1m range"] = (C - O) / atr; r["range / same"] = (hi - lo) / atr
    r["volume x 60m avg"] = v[i:i+n].mean() / v[i-60:i].mean(); r["prior 10m move / atr"] = (O - s * o[i-10]) / atr; r["prior 30m move / atr"] = (O - s * o[i-30]) / atr; r["prior 60m move / atr"] = (O - s * o[i-60]) / atr
    r["pos in prior 60m range"] = (O - L_[i-60:i].min()) / (H_[i-60:i].max() - L_[i-60:i].min())
    for w in (5, 15, 30, 60, 240):                       # previous CLOSED clock bar of w minutes (4h grid from 18:00)
        k = i - ((m[i] - 1080) % w if w == 240 else m[i] % w); PH = H_[k-w:k].max(); r[f"crosses prev {w}m bar high"] = float(O <= PH < hi)
    a = np.flatnonzero(ses[:i] == ses[i]); y = np.flatnonzero(ses == ses[i] - pd.Timedelta(days=3 if ses[i].weekday() == 0 else 1)); mm = m[a]
    for nm, z in (("session (18:00)", a), ("Asia 20-00", a[(mm >= 1200)]), ("London 2-5", a[(mm >= 120) & (mm < 300)]), ("yesterday", y)):
        if len(z): PH = H_[z].max(); r[f"crosses {nm} high"] = float(O <= PH < hi)
    f = [H_[j] for j in range(i-60, i-2) if H_[j] > H_[j-2:j].max() and H_[j] >= H_[j+1:j+3].max()]
    r["crosses last 1m swing"] = float(bool(f) and O <= f[-1] < hi); r["unfilled 1m gap below, last 10m"] = float(any(L_[j] > H_[j-2] for j in range(i-10, i)))
    return r
R, B = [], []
for t in T.itertuples():
    il = lambda q: pd.Timestamp(t.date) + pd.Timedelta(minutes=int(q[:2]) * 60 + int(q[3:]) - 420); a = ix.get_loc(il(t.t0)); n = ix.get_loc(il(t.t1)) - a + 1; s = 1 if t.side == "long" else -1
    r = info(a, n, s); R.append(dict(date=t.date[5:], ny=ix[a].strftime("%H:%M"), side=t.side, **r)); day0 = ix.get_loc(pd.Timestamp(t.date + " 05:45"))
    for k in range(day0, min(day0 + 420, len(X) - n), n):
        for q in (1, -1):
            if abs(k - a) < 5: continue
            z = info(k, n, q)
            if z["lookback broken (min)"] >= 30 and z["body / 60m avg 1m range"] > 0: B.append(z)
R, B = pd.DataFrame(R), pd.DataFrame(B)
say(R.iloc[:, :12].round(1).to_string()); say(f"\n{len(R)} trades vs {len(B)} other bars that break 30 minutes the same way (duplicates over trades of one day)")
from scipy.stats import mannwhitneyu
for k in B.columns: say(f"   {k:34s} his median {R[k].median():7.2f} mean {R[k].mean():7.2f} | others {B[k].median():7.2f} {B[k].mean():7.2f} | p {mannwhitneyu(R[k], B[k]).pvalue:.4f}")
open(os.path.join(H, "exact_bars.md"), "w").write("\n".join(OUT) + "\n")
