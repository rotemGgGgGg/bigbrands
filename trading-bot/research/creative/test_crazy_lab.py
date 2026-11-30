"""Known-answer tests for crazy_lab.py (run: python creative/test_crazy_lab.py)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crazy_lab as L

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start=10000.0, v=None):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), v=np.ones(1380) if v is None else v, G=0.0)

print("crazy_lab tests")
D = L.Data([day({}, "2024-10-21"), day({}, "2024-10-22"), day({}, "2024-10-28")])
check("lag yday", list(map(int, D.lag(1))), [-1, 0, -1]); check("lag lastwk", list(map(int, D.lag(7))), [-1, -1, 0])
D = L.Data([day({930: 10010.0, 990: 10030.0}, "2024-10-21")])
check("move: long at 929 (10000) to 15:45 (10030) = +30 bps", round(D.move(0, 929, 1, 0), 6), 30.0)
check("move: short +60m from 930 (10010 -> c[990] 10030) = -20 bps", round(D.move(0, 930, -1, 60), 6), -20.0)
check("move: entry after 15:45 -> nan", bool(np.isnan(D.move(0, 1310, 1, 15))), True)

# MIRROR: 09:15 -> 09:29 up 20, then 09:29 -> 09:44 up 10 => continue (+) = +10 bps
D = L.Data([day({915: 10000.0, 929: 10020.0, 944: 10030.0}, "2024-10-21", 10000.0)])
m = L.t_mirror(D, None)
check("MIRROR 09:30 k=15: continuation +10 pts at 10000 = +10 bps", round(float(m[(930, 15)][0]), 6), 10.0)

# FIBTIME: open 10000, at 09:50 (930+21-1=950) price 10050 -> fade = short; 15 min later 10040 -> +10 pts
D = L.Data([day({929: 10000.0, 950: 10050.0, 965: 10040.0}, "2024-10-21")])
f = L.t_fibtime(D, None)
check("FIBTIME 21/open/15: fade +10 bps", round(float(f[(21, "open", 15)][0]), 6), 10.0)

# GHOST: yesterday at 10:00 = 10100, today at 10:00 = 10000 -> long toward the ghost; 15:45 = 10050 -> +50 bps
D = L.Data([day({960: 10100.0}, "2024-10-21"), day({960: 10000.0, 1100: 10050.0}, "2024-10-22")])
g = L.t_ghost(D, None)
check("GHOST yday 10:00 to 15:45: +50 bps", round(float(g[("yday", 960, 0)][1]), 6), 50.0)

# XCLOCK: yesterday's high printed at minute 1000; today 940..1000 up 30 -> fade short; 1030: -10 -> +10 bps
y = day({1000: 10200.0, 1001: 10000.0}, "2024-10-21"); t = day({940: 10000.0, 1000: 10030.0, 1030: 10020.0}, "2024-10-22")
D = L.Data([y, t]); x = L.t_xclock(D, None)
check("XCLOCK yday high @1000: fade +10 bps after 30m", round(float(x[("yday", "high", 30)][1]), 6), 10.0)

# CALENDAR flags
F = L.calendar_flags(pd.bdate_range("2024-10-28", "2024-11-25"))
dd = pd.bdate_range("2024-10-28", "2024-11-25")
check("first trading day Nov 1", [str(x.date()) for x in dd[F["first"]]], ["2024-11-01"])
check("TOM = Oct 31 + Nov 1, 4, 5", [str(x.date()) for x in dd[F["tom"]]], ["2024-10-31", "2024-11-01", "2024-11-04", "2024-11-05"])
check("opex Friday Nov 15, Monday after Nov 18", ([str(x.date()) for x in dd[F["opexfri"]]], [str(x.date()) for x in dd[F["opexmon"]]]), (["2024-11-15"], ["2024-11-18"]))

# RVOL: 20 days volume 1/min; today the 09:35 bar (bar 187, minutes 935-939) has 3x volume and closes up
days = [day({}, str(x.date())) for x in pd.bdate_range("2024-09-02", periods=20)]
v = np.ones(1380); v[935:940] = 3.0
days.append(day({937: 10010.0, 939: 10020.0, 969: 10050.0}, "2024-09-30", v=v)); D = L.Data(days)
r = L.t_rvol(D, None)
check("RVOL x2: follow the 09:35 bar, +30 pts in 30 min = +30 bps", round(float(r[(2.0, 30)][20]), 6), 30.0)
check("RVOL x3: 3.0 >= 3 -> trade", bool(np.isfinite(r[(3.0, 30)][20])), True)

# judge: a planted always-positive 'fade' cell is chosen with direction fade and survives
dates = pd.bdate_range("2012-01-02", "2025-12-31"); n = len(dates)
D = L.Data([day({}, str(x.date())) for x in dates[:2]]); D.n = n; D.yr = dates.year.values; D.costb = np.full(n, 1.0)
rng = np.random.default_rng(0)
rows = L.judge(D, {("a",): -5.0 + rng.normal(0, 3, n), ("b",): rng.normal(0, 3, n)})
ch = L.choose(rows)
check("judge: planted cell chosen, direction fade", (ch["key"], ch["dir"]), (["a"], "fade"))
check("judge: net 2020-26 ~ +4 bps (5 - 1 cost)", abs(ch["oos_bps"] - 4.0) < 0.5, True)

# ROUND 2: yesterday RTH up (09:30 10000 -> 15:59 10050); today 09:00 open 10100, at 09:44 10080 (down = disagrees)
y = day({930: 10000.0, 1319: 10050.0}, "2024-10-21"); y["o"][930] = 10000.0
t = day({900: 10100.0, 944: 10080.0, 1080: 10060.0, 1305: 10040.0}, "2024-10-22", 10100.0); t["o"][900] = 10100.0
n_ = day({929: 10000.0}, "2024-10-23", 10000.0)
D = L.Data([y, t, n_])
check("ys: yesterday up", float(L._ys(D)[1]), 1.0)
check("ts 09:45 vs 09:00 open: down", float(L._ts(D, 945, "0900")[1]), -1.0)
c = L.d_core(D, None)
check("D_CORE 09:45/0900/15:45: short 10080 -> 10040 = +40 pts at 10100 px", round(float(c[(945, "0900", L.EOD)][1]), 4), round(40 / 10100 * 1e4, 4))
check("D_CORE 12:00 exit: 10080 -> 10060 = +20", round(float(c[(945, "0900", 1080)][1]), 4), round(20 / 10100 * 1e4, 4))
check("D_AGREE: disagree day -> no trade", bool(np.isnan(L.d_agree(D, None)[(945,)][1])), True)
e = L.d_exit(D, None)
check("D_EXIT next 09:30: short 10080 -> next day 10000 = +80", round(float(e[(945, "next 09:30")][1]), 4), round(80 / 10100 * 1e4, 4))

# random walk: every theory runs, nothing alive (SWEEP needs tb zones -> covered by tb tests; skipped here for speed)
rng = np.random.default_rng(7); S = []; px = 10000.0
for d in pd.bdate_range("2011-06-01", "2026-06-30")[::2]:
    c = px + np.cumsum(rng.normal(0, 2.0, 1380)); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, v=rng.gamma(2, 50, 1380), G=0.0)); px = c[-1]
D = L.Data(S)
for name in L.THEORIES:
    if name == "SWEEP": continue
    r = L.run_theory(D, name, 2)
    print("   " + L.summary_line(r))
    check(f"random walk: {name} not alive", r["alive"], False)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
