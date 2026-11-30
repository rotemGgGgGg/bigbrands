"""Known-answer tests for algo_build.py (run: python lab/test_algo_build.py)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import algo_build as A

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy())

print("algo_build tests")
y = day({930: 10100.0, 1319: 10050.0}, "2024-10-21", 10100.0)           # yesterday RTH down
t = day({900: 9990.0, 944: 10000.0, 1305: 10100.0}, "2024-10-22", 9990.0)  # today up vs 09:00 -> disagree -> long
check("signal: long on day 1", A.signals([y, t]), [(1, 1)])
e, x, pts, st = A.trade(t, 1)
check("no stop: 10000 -> 10100 - 1 pt = 99", (e, x, pts, st), (10000.0, 10100.0, 99.0, False))
t2 = day({900: 9990.0, 944: 10000.0, 1000: 9895.0, 1305: 10100.0}, "2024-10-22", 9990.0)
e, x, pts, st = A.trade(t2, 1)
check("1% stop at 9900, low 9895 -> exit 9899.75, -100.25 - 1", (x, round(pts, 2), st), (9899.75, -101.25, True))
check("agree day -> no signal", A.signals([y, day({900: 10010.0, 944: 10000.0}, "2024-10-22", 10010.0)]), [])
check("gap > 4 days -> no signal", A.signals([y, day({900: 9990.0, 944: 10000.0}, "2024-10-30", 9990.0)]), [])

rng = np.random.default_rng(4); S = []; px = 3000.0
for d in pd.bdate_range("2011-06-01", "2026-06-30"):
    c = px * np.exp(np.cumsum(rng.normal(0, 0.0003, 1380))); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c)); px = c[-1]
J = A.build(S)
check("build: ~half the days trade", 0.35 < J["all"]["trades"] / sum(1 for s in S if s["d"].year >= 2012) < 0.6, True)
check("IS + OOS trades = all", J["is_"]["trades"] + J["oos"]["trades"], J["all"]["trades"])
check("years sum = net (within rounding, $1 per year)", abs(sum(y["net"] for y in J["years"]) - J["all"]["net"]) <= len(J["years"]), True)
check("random walk: |t| < 3", abs(J["all"]["t"]) < 3, True)
print(f"  info: random walk {J['all']['trades']} trades, net ${J['all']['net']:,}, t {J['all']['t']}, curve points {len(J['curve'])}")
import json; json.dump(J, open(os.environ.get("ALGO_FAKE", os.devnull), "w"))
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
