"""Round 30 - Sunday Globex gap fade (NQ, sister ES). Pre-registration: loop/RESULTS.md '## Round 30'.
    python loop\r30_sungap.py [--check]   -> loop\r30_sungap_results.txt
"""
import os, sys, itertools, datetime as dt, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, CL = 930, 1319; EXITS = {"03:00": 539, "09:30": 930}
VARS = list(itertools.product((0.3, 0.5), EXITS))
ROLLMON = {Q.third_friday(y, m) - dt.timedelta(d) for y in range(2011, 2028) for m in (3, 6, 9, 12) for d in (4, 11)}


def trades(sym, k, ex, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    onr = [float(s["h"][:R0].max() - s["l"][:R0].min()) for s in S]
    for i in range(21, len(S)):
        s, f = S[i], S[i - 1]
        if s["d"].year < 2012 or s["d"].weekday() != 0 or f["d"].weekday() != 4 or (s["d"] - f["d"]).days > 4: continue
        if s["d"].date() in ROLLMON: continue
        gap = float(s["o"][0]) - float(f["c"][CL]); avg = np.mean(onr[i - 20:i])
        if (abs(gap) >= 0.1 * avg) if control else (abs(gap) <= k * avg): continue
        side = -int(np.sign(gap))
        if side == 0: continue
        e = float(s["o"][late]); xi = EXITS[ex]; x = float(s["o"][xi]) if ex == "09:30" else float(s["c"][xi])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((gap, avg, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 0.3, "09:30", detail=True) if r[0].year == 2016]
        say(f"check: {len(T)} trades in 2016 (k 0.3, 09:30); excluded Mondays 2016: " + ", ".join(str(d) for d in sorted(ROLLMON) if d.year == 2016))
        for r in T[:6]: say(f"  {r[0].date()} gap {r[3]:+.2f} (avg ON range {r[4]:.1f}) entry {r[5]:.2f} exit {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for v in VARS:
        a = S1.stat(trades("NQ", *v), 2012, 2019); grid.append((v, a))
        say(f"  k {v[0]} exit {v[1]}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    v, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {v[0]}, exit {v[1]} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", *v, cost_mult, late, control)
    r = B.run(f"Sunday gap fade NQ (k {v[0]}, to {v[1]}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 30: {r}")
    open(os.path.join(H, "r30_sungap_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
