"""Known-answer tests for avp_open_fail.py (run: python dfr/test_avp_open_fail.py)."""
import numpy as np, pandas as pd
import avp_open_fail as F

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(path, start, Sx=100.0):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp("2024-10-21"), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=10000.0, M=10000.0, Sx=Sx)

print("avp_open_fail tests")
# zones (C = M = 10000, S = 100): blue 9985-10015 | +1 10090-10110 +2 10190-10210 | -1 9890-9910 -2 9790-9810
check("merged: 7 separate zones", len(F.merged(sess({}, 10000.0))), 7)
check("merged: blue swallows the L1 pair when S is small -> 5", len(F.merged(sess({}, 10000.0, Sx=10.0))), 5)

# the user's trade: open 10050 runs to 10080 (3/4 of the way to +1 at 10090), fails to 10040
up = {932: 10080.0, 934: 10040.0}
s = sess({**up, 950: 10014.0, 1000: 10095.0}, 10050.0)
check("plan q .75: long at blue top 10015, stop 9909.5 (2 ticks under -1 top), target 10090",
      F.plan(s, 5, 0.75), [(1, 10015.0, 9909.5, 10090.0)])
check("plan q 0: the short is armed too (at +1 low 10090, stop 10190.5, target 10015)",
      F.plan(s, 5, 0.0), [(1, 10015.0, 9909.5, 10090.0), (-1, 10090.0, 10190.5, 10015.0)])
t = F.trade(s, 5, 0.75)
check("long filled at 09:50, target: pts 75 - 1 = 74", t[1], 74.0)
check("R = 74 / 105.5", t[0], 74.0 / 105.5)
check("fill minute 950", t[4], 950)
t = F.trade(sess({**up, 950: 10014.0, 1000: 9905.0}, 10050.0), 5, 0.75)
check("long stopped: pts -105.5 - 1", t[1], -106.5)
check("touch of the zone above inside the window -> no long setup",
      F.plan(sess({932: 10090.0, 934: 10040.0}, 10050.0), 5, 0.75), [])
check("open went only 1/4 of the way -> q .5 filter: no setup",
      F.plan(sess({932: 10060.0, 934: 10040.0}, 10050.0), 5, 0.5), [])
check("no fill -> no trade", F.trade(sess(up, 10050.0), 5, 0.75), None)
# mirror: open 9950 falls to 9920 (3/4 of the way to -1 top 9910), back to 9960 -> short at blue low 9985
s = sess({932: 9920.0, 934: 9960.0, 950: 9986.0, 1000: 9905.0}, 9950.0)
check("short plan: at 9985, stop 10090.5, target 9910", F.plan(s, 5, 0.75), [(-1, 9985.0, 10090.5, 9910.0)])
check("short filled, target: pts 75 - 1", F.trade(s, 5, 0.75)[1], 74.0)
check("cost 2.25 -> 72.75", F.trade(s, 5, 0.75, cost=2.25)[1], 72.75)

F.MIN_RR = 2.0
check("--minrr 2: 75 pt target on 105.5 risk is under 2R -> no long", F.plan(sess({**up, 950: 10014.0}, 10050.0), 5, 0.75), [])
F.MIN_RR = 0.0
# random walk: no setting should look like an edge
rng = np.random.default_rng(7); S = []; px = 10000.0
for d in pd.bdate_range("2012-01-02", periods=2500):
    c = px + np.cumsum(rng.normal(0, 3, 1380)); S.append(dict(d=d, o=c, h=c + 1.5, l=c - 1.5, c=c, C=px, M=px + rng.normal(0, 10), Sx=float(rng.uniform(15, 40)))); px = c[-1]
for W in F.WS:
    for q in F.QS:
        b = F.stat(F.run(S, range(len(S)), W, q), 2012, 2026)
        check(f"random walk W {W} q {q}: {b['n']} trades, |t| {abs(b['t']):.2f} < 3", abs(b["t"]) < 3, True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
