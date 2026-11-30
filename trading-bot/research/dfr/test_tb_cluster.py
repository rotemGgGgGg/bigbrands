"""Known-answer tests for tb_cluster.py (run: python dfr/test_tb_cluster.py)."""
import numpy as np, pandas as pd
import tb_pda as TB, tb_trader as T, tb_cluster as C

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=start, M=5000.0, Sx=10.0)

print("tb_cluster tests")
cl = C.clusters(np.array([100.0, 104.0, 150.0, 151.0, 300.0]), np.array([90.0, 95.0, 140.0, 141.0, 290.0]), np.array([1, 2, 3, 3, 4]), 2, 10.0)
check("clusters: 100+104 (2 candles) yes, 150+151 same candle no", [(l, float(f.min()), n) for l, f, n in cl], [(102.0, 90.0, 2)])
S = [day({100: 10050.0, 200: 10010.0}, "2024-09-25", 10000.0),             # A: upper wick 10010-10050
     day({100: 10045.0, 200: 10020.0}, "2024-10-02", 10020.0),             # B: upper wick 10020-10045
     day({100: 10200.0, 200: 10240.0}, "2024-10-09", 10250.0),             # C: lower wick 10200-10240
     day({100: 10205.0, 200: 10245.0}, "2024-10-16", 10250.0),             # D: lower wick 10205-10245
     day({450: 10040.0, 600: 10300.0}, "2024-10-23", 10100.0)]             # today (Wed)
TB.prep(S, {})
Z = T.day_zones(S, 4, 2); L, Sh = C.levels(Z, 2, 10.0)
check("long level 10047.5, stop edge 10010, 2 candles", [x for x in L if x[0] < 10100], [(10047.5, 10010.0, 2)])
check("short level 10202.5", [round(x[0], 2) for x in Sh if x[0] > 10100], [10202.5])
r = C.trade_day(S[4], L, Sh, "touch", "zone", "next", "lon", 10.0)
check("touch at 10047.5, stop 10009.5, target 10202.5: (155 - 1) / 38", round(r, 6), round(154 / 38, 6))
check("ny window: the touch was at 01:30 -> no trade", C.trade_day(S[4], L, Sh, "touch", "zone", "next", "ny", 10.0), None)
check("k=3 -> no level, no trade", C.trade_day(S[4], *C.levels(Z, 3, 10.0), "touch", "zone", "next", "lon", 10.0), None)
r = C.trade_day(S[4], L, Sh, "touch", "zone", "2R", "lon", 10.0)
check("2R = 10123.5 hit: (76 - 1) / 38", round(r, 6), round(75 / 38, 6))
r = C.trade_day(S[4], L, Sh, "touch", "zone", "wick", "lon", 10.0, Z)
check("wick target: first lower wick >= 1R above = 10200 (D's 10205 is next): (152.5 - 1) / 38", round(r, 6), round(151.5 / 38, 6))
# react: the 5-min bar 90 low 10040 (within tol 10 of 10047.5) closes 10040 -> no close back above -> no trade
check("react: no close back above the level -> none", C.trade_day(S[4], L, Sh, "react", "zone", "next", "lon", 10.0), None)

rng = np.random.default_rng(3); S = []; px = 10000.0
for d in pd.bdate_range("2016-01-04", "2021-12-31"):
    c = px + np.cumsum(rng.normal(0, 1.5, 1380)); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, C=px, M=px, Sx=30.0)); px = c[-1]
TB.prep(S, {}); idx = list(range(260, len(S)))
ZZ = {i: T.day_zones(S, i, S[i]["d"].weekday(), "52w") for i in idx}
R = C.run(S, idx, ZZ)
n = max(v[0][0] + v[1][0] for v in R.values()); print(f"  info: up to {n} trades per combo on {len(idx)} random days")
both = sum(1 for v in R.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
check("random walk: no combo with t >= 2 in both periods", both, 0)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
