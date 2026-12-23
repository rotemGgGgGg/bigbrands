import random, sys
sys.path.insert(0, "."); from litamd_bt import *
ts1, b1 = load(); ts, bars = resample(ts1, b1, 1)
O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
real = sum(t[3] for t in backtest(ts, O, H, L, C, sigs, 2.0))
first = backtest(ts, O, H, L, C, [s for s in sigs if ts[s[0]] < datetime(2026, 11, 18)], 2.0); second = backtest(ts, O, H, L, C, [s for s in sigs if ts[s[0]] >= datetime(2026, 11, 18)], 2.0)
report("1m all 2R  Oct19-Nov17", first); report("1m all 2R  Nov18-Dec17", second)
rth = [i for i in range(len(C) - 1) if 570 <= ts[i].hour * 60 + ts[i].minute < 930]
random.seed(1); res = []
for _ in range(300):   # same number of signals, random times + random side, stop = that bar's extreme + 1 pt
    fake = [(i, random.choice((1, -1)), "poi", None) for i in random.sample(rth, len(sigs))]
    res.append(sum(t[3] for t in backtest(ts, O, H, L, C, fake, 2.0)))
res.sort(); print(f"real ${real:.0f}  vs random entries: median ${res[150]:.0f}, 90th pct ${res[270]:.0f}, share of random >= real: {sum(r >= real for r in res)/300:.0%}")
