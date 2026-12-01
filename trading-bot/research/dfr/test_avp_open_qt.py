"""Known-answer tests + random-walk smoke for avp_open_qt.py (run: python dfr/test_avp_open_qt.py)."""
import numpy as np, pandas as pd
import avp_open_qt as F

res = []
def check(name, got, want):
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(path, start, Sx=100.0):
    p = np.empty(1380); last = start
    for m in range(1380): last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp("2024-10-21"), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=10000.0, M=10000.0, Sx=Sx)

print("avp_open_qt tests")
check("quarters: minute 0 -> Q1, 5 -> Q1, 6 -> Q2, 23 -> Q1 (23/5.625 = 4.09)", [int(F.QTR[m]) for m in (0, 5, 6, 23)], [1, 1, 2, 1])
check("pi pairs 1<->3, 2<->4", [F.PI[q] for q in (1, 2, 3, 4)], [3, 4, 1, 2])
s = sess({100: 10010.0}, 10000.0)                  # a jump at minute 100 -> bullish gaps born at 100 and 101, zone 10000-10010
G = F.gaps(s); k, lo, hi, inv = G[1]
check("bullish gaps found at 100, 101", list(map(int, k)), [100, 101])
check("zone 10000-10010", (float(lo[0]), float(hi[0])), (10000.0, 10010.0))
check("no bearish gaps", len(G[-1][0]), 0)
check("gap quarter = Q2 (100/5.625 = 17.8 -> 17 mod 4 = 1 -> Q2)", int(F.QTR[100]), 2)
E = (9995.0, 10005.0)
check("fill at 150 (Q3; pair Q1): gap yes, QT no", F.flags(G, 1, E, 150), (True, False))
check("fill at 130 (Q4; pair Q2): gap yes, QT yes", F.flags(G, 1, E, 130), (True, True))
check("short side: no bearish gap", F.flags(G, -1, E, 130), (False, False))
check("zone not overlapping -> no", F.flags(G, 1, (9900.0, 9990.0), 130), (False, False))
check("gap born after the fill -> no", F.flags(G, 1, E, 100), (False, False))
check("older than 6 h -> no", F.flags(G, 1, E, 100 + 360 + 2), (False, False))
G2 = F.gaps(sess({100: 10010.0, 120: 9990.0}, 10000.0))
check("closed below the bottom at 120 -> inverted, gone at 130", F.flags(G2, 1, E, 130), (False, False))
check("before the inversion (fill 120) it still counts", F.flags(G2, 1, E, 120)[0], True)

rng = np.random.default_rng(5); S = []; px = 10000.0
for d in pd.bdate_range("2012-01-02", periods=3900):
    c = px + np.cumsum(rng.normal(0, 3, 1380)); S.append(dict(d=d, o=c, h=c + 1.5, l=c - 1.5, c=c, C=px, M=px + rng.normal(0, 10), Sx=float(rng.uniform(15, 40)))); px = c[-1]
GC = {i: F.gaps(S[i]) for i in range(len(S))}
T = F.table(S, range(len(S)), GC=GC); rk = F.search(T); j = F.judge(T, rk[0][1])
print(f"  random walk: {len(rk)} settings, best 2012-19 {rk[0][1]} t {rk[0][0]:.2f} -> 2020-26 {j}")
check("random walk: chosen 2020-26 |t| < 3", bool(np.isnan(j["t"]) or abs(j["t"]) < 3), True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
