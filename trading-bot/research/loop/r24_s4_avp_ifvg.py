"""Round 24 - SETUP LAB S4: AVP zone pierced, then an IFVG back out of the zone -> fade (NQ, sister ES).
    python loop\r24_s4_avp_ifvg.py [--check]   -> loop\r24_s4_avp_ifvg_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, R0, R1, FLAT, NB = S1.TICK, S1.R0, S1.R1, S1.FLAT, S1.NB; TGTS = ("2R", "1S", "eod")
LAMR, EPS, HH = 0.59 / 1.10, 0.0011, 0.10


def zones(s, rng=None):
    S = float(s["Sx"]) * LAMR; M = float(s["M"]); C = float(s["C"]); h_ = HH * S
    Z = [(M + k * S - h_, M + k * S + h_) for k in (1, 2, 3)] + [(M - k * S - h_, M - k * S + h_) for k in (1, 2, 3)] + [(C * (1 - EPS), C * (1 + EPS))]
    if rng is not None: Z = [(a + d, b + d) for (a, b), d in zip(Z, rng.choice([-0.5, 0.5], len(Z)) * S)]
    return Z, S


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    for i in range(1, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        Z, Sv = zones(s, np.random.default_rng(int(s["d"].strftime("%Y%m%d"))) if control else None)
        o, h, l, c = S1.bars5(s); op = float(s["o"][R0]); ev = None
        for k in range(3, 30):                                            # bars starting 09:45 .. 11:55
            for a, b in Z:
                if a <= op <= b: continue
                if op < a and h[k] >= b + TICK: ev = (k, 1, a, b); break
                if op > b and l[k] <= a - TICK: ev = (k, -1, a, b); break
            if ev: break
        if ev is None: continue
        t, dirn, a, b = ev; fv = None
        for k in range(max(2, t - 5), t + 1):
            if dirn == 1 and l[k] > h[k - 2]: fv = (k, h[k - 2])
            if dirn == -1 and h[k] < l[k - 2]: fv = (k, l[k - 2])
        if fv is None: continue
        far = fv[1]; ent = None
        for k in range(t + 1, min(t + 7, NB)):
            if (c[k] < far and c[k] < a) if dirn == 1 else (c[k] > far and c[k] > b): ent = k; break
        if ent is None: continue
        side = -dirn; m = R0 + 5 * ent + 5 + late
        if m > FLAT: continue
        e = float(s["o"][m]); ext = h[t:ent + 1].max() if side == -1 else l[t:ent + 1].min(); st = ext - side * TICK
        R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        tp = e + side * 2 * R if tgt == "2R" else (e + side * Sv if tgt == "1S" else None)
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, FLAT + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, a, b, t, ent, e, st, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", "2R", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (2R)")
        for r in T[:5]: say(f"  {r[0].date()} zone {r[4]:.2f}-{r[5]:.2f} pierce {hm(r[6])} IFVG {hm(r[7])} side {r[3]:+d} entry {r[8]:.2f} stop {r[9]:.2f} exit {r[10]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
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
    v = B.run(f"S4 AVP pierce -> IFVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 24: {v}")
    open(os.path.join(H, "r24_s4_avp_ifvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
