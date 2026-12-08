"""Round 26 - SETUP LAB S6: trend day, first pullback to RTH VWAP, new FVG with the trend -> join it (NQ, sister ES).
    python loop\r26_s6_vwap_fvg.py [--check]   -> loop\r26_s6_vwap_fvg_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, R0, R1, FLAT, NB = S1.TICK, S1.R0, S1.R1, S1.FLAT, S1.NB; TGTS = ("2R", "HOD", "eod"); FH = 990


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    fr = [float(s["h"][R0:FH].max() - s["l"][R0:FH].min()) for s in S]
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        avg = np.mean(fr[i - 20:i]); M = float(s["c"][FH - 1]) - float(s["o"][R0])
        if (abs(M) >= 0.5 * avg) if control else (abs(M) <= avg): continue
        trend = int(np.sign(M))
        if trend == 0: continue
        hh, ll, cc = (s[k][R0:R1].astype(float) for k in "hlc"); v = s["v"][R0:R1].astype(float)
        if v.sum() <= 0: v = np.ones_like(v)
        vw = np.cumsum((hh + ll + cc) / 3 * v) / np.maximum(np.cumsum(v), 1e-9)
        o, h, l, c = S1.bars5(s); t = next((k for k in range(12, 60) if l[k] <= vw[5 * k + 4] <= h[k]), None)
        if t is None: continue
        ent = None
        for k in range(t + 2, min(t + 7, NB)):
            if k - 2 < t: continue
            if (l[k] > h[k - 2]) if trend == 1 else (h[k] < l[k - 2]): ent = k; break
        if ent is None: continue
        side = trend; m = R0 + 5 * ent + 5 + late
        if m > FLAT: continue
        e = float(s["o"][m]); ext = l[t:ent + 1].min() if side == 1 else h[t:ent + 1].max(); st = ext - side * TICK
        R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        hod = float(s["h"][R0:m].max()) if side == 1 else float(s["l"][R0:m].min())
        tp = e + side * 2 * R if tgt == "2R" else (hod if tgt == "HOD" else None)
        if tp is not None and (tp - e) * side <= 0: continue
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, FLAT + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, M, t, ent, e, st, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", "2R", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012 (2R)")
            for r in T[:4]: say(f"  {r[0].date()} first hour {r[4]:+.2f} touch {hm(r[5])} FVG {hm(r[6])} side {r[3]:+d} entry {r[7]:.2f} stop {r[8]:.2f} exit {r[9]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for tg in TGTS:
        a = S1.stat(trades("NQ", tg), 2012, 2019); grid.append((tg, a))
        say(f"  target {tg:3}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    tg, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: target {tg} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", tg, cost_mult, late, control)
    v = B.run(f"S6 VWAP pullback -> FVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 26: {v}")
    open(os.path.join(H, "r26_s6_vwap_fvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
