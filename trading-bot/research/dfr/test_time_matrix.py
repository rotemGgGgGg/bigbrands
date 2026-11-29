"""Known-answer tests for time_matrix.py (run: python dfr/test_time_matrix.py)."""
import numpy as np, pandas as pd
import time_matrix as TM

res = []
def check(name, ok, got=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name} {got}"); res.append(bool(ok))

print("time_matrix tests")
rng = np.random.default_rng(1)
# 1. matrix result == slow loop
A = rng.normal(size=(50, 6)); A[3, 2] = 0.0; B = rng.normal(size=(50, 6))
m, t, n = TM.pair_stats(A, B)
i, j = 2, 4; x = np.sign(A[:, i]) * B[:, j]; x = x[A[:, i] != 0]
check("1 mean edge = loop", abs(m[i, j] - x.mean()) < 1e-9, f"{m[i, j]:.6f} vs {x.mean():.6f}")
check("1 trades skip the flat day (49)", n[i, j] == 49, n[i, j])
check("1 t = loop (population sd, n-1)", abs(t[i, j] - x.mean() / x.std() * np.sqrt(len(x) - 1)) < 1e-6)
# 2. bars(): 5-minute returns from a known close path
c = np.arange(1380, dtype=float) + 100.0
s = dict(c=c, o=np.r_[100.0, c[:-1]], d=pd.Timestamp("2015-01-05"))
R, D = TM.bars([s], 5)
check("2 276 five-minute candles", R.shape == (1, 276), R.shape)
check("2 first candle = close(04) - open(00) = 4", R[0, 0] == 4.0, R[0, 0])
check("2 later candles = 5", np.all(R[0, 1:] == 5.0))
check("2 labels: candle 0 = 18:00, candle 186 = 09:30", TM.hm(5, 0) == "18:00" and TM.hm(5, 186) == "09:30", (TM.hm(5, 0), TM.hm(5, 186)))
# 3. planted link: candle 186 (09:30) direction -> candle 200 (10:40) moves 3 pt that way more on average
days = 2000; Rn = rng.normal(0, 10, size=(days, 276))
Rn[:, 200] += 3.0 * np.sign(Rn[:, 186])
m, t, n = TM.pair_stats(Rn, Rn)
check("3 planted pair found with t > 8", t[186, 200] > 8, f"t {t[186, 200]:.1f}")
up = np.triu(np.ones_like(t, bool), 1)
check("3 the planted pair is the strongest", np.unravel_index(np.argmax(np.where(up, np.abs(t), 0)), t.shape) == (186, 200))
# 4. pure noise: pairs with |t| >= 4 should be about 37,950 * 6.3e-5 ~ 2.4 (allow up to 15)
m, t, n = TM.pair_stats(rng.normal(size=(2000, 276)), rng.normal(size=(2000, 276)))
cnt = int(((np.abs(t) >= 4) & up).sum())
check("4 noise gives only a handful of |t|>=4 pairs", cnt <= 15, cnt)
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
