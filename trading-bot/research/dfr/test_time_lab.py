"""Known-answer tests for time_lab.py (run: python dfr/test_time_lab.py)."""
import numpy as np, pandas as pd
import time_lab as T

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def day(path, d, start=10000.0, G=0.0):
    p = np.empty(1380); last = start
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(d), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), G=G)

print("time_lab tests")
# lags: Mon 21, Tue 22, Mon 28 Oct 2024
A = T.arrays([day({}, "2024-10-21"), day({}, "2024-10-22"), day({}, "2024-10-28")])
check("yday lag", list(T.lag_index(A["d"], 1)), [-1, 0, -1])
check("lastwk lag", list(T.lag_index(A["d"], 7)), [-1, -1, 0])
check("cost 1 pt at 10000 = 1 bps", float(A["cost"][0]), 1.0)

# first touch: level 10050, price 10000 -> 10050 at minute 935 (from below, d=-1)
A = T.arrays([day({935: 10050.0, 960: 10100.0}, "2024-10-21")])
j, d = T.first_touch(A, np.array([10050.0]), 930, 960)
check("touch minute 935", int(j[0]), 935); check("from below", int(d[0]), -1)
j, d = T.first_touch(A, np.array([10050.0]), 900, 930)
check("no touch before", int(j[0]), -1)

# exit_at: entry minute 935, +15m -> c[950] = 10050; 15:45 -> 10100; entry after 15:15 -> NaN
check("exit 15m", float(T.exit_at(A, np.array([[935]]), 15)[0, 0]), 10050.0)
check("exit 15:45", float(T.exit_at(A, np.array([[935]]), 0)[0, 0]), 10100.0)
check("late entry -> nan", bool(np.isnan(T.exit_at(A, np.array([[1280]]), 15)[0, 0])), True)

# F4: 30m candle 0 (18:00-18:29) is flat 10000 -> range 10000-10000; at 19:00 price jumps to 10020 (break high, follow +)
A = T.arrays([day({60: 10020.0, 75: 10040.0}, "2024-10-21")])
c = T.f4_break(A)
v = c[("F4", 30, 0, "break", 15)][0]
check("F4 break high at minute 60, +15m: +20 pts = 20 bps", round(float(v), 6), 20.0)

# F3: yesterday 10:00 slot (k=32 of 30m: 18:00 + 32*30 = 10:00 -> minutes 960..989) high 10100.
# Today price 10200 drops to 10100 at minute 965 (from above, d=+1), then 10150 at 980 -> bounce +50 after 15m.
y = day({960: 10100.0, 990: 10000.0}, "2024-10-21"); t = day({0: 10200.0, 965: 10100.0, 980: 10150.0}, "2024-10-22", start=10200.0)
A = T.arrays([y, t]); c = T.f3_levels(A)
v = c[("F3", 30, 32, "yday-high", 15)][1]
check("F3 bounce +50 pts at ~10200 day price", round(float(v), 4), round(50 / 10200 * 1e4, 4))
# roll: today's contract 30 pts higher -> yesterday's level becomes 10130 -> no touch at 10100 from 10200? price passes 10130
t2 = day({0: 10200.0, 965: 10100.0}, "2024-10-22", start=10200.0, G=30.0); t2["h"][965] = 10150.0   # bar 965 spans 10100-10150
A = T.arrays([y, t2]); j, d = T.first_touch(A, np.array([0.0, 10130.0]), 960, 990)
check("roll-adjusted level 10130 touched at 965 from above", (int(j[1]), int(d[1])), (965, 1))

# F1: yesterday's 09:30 5m candle up -> trade today's 09:30 candle long; today it goes +10
y = day({930: 10000.0, 934: 10010.0}, "2024-10-21"); y["o"][930] = 10000.0
t = day({930: 10000.0, 934: 10010.0}, "2024-10-22")
A = T.arrays([y, t]); c = T.f1_memory(A)
check("F1 yday up -> long today +10 pts", round(float(c[("F1", 5, 186, "yday", "candle")][1]), 6), 10.0)

# judge on a planted F1 memory signal vs pure noise
rng = np.random.default_rng(5); S = []; px = 10000.0; prev = 0.0
for d in pd.bdate_range("2012-01-02", "2026-06-30")[::1][:3000]:
    r = rng.normal(0, 2, 1380); r[930] += 4.0 * np.sign(prev) if prev else 0  # planted: 09:30 1m continues yesterday's
    c = px + np.cumsum(r); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, G=0.0)); prev = c[930] - o[930]; px = c[-1]
A = T.arrays(S)
D = T.judge(A, {("F1", 1, 930, "yday", "candle"): T.bps(A, np.sign(np.r_[0, (A["c"][:-1, 930] - A["o"][:-1, 930])])[:, None] * (A["c"][:, 930] - A["o"][:, 930])[:, None])[:, 0]})
check("planted signal is chosen and STRONG", bool(D.strong.iloc[0]), True)
planted = T.judge(A, T.f1_memory(A))
check("planted 09:30 effect is found by F1 in the candles containing 09:30", int(planted.strong.sum()) >= 3, True)
rng = np.random.default_rng(6); S = []; px = 10000.0                                    # clean random walk, nothing planted
for d in pd.bdate_range("2012-01-02", "2026-06-30")[:3000]:
    c = px + np.cumsum(rng.normal(0, 2, 1380)); o = np.r_[px, c[:-1]]
    S.append(dict(d=d, o=o, h=np.maximum(o, c) + 0.5, l=np.minimum(o, c) - 0.5, c=c, G=0.0)); px = c[-1]
A = T.arrays(S)
R = T.judge(A, T.f1_memory(A)); N = T.run_family(A, "F1", 1)
print(f"  info: random-walk F1 real counts {T.counts(R)}  null {T.counts(N)}")
check("random walk: no STRONG F1 cell", int(R.strong.sum()) <= 1, True)
R4 = T.judge(A, T.f4_break(A)); print(f"  info: random-walk F4 counts {T.counts(R4)}")
check("random walk: no STRONG F4 cell", int(R4.strong.sum()) <= 1, True)
R2 = T.judge(A, T.f2_shape(A)); print(f"  info: random-walk F2 counts {T.counts(R2)}")
check("random walk: no STRONG F2 cell", int(R2.strong.sum()) <= 2, True)
R3 = T.judge(A, T.f3_levels(A)); print(f"  info: random-walk F3 counts {T.counts(R3)}")
check("random walk: no STRONG F3 cell", int(R3.strong.sum()) <= 1, True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
