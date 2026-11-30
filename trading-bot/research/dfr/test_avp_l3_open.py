"""Known-answer tests for avp_l3_open.py (run: python dfr/test_avp_l3_open.py)."""
import numpy as np, pandas as pd
import avp_l3_open as L

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(path, start=10500.0):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp("2024-10-21"), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=10000.0, M=10000.0, Sx=100.0)

print("avp_l3_open tests")
# +L3 = 10290-10310. Price 10500 drops into it at 09:35 (from above, d=+1) -> follow = short; 10200 at 09:50, 10100 at 11:35
t = dict(L.l3_trades(sess({935: 10300.0, 950: 10200.0, 1055: 10100.0, 1200: 10000.0})))
check("short 15m: 10300 -> 10200 = +100 - 1", t["15m"], 99.0)
check("short 120m: 10300 -> 10100 = +200 - 1", t["120m"], 199.0)
check("short 15:45: 10300 -> 10000 = +300 - 1", t["15:45"], 299.0)
check("touch at 10:05 -> outside the window, no trade", L.l3_trades(sess({965: 10300.0})), [])
check("first L3 touch at 08:00, again at 09:40 -> not the first touch, no trade",
      L.l3_trades(sess({840: 10300.0, 850: 10500.0, 940: 10300.0})), [])
# from below into -L3 (9690-9710) at 09:31 (d=-1), keeps going up 50 -> follow = long wins
t = dict(L.l3_trades(sess({931: 9700.0, 946: 9750.0}, start=9500.0)))
check("from below, keeps going up 50: follow long = +50 - 1", t["15m"], 49.0)
t = dict(L.l3_trades(sess({931: 9700.0, 946: 9650.0}, start=9500.0)))
check("from below, falls back 50: follow long = -50 - 1", t["15m"], -51.0)

# random walk: |t| should be small
rng = np.random.default_rng(4); S = []; px = 10000.0
for d in pd.bdate_range("2012-01-02", periods=3000):
    c = px + np.cumsum(rng.normal(0, 3, 1380)); S.append(dict(d=d, o=c, h=c + 1, l=c - 1, c=c, C=px, M=px, Sx=float(rng.uniform(15, 40)))); px = c[-1]
D = L.run(S, range(len(S))); b = L.stat(D, "120m", 2012, 2026)
check(f"random walk: {b[0]} trades, |t| {abs(b[3]):.2f} < 3", abs(b[3]) < 3, True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
