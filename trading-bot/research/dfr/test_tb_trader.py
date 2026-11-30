"""Known-answer tests for tb_trader.py (run: python dfr/test_tb_trader.py)."""
import numpy as np, pandas as pd
import tb_pda as TB, tb_trader as T

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start, C=10100.0):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=C, M=5000.0, Sx=10.0)

print("tb_trader tests")
past = day({100: 10050.0, 200: 10010.0}, "2024-10-16", 10000.0)          # Wed: o 10000 h 10050 l 10000 c 10010
today = day({950: 10030.0, 954: 10060.0, 1000: 10200.0}, "2024-10-23", 10100.0)   # next Wed
S = [past, today]; TB.prep(S, {})
Z = T.day_zones(S, 1, 2)
check("past candle zones: upper wick 10010-10050 (+1), body+lower 10000-10010 (-1)",
      sorted(zip(Z[0].tolist(), Z[1].tolist(), Z[2].tolist())), [(10000.0, 10010.0, -1), (10010.0, 10050.0, 1)])
sig = T.signals(today, Z)
check("one signal", len(sig), 1)
b, d, sc, av, e, st, lev = sig[0]
check("bar 190 (09:50), long, score 1", (b, d, sc), (190, 1, 1))
check("entry 10060 (reaction close), stop 2 ticks below 10030 = 10029.5", (e, float(st)), (10060.0, 10029.5))
check("no AVP zone there", av, False)
r = T.take(today, sig, 1, "any", "ny", "none", "2R")
check("2R hit: (2 x 30.5 - 1) / 30.5", round(r, 6), round(60 / 30.5, 6))
check("bias 'with': long below yesterday's close 10100 -> no trade", T.take(today, sig, 1, "any", "ny", "with", "2R"), None)
check("score 2 needed -> no trade", T.take(today, sig, 2, "any", "ny", "none", "2R"), None)
check("AVP needed -> no trade", T.take(today, sig, 1, "need", "ny", "none", "2R"), None)
check("london window -> no trade", T.take(today, sig, 1, "any", "lon", "none", "2R"), None)
check("target next: none above -> hold to 15:45: (10200-10060-1)/30.5", round(T.take(today, sig, 1, "any", "ny", "none", "next"), 6), round(139 / 30.5, 6))
# a low that breaks through the zone (below 10008) is not a hold
t2 = day({950: 10000.0, 954: 10060.0}, "2024-10-23", 10100.0); S2 = [past, t2]; TB.prep(S2, {})
check("low 10000 breaks the zone -> no signal", T.signals(t2, T.day_zones(S2, 1, 2)), [])

# random walk: the factory finds nothing strong in either period
rng = np.random.default_rng(3); S = []; px = 10000.0
for d in pd.bdate_range("2016-01-04", "2021-12-31"):
    c = px + np.cumsum(rng.normal(0, 1.5, 1380)); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, C=px, M=px, Sx=30.0)); px = c[-1]
TB.prep(S, {}); idx = list(range(260, len(S)))
SIG = {i: T.signals(S[i], T.day_zones(S, i, S[i]["d"].weekday(), "52w")) for i in idx}
n = sum(len(v) for v in SIG.values()); print(f"  info: {n} signals on {len(idx)} random days")
F = T.factory(S, idx, SIG)
both = sum(1 for v in F.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
check("random walk: no combo with t >= 2 in both periods", both, 0)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
