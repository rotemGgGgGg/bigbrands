"""The two range bots over the period he publishes (3 years 2 months), touch entry, stop first in a bar, real ticks where they exist, $1.34 a round trip per MNQ.
    python botnq/final_table.py -> botnq/final_table.md      (needs ap0..3.pkl of adds_model.py in BT_TMP)"""
import os, sys, pickle, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); TMP = os.environ["BT_TMP"]; OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
SRC = open(os.path.join(H, "exit_fit.py"), encoding="utf8").read().split('say(f"trades {T.d.min()')[0]
SRC = SRC.replace("(1, hh[w] > hi, hi), (-1, ll[w] < lo, lo)", "(1, hh[w] >= hi, hi), (-1, ll[w] <= lo, lo)").replace("max(lv + .25, oo[k])", "max(lv, oo[k])").replace("min(lv - .25, oo[k])", "min(lv, oo[k])")
G_ = {"__file__": os.path.join(H, "exit_fit.py"), "__name__": "x"}; exec(SRC, G_); T, F, G, n = (G_[k] for k in ("T", "F", "G", "n"))
R = []
for i in range(4):
    with open(os.path.join(TMP, "ap" + str(i) + ".pkl"), "rb") as fi: R += pickle.load(fi)
vm = {}
for r in R: vm[r[0]] = max(vm.get(r[0], 0), r[1])
P = {(r[0], r[2], r[3]): r[4] for r in R if r[1] == vm[r[0]]}; keys = list(zip(T.d, T.bot, T.s)); tk = np.array([k in P for k in keys]); h1 = T.mss1h.values.astype(bool); W = (T.d >= "2023-10-23").values
def res(tp, sl):
    v = np.empty(n)
    for i, k in enumerate(keys):
        if k in P:
            x = P[k]; a = np.flatnonzero(x >= tp + .25); b = np.flatnonzero(x <= -sl); a = a[0] if len(a) else 10**9; b = b[0] if len(b) else 10**9
            v[i] = tp if a < b else float(x[b]) if b < 10**9 else float(x[-1])
        else: a, b = np.searchsorted(F[i], tp), np.searchsorted(G[i], sl); v[i] = tp if a < b else -sl if b < len(G[i]) else T["last"].values[i]
    return v
say(f"{T.d[W].min().date()} -> {T.d[W].max().date()}: {W.sum()} trades, {(W & tk).sum()} of them on ticks")
for tp in (3, 4):
    v = res(tp, 60)
    for nm, w in (("all", W), ("1H structure", W & h1)):
        x = v[w]; net = x * 2 - 1.34; se = net.std() / len(net) ** .5; yr = pd.Series(net).groupby(T.d[w].dt.year.values).sum(); parts = " | ".join(f"{q}: {len(v[w & m])} trades, {(v[w & m] <= 0).sum()} losers, net ${np.mean(v[w & m] * 2 - 1.34):+.2f}" for q, m in (("bars", ~tk), ("ticks", tk)))
        say(f"+{tp}/-60 {nm}: {len(x)} trades, {(x <= 0).sum()} losers, win {np.mean(net > 0):.2%}, gross {x.mean():+.2f} pts, net {net.mean() / 2:+.2f} pts = ${net.mean():+.2f} (+-{1.96 * se:.2f}) a trade, total ${net.sum():+,.0f}, average winner {x[x > 0].mean():.2f}, average loser {-x[x <= 0].mean():.1f} | {parts} | by year " + ", ".join(f"{a} ${b:+,.0f}" for a, b in yr.items()))
say(f"his: win {1 - 22 / 1777:.2%}, $146,000 / 1,777 = ${146000 / 1777:.2f} a trade, size, target and stop not published")
with open(os.path.join(H, "final_table.md"), "w") as fo: fo.write("\n".join(OUT) + "\n")
