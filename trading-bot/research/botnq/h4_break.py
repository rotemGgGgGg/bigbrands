"""THE 4H RANGE BREAK - his bots buy / sell the break of the previous 4-hour candle's high / low?
Range [a, b) New York, watch from b to e; first minute that trades beyond the high (long) / low (short), each side once.
Part 1: every signal of 02-06 (watched 06-10) and 06-10 (watched 10-14) on his 12 days next to his 25 exact bars.
Part 2: grid over all ranges: is 02-06 / 06-10 really the best, and how many signals does it leave unexplained?
    python botnq/h4_break.py -> botnq/h4_break.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import mimic_factory as MF
X = MF.load(); T = pd.read_csv(os.path.join(H, "trades_exact.csv")); OUT = []
def say(s=""): print(s); OUT.append(s)
ny = lambda q: int(q[:2]) * 60 + int(q[3:]) - 420; hm = lambda m: f"{m//60:02d}:{m%60:02d}"
T["a"], T["b"], T["s"] = T.t0.map(ny), T.t1.map(ny), np.where(T.side == "long", 1, -1); D = {}
for d in T.date.unique():
    z = X[(X.index >= pd.Timestamp(d) - pd.Timedelta("6h")) & (X.index < pd.Timestamp(d) + pd.Timedelta("16h"))]
    D[d] = (((z.index - pd.Timestamp(d)).total_seconds() // 60).astype(int).values, z.h.values, z.l.values)
def sig(d, a, b, e):
    m, h, l = D[d]; r = (m >= a) & (m < b); w = (m >= b) & (m < e); out = []
    if not r.any(): return out
    for s, hit, lv in ((1, h[w] > h[r].max(), h[r].max()), (-1, l[w] < l[r].min(), l[r].min())):
        if hit.any(): out.append((int(m[w][hit.argmax()]), s, float(lv)))
    return sorted(out)
def match(t, S): return any(s == t.s and t.a <= k <= t.b for k, s, _ in S)
say("## 1 - day by day (New York time; * = one of his bars)"); tot = 0; got = set()
for d in D:
    S = sig(d, 120, 360, 600) + sig(d, 360, 600, 840); tt = T[T.date == d]; tot += len(S)
    say(f"   {d}  signals: " + ", ".join(f"{hm(k)} {'long' if s>0 else 'short'} {lv:.2f}" + ("*" if any(t.s == s and t.a <= k <= t.b for t in tt.itertuples()) else "") for k, s, lv in S))
    say(f"               his    : " + ", ".join(f"{hm(t.a)} {t.side}" + ("" if match(t, S) else "  <-- not explained") for t in tt.itertuples()))
    got |= {t.Index for t in tt.itertuples() if match(t, S)}
say(f"   {len(got)}/{len(T)} of his trades explained, {tot} signals on {len(D)} days ({tot/len(D):.1f} a day)")
say("\n## 2 - grid of ranges (30-min steps); hits = his trades inside the watch window hit by the first break of either side")
for nm, lo, hi in (("before 10:00", 330, 600), ("from 10:00", 600, 780)):
    tt = T[(T.a >= lo) & (T.a < hi)]; res = []
    for a in range(-360, hi, 30):
        for b in range(a + 30, hi, 30):
            if b > lo + 180: break
            S = {d: sig(d, a, b, hi) for d in D}; res.append((sum(match(t, S[t.date]) for t in tt.itertuples()), -sum(map(len, S.values())), a, b))
    res.sort(reverse=True); say(f"   his trades {nm}: {len(tt)} | {len(res)} ranges tried")
    for h_, n, a, b in res[:10]: say(f"      {hm(a % 1440)}-{hm(b)}: {h_}/{len(tt)} hits, {-n} signals")
open(os.path.join(H, "h4_break.md"), "w").write("\n".join(OUT) + "\n")
