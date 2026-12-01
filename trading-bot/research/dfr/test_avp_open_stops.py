"""Known-answer tests + random-walk smoke for avp_open_stops.py (run: python dfr/test_avp_open_stops.py)."""
import numpy as np, pandas as pd
import avp_open_stops as F

res = []
def check(name, got, want):
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(path, start, Sx=100.0):
    p = np.empty(1380); last = start
    for m in range(1380): last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp("2024-10-21"), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=10000.0, M=10000.0, Sx=Sx)

print("avp_open_stops tests")
# zones: blue 9985-10015 | +1 10090-10110 | -1 9890-9910 ; the user's case: long from blue, target +1
E, N, T = (9985.0, 10015.0, "blue"), (9890.0, 9910.0, "green"), (10090.0, 10110.0, "red")
check("near / next-near / near = the first version", F.levels(1, E, N, T, 100.0, "near", "nnear", "near"), (10015.0, 9909.5, 10090.0))
check("mid / own / mid: 10000, 2 ticks under blue, +1 half", F.levels(1, E, N, T, 100.0, "mid", "own", "mid"), (10000.0, 9984.5, 10100.0))
check("near / next-far / 2R", F.levels(1, E, N, T, 100.0, "near", "nfar", "2R"), (10015.0, 9889.5, 10015.0 + 2 * 125.5))
check("mid / next-mid / near", F.levels(1, E, N, T, 100.0, "mid", "nmid", "near"), (10000.0, 9900.0, 10090.0))
check("mid / 0.25 S", F.levels(1, E, N, T, 100.0, "mid", "s25", "near"), (10000.0, 9975.0, 10090.0))
check("no next zone -> next-* stop impossible", F.levels(1, E, None, T, 100.0, "near", "nnear", "near"), None)
# short mirror: entry zone +1 (price below it), next above +2 10190-10210, target blue
E2, N2, T2 = (10090.0, 10110.0, "red"), (10190.0, 10210.0, "red"), (9985.0, 10015.0, "blue")
check("short near / own / near", F.levels(-1, E2, N2, T2, 100.0, "near", "own", "near"), (10090.0, 10110.5, 10015.0))
check("short mid / next-near / mid", F.levels(-1, E2, N2, T2, 100.0, "mid", "nnear", "mid"), (10100.0, 10190.5, 10000.0))
# whole path: open 10050 -> 10080 (fails under +1), back to 10040; mid of blue (10000) traded at 09:50, then 10100
s = sess({932: 10080.0, 934: 10040.0, 950: 9999.0, 1000: 10100.0}, 10050.0)
D = F.table([s], [0]); r = D[(D.W == 5) & (D.q == 0.75) & (D.en == "mid") & (D.sp == "own") & (D.tg == "mid")]
check("mid entry filled at 09:50, target 10100: +100 pts", [(int(x.j), float(x.pts)) for x in r.itertuples()], [(950, 100.0)])
r = D[(D.W == 5) & (D.q == 0.75) & (D.en == "near") & (D.sp == "own") & (D.tg == "near")]
check("near entry (10015) filled first at 09:50 too: +75", [(int(x.j), float(x.pts)) for x in r.itertuples()], [(950, 75.0)])

rng = np.random.default_rng(11); S = []; px = 10000.0
for d in pd.bdate_range("2012-01-02", periods=3900):
    c = px + np.cumsum(rng.normal(0, 3, 1380)); S.append(dict(d=d, o=c, h=c + 1.5, l=c - 1.5, c=c, C=px, M=px + rng.normal(0, 10), Sx=float(rng.uniform(15, 40)))); px = c[-1]
T = F.table(S, range(len(S))); rk = F.search(T); j = F.judge(T, rk[0][1])
print(f"  random walk: {len(rk)} settings, best 2012-19 t {rk[0][0]:.2f} -> 2020-26 {j}")
check("random walk: chosen 2020-26 |t| < 3", bool(np.isnan(j["t"]) or abs(j["t"]) < 3), True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
