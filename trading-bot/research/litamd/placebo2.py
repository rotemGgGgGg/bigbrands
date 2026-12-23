import random, sys
sys.path.insert(0, "."); from litamd_bt import *
ts1, b1 = load(); ts, bars = resample(ts1, b1, 1)
O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
real_tr = backtest(ts, O, H, L, C, sigs, 2.0); real = sum(t[3] for t in real_tr)
risks = []
for i, d, k, z in sigs:
    if 570 <= ts[i].hour * 60 + ts[i].minute < 930:
        st = ((z if z is not None else L[i]) - 1) if d == 1 else ((z if z is not None else H[i]) + 1); rk = (C[i] - st) * d
        if rk > 0: risks.append(rk)
rth = [i for i in range(len(C) - 1) if 570 <= ts[i].hour * 60 + ts[i].minute < 930]
random.seed(2); res = []
for _ in range(500):
    fake = []
    for i in random.sample(rth, len(sigs)):
        d = random.choice((1, -1)); rk = random.choice(risks); fake.append((i, d, "poi", C[i] - d * (rk - 1)))   # same stop sizes as the real signals
    res.append(sum(t[3] for t in backtest(ts, O, H, L, C, fake, 2.0)))
res.sort(); print(f"real ${real:.0f} ({len(real_tr)} trades)  vs random times/sides with the SAME stop sizes: median ${res[250]:.0f}, 95th pct ${res[475]:.0f}, random >= real: {sum(r >= real for r in res)/500:.1%}")
