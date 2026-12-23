import random, sys
sys.path.insert(0, "."); from exits import *
ts1, b1 = load(); ts, bars = resample(ts1, b1, 1); O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
F = dict(t0=570, t1=930, kinds=("poi", "chain", "smt"), side=-1, rmin=0, rmax=999)
XS = {"fixed 2R": dict(t1=2, p1=1.0, t2=None, be=False, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @2R, runner trail 1R": dict(t1=2, p1=0.5, t2=None, be=True, be_off=0, trail=1.0, barTrail=False, tstop=0)}
shorts = [s for s in sigs if s[1] == -1]
risks = [((s[3] if s[3] is not None else H[s[0]]) + 1 - C[s[0]]) for s in shorts]; risks = [r for r in risks if r > 0]
rth = [i for i in range(len(C) - 1) if 570 <= mins(ts[i]) < 930]
for xn, X in XS.items():
    real = sum(t[1] for t in sim(ts, O, H, L, C, sigs, X, F)); random.seed(4); res = []
    for _ in range(300):
        fake = [(i, -1, "poi", C[i] + random.choice(risks) - 1) for i in random.sample(rth, len(shorts))]
        res.append(sum(t[1] for t in sim(ts, O, H, L, C, fake, X, dict(F, kinds=("poi",)))))
    res.sort(); print(f"shorts only / {xn}: real ${real:.0f} vs RANDOM SHORTS same stops: median ${res[150]:.0f}, 95th ${res[285]:.0f}, random>=real {sum(r >= real for r in res)/300:.0%}")
print(f"market: {C[0]:.0f} -> {C[-1]:.0f} ({100*(C[-1]/C[0]-1):+.1f}%)")
