"""Two questions on the range bots (uses exit_fit.py's trades):
 A  November calendar: fixed target x fixed size, or target = k x range? R2 of day P&L (one free number k per model), leave-one-out, permutation
 B  can order management turn the losers of the 1H-structure filter into non-losers? (break-even move, late exit at entry, time stop, scale-in)
    wanted: ~762 trades, 0 losers, ~98 % of v1's profit
    python botnq/manage_fit.py -> botnq/manage_fit.md"""
import os, sys, io, contextlib, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
with contextlib.redirect_stdout(io.StringIO()): import exit_fit as E
T, q, n, FR, GR, lit = E.T, E.q, E.n, E.FR, E.GR, E.lit; OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
say("## A - November day P&L, dollars = k x sum over the day's signals")
P = {**E.P, 23: 649.5, 24: 292.5, 25: 312.5, 30: 342.5}; TX = pd.read_csv(os.path.join(H, "trades_exact.csv")); rng = np.random.default_rng(2)
V = {"A fixed points, fixed size": np.ones(n), "A2 points scaled with price": q, "B k x range": T.rng.values, "B2 k x 5-day range": T.adr.values, "B3 k x 1m bar size": T.atr1.values, "C k / range (size cut when range is big)": 1 / T.rng.values, "D run past level in entry minute": T.bar.values}
for lab, ds in (("150K account, 2-20 Nov (15 days)", list(E.P)), ("all 19 days (24-30 Nov may be another account)", list(P)), ("15 days without 9 Nov ($1,096)", [k for k in E.P if k != 9])):
    y = np.array([P[k] for k in ds], float); say(f"   {lab}")
    for nm, v in V.items():
        s = np.array([v[(T.d == pd.Timestamp(2026, 11, k)).values].sum() for k in ds]); fit = lambda s, y: (s @ y) / (s @ s); r2 = lambda s: 1 - ((y - fit(s, y) * s) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        loo = 1 - sum((y[i] - fit(np.delete(s, i), np.delete(y, i)) * s[i]) ** 2 for i in range(len(y))) / ((y - y.mean()) ** 2).sum(); base = r2(s); pv = np.mean([r2(rng.permutation(s)) >= base for _ in range(5000)])
        say(f"      {nm:42s} R2 {base:+.2f} | leave-one-out {loo:+.2f} | permutation p {pv:.3f}")
rm = []
for t in TX.itertuples():
    a = int(t.t0[:2]) * 60 + int(t.t0[3:]) - 420; b = int(t.t1[:2]) * 60 + int(t.t1[3:]) - 420; w = T[(T.d == pd.Timestamp(t.date)) & (T.m >= a) & (T.m <= b) & (T.s == (1 if t.side == "long" else -1))]
    for i, r in w.iterrows(): rm.append((FR[i][:b - r.m + 1].max(), r.rng, r.adr, t.date[5:], t.t0))
rm = pd.DataFrame(rm, columns=["room", "rng", "adr", "d", "t"]); say(f"   exits sit inside the entry bar, so the target is at most (over {len(rm)} trades; smallest, second, third): points " + ", ".join(f"{x:.2f}" for x in sorted(rm.room)[:3]) + " | share of range " + ", ".join(f"{x:.1%}" for x in sorted(rm.room / rm.rng)[:3]) + " | share of 5-day range " + ", ".join(f"{x:.2%}" for x in sorted(rm.room / rm.adr)[:3]))
say("\n## B - management"); K = lambda a: (int(a.argmax()) if a.any() else 10**6)
def run(tp, sl, mode=None, x=0):
    r = np.empty(n)
    for i in range(n):
        f, g = FR[i], GR[i]; t = K(f >= tp[i]); s = K(g >= sl[i]); last = T["last"].values[i]
        if mode == "be":                                              # stop to entry after +x points
            a = K(f >= x * q[i]); b = a + 1 + K(g[a+1:] >= 0) if a < 10**6 else 10**6
            r[i] = tp[i] if t < min(s, b) else (-sl[i] if s < b else 0.0 if b < 10**6 else last)
        elif mode == "late":                                          # after x minutes: get out at entry + 1 tick
            if min(t, s) < x: r[i] = tp[i] if t < s else -sl[i]
            else: b = x + K(f[x:] >= .25); r[i] = .25 if b < s else (-sl[i] if s < 10**6 else last)
        elif mode == "time":                                          # after x minutes: out at the market (mid of the minute)
            r[i] = tp[i] if t < min(s, x) else -sl[i] if s < x else (f[min(x, len(f)-1)] - g[min(x, len(f)-1)]) / 2
        elif mode == "add":                                           # add the same size x points against, target from the average
            A_ = x * q[i]; a = K(g >= A_)
            if t < a or a == 10**6: r[i] = tp[i] if t < min(s, a) else last
            else: b = a + 1 + K(f[a+1:] >= tp[i] - A_ / 2) if tp[i] >= A_ / 2 else a + 1 + K(g[a+1:] <= A_ / 2 - tp[i]); r[i] = 2 * tp[i] if b < s else -(2 * sl[i] - A_) if s < 10**6 else 2 * last + A_
        else: r[i] = tp[i] if t < s else -sl[i] if s < 10**6 else last
    return r
F1 = {"no filter": np.ones(n, bool), "1H structure": lit["mss1h"], "1H, first of its bot": lit["mss1h"] & lit["first of its bot"], "1H + day": lit["mss1h"] & lit["day"], "1H + 15m": lit["mss1h"] & lit["mss15m"], "1H, first of day": lit["mss1h"] & lit["first of day"]}
MODES = [(None, 0)] + [("be", x) for x in (1, 2, 3)] + [("late", x) for x in (2, 5, 10, 20, 30, 60, 120)] + [("time", x) for x in (5, 30, 120)] + [("add", x) for x in (20, 50, 100)]
for en, tp, sl in (("+4 / stop 300 (scaled)", 4 * q, 300 * q), ("+4 / stop 176 (scaled)", 4 * q, 176 * q), ("+3% of range / stop 2 ranges", .03 * T.rng.values, 2 * T.rng.values)):
    R0 = run(tp, sl); say(f"\n   {en}: v1 {n} trades, {(R0<0).sum()} losers, net {R0.sum():.0f} pts. Cells: trades / losers / scratches (0..1 tick) / net as % of v1")
    say("      " + " " * 14 + " | ".join(f"{k:>24s}" for k in F1))
    for md, x in MODES:
        r = R0 if md is None else run(tp, sl, md, x); sc = (r >= 0) & (r <= .25)
        say(f"      {(md or 'as is')+' '+(str(x) if md else ''):14s}" + " | ".join(f"{w.sum():5d}/{(r[w]<0).sum():3d}/{sc[w].sum():4d}/{r[w].sum()/R0.sum():6.0%}" for w in F1.values()))
open(os.path.join(H, "manage_fit.md"), "w").write("\n".join(OUT) + "\n")
