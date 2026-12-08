"""Round 34 - vol-target flow: next RTH session against a big VXN move (NQ, sister ES on the same signal).
    python loop\r34_voltarget.py [--check]   -> loop\r34_voltarget_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, FLAT = 930, 1314
V = pd.read_csv(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "vxn.csv"))
V.index = pd.to_datetime(V["DATE"], format="%m/%d/%Y"); V = V["CLOSE"].astype(float).sort_index()
dl = np.log(V).diff(); Z = (dl / dl.shift(1).rolling(20).std()).dropna()


def trades(sym, k, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; zi = Z.index.values; j = 0
    for s in S:
        d = np.datetime64(s["d"].normalize())
        if s["d"].year < 2012: continue
        p = np.searchsorted(zi, d) - 1                                       # the last VXN day strictly before the session
        if p < 0 or (d - zi[p]) > np.timedelta64(4, "D"): continue
        z = float(Z.iloc[p])
        if (abs(z) >= 0.5) if control else (abs(z) <= k): continue
        side = -int(np.sign(z))
        if side == 0: continue
        e = float(s["o"][R0 + late]); x = float(s["c"][FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((str(Z.index[p].date()), z, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | VXN {V.index[0].date()} .. {V.index[-1].date()} ({len(V)} days)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 2.0, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (k 2)")
        for r in T[:5]: say(f"  session {r[0].date()} <- VXN day {r[3]} z {r[4]:+.2f} entry {r[5]:.2f} exit {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for k in (1.5, 2.0):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"vol-target flow (VXN) NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 34: {v}")
    open(os.path.join(H, "r34_voltarget_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
