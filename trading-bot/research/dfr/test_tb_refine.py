"""Known-answer tests for tb_refine.py (run: python dfr/test_tb_refine.py)."""
import numpy as np, pandas as pd
import tb_pda as TB, tb_trader as T, tb_cluster as CL, tb_refine as R

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=start, M=5000.0, Sx=10.0)

print("tb_refine tests")
past = [day({100: 10050.0, 200: 10010.0}, "2024-09-25", 10000.0), day({100: 10045.0, 200: 10020.0}, "2024-10-02", 10020.0),
        day({100: 10200.0, 200: 10240.0}, "2024-10-09", 10250.0), day({100: 10205.0, 200: 10245.0}, "2024-10-16", 10250.0)]
today = day({450: 10040.0, 460: 10060.0, 480: 10055.0, 600: 10300.0}, "2024-10-23", 10100.0)
S = past + [today]; TB.prep(S, {})
Z = T.day_zones(S, 4, 2); LV, SV = CL.levels(Z, 2, 10.0)
ev = R.first_touch(today, LV, SV, "lon")
check("first touch: bar 90 (01:30), long, level 10047.5, far 10010", ev, (90, 1, 10047.5, 10010.0))
check("touch entry: limit 10047.5 filled minute 450", R.entry(today, ev, "touch"), (450, 10047.5))
check("react: bar 90 closes 10040, not back above -> none", R.entry(today, ev, "react"), None)
check("mss: bar 92 closes 10060 > touch-bar high 10040 -> enter 10060 at minute 465", R.entry(today, ev, "mss"), (465, 10060.0))
check("fvg: bar 92 low 10060 > bar 90 high 10040 -> limit 10060, filled at 480 (low 10055)", R.entry(today, ev, "fvg"), (480, 10060.0))
check("ote: leg 10040-10060, limit 10045.9 never reached -> none", R.entry(today, ev, "ote"), None)
ctx = dict(ema=R.ema20(R.five(today)[3]), rng=50.0, med=40.0)
r = R.trade(today, Z, ev, "mss", "none", ctx)
check("mss trade: stop 10009.5, target first lower wick >= 1R = 10200: (140 - 1) / 50.5", round(r, 6), round(139 / 50.5, 6))
check("filter 'with': long below yesterday's close 10100 -> none", R.trade(today, Z, ev, "mss", "with", ctx), None)
check("filter 'avp': no AVP zone near 10047.5 -> none", R.trade(today, Z, ev, "touch", "avp", ctx), None)
check("filter 'ema': entry below the EMA -> none", R.trade(today, Z, ev, "mss", "ema", ctx), None)
check("filter 'wild': yesterday 50 >= median 40 -> trade", R.trade(today, Z, ev, "mss", "wild", ctx) is not None, True)
check("filter 'calm' -> none", R.trade(today, Z, ev, "mss", "calm", ctx), None)

rng = np.random.default_rng(3); S = []; px = 10000.0
for d in pd.bdate_range("2016-01-04", "2021-12-31"):
    c = px + np.cumsum(rng.normal(0, 1.5, 1380)); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, C=px, M=px, Sx=30.0)); px = c[-1]
TB.prep(S, {}); idx = list(range(260, len(S)))
F = R.factory(S, idx, {i: T.day_zones(S, i, S[i]["d"].weekday(), "52w") for i in idx})
print(f"  info: up to {max(v[0][0] + v[1][0] for v in F.values())} trades per combo on {len(idx)} random days")
both = sum(1 for v in F.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
check("random walk: no combo with t >= 2 in both periods", both, 0)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
