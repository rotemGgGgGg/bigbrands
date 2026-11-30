"""Known-answer tests for c28.py (run: python turtle/test_c28.py)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c28 as C

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def bars(closes, rng=1.0):
    c = np.array(closes, float); o = np.r_[c[0], c[:-1]]
    return o, np.maximum(o, c) + rng, np.minimum(o, c) - rng, c

print("c28 tests")
# ATR of constant true range 2 -> 2
o, h, l, c = bars([100] * 30)
check("ATR of flat bars with range 2 = 2", round(float(C.atr(h, l, c)[-1]), 6), 2.0)
# flat 100 for 25 bars (channel 99-101), bar 25 closes 105 -> long, entry next open (=105), ATR 2 -> R 6, stop 99
closes = [100] * 25 + [105] + [106] * 3 + [95]
o, h, l, c = bars(closes); T = C.simulate(o, h, l, c, 0.0)
check("first trade: signal bar 25, entry bar 26, long", (T[0][0], T[0][1], T[0][3]), (25, 26, 1))
i, j, k, d, R, op = T[0]
check("stopped on bar 29 (low 94 <= stop 99.x): R ~ -1", (k, round(R, 2) <= -0.9), (29, True))
# gap through the stop fills at the open
closes = [100] * 25 + [105, 106, 106]; o, h, l, c = bars(closes); o = np.r_[o, 90.0]; h = np.r_[h, 91.0]; l = np.r_[l, 89.0]; c = np.r_[c, 90.0]
T = C.simulate(o, h, l, c, 0.0); e, A = 105.0, C.atr(h, l, c)[25]
check("gap below the stop -> fill at the open 90", round(T[0][4], 6), round((90 - e) / (3 * A), 6))
# +1R then trail: run up to 125, then drop - exit at best - 2 ATR (not at the initial stop)
closes = [100] * 25 + [105] + list(range(107, 126, 2)) + [100]; o, h, l, c = bars(closes)
T = C.simulate(o, h, l, c, 0.0); i, j, k, d, R, op = T[0]
check("trend trade exits by the trail with a profit > 2R", R > 2, True)
# short mirror
closes = [100] * 25 + [95] + [94] * 3 + [105]; o, h, l, c = bars(closes); T = C.simulate(o, h, l, c, 0.0)
check("short breakout, then stopped above", (T[0][3], T[0][4] < -0.9), (-1, True))
# cost: 0.1% of 105 on a 6.x point risk
closes = [100] * 25 + [105] + [106] * 3; o, h, l, c = bars(closes); T = C.simulate(o, h, l, c, 0.001)
check("open trade at the end is flagged", T[-1][5], True)
# shuffled twins keep the bars' ratios
df = pd.DataFrame(dict(zip("ohlc", bars(np.cumsum(np.random.default_rng(1).normal(0, 1, 300)) + 500))), index=pd.bdate_range("2015-01-01", periods=300))
so, sh, sl, sc = C.shuffled(df, np.random.default_rng(2))
check("shuffle keeps the count of bars - 1", len(sc), 299)
check("shuffle keeps the multiset of daily close ratios", sorted(np.round(sc / np.r_[df.c.values[0], sc[:-1]], 9)) == sorted(np.round(df.c.values[1:] / df.c.values[:-1], 9)), True)
# random walk: no trend persistence -> p should not be tiny
rng = np.random.default_rng(3); c = 1000 * np.exp(np.cumsum(rng.normal(0, 0.012, 3000)))
o = np.r_[c[0], c[:-1]]; df = pd.DataFrame(dict(o=o, h=np.maximum(o, c) * 1.004, l=np.minimum(o, c) * 0.996, c=c), index=pd.bdate_range("2012-01-02", periods=3000))
r = C.run_market("rw", df, 0.0005, nnull=100)
print(f"  info: random walk {C.fmt(r['all'])}  p {r['p']:.2f}")
check("random walk: p > 0.05", r["p"] > 0.05, True)
# planted trend persistence (momentum in returns) -> the system finds it
rng = np.random.default_rng(4); e = rng.normal(0, 0.01, 3000); x = np.zeros(3000)
for t in range(1, 3000): x[t] = 0.45 * x[t - 1] + e[t]
c = 1000 * np.exp(np.cumsum(x + 0.0)); o = np.r_[c[0], c[:-1]]
df = pd.DataFrame(dict(o=o, h=np.maximum(o, c) * 1.003, l=np.minimum(o, c) * 0.997, c=c), index=pd.bdate_range("2012-01-02", periods=3000))
r = C.run_market("trend", df, 0.0005, nnull=100)
print(f"  info: planted momentum {C.fmt(r['all'])}  p {r['p']:.2f}")
check("planted momentum: p <= 0.05", r["p"] <= 0.05, True)
print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
