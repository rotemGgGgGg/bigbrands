"""Round 25 - SETUP LAB S5: overnight high / low swept 09:30-10:30, then an IFVG back inside -> reverse (NQ, sister ES).
    python loop\r25_s5_on_ifvg.py [--check]   -> loop\r25_s5_on_ifvg_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, R0, R1, FLAT, NB = S1.TICK, S1.R0, S1.R1, S1.FLAT, S1.NB; TGTS = ("2R", "mid", "12:00")


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    rng_ = [float(s["h"][R0:R1].max() - s["l"][R0:R1].min()) for s in S]
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        oH, oL = float(s["h"][:R0].max()), float(s["l"][:R0].min())
        if control:
            sh = np.random.default_rng(int(s["d"].strftime("%Y%m%d"))).choice([-1, 1]) * 0.5 * np.mean(rng_[i - 20:i])
            oH, oL = oH + sh, oL + sh
        mid = (oH + oL) / 2
        o, h, l, c = S1.bars5(s); t = next((k for k in range(0, 12) if h[k] >= oH + TICK or l[k] <= oL - TICK), None)
        if t is None: continue
        up, dn = h[t] >= oH + TICK, l[t] <= oL - TICK
        if up and dn: continue
        dirn = 1 if up else -1; fv = None
        for k in range(max(2, t - 5), t + 1):
            if dirn == 1 and l[k] > h[k - 2]: fv = (k, h[k - 2])
            if dirn == -1 and h[k] < l[k - 2]: fv = (k, l[k - 2])
        if fv is None: continue
        far = fv[1]; ent = None
        for k in range(t + 1, min(t + 7, NB)):
            if (c[k] < far and c[k] < oH) if dirn == 1 else (c[k] > far and c[k] > oL): ent = k; break
        if ent is None: continue
        side = -dirn; m = R0 + 5 * ent + 5 + late; flat = 1079 if tgt == "12:00" else FLAT
        if m > flat: continue
        e = float(s["o"][m]); ext = h[t:ent + 1].max() if side == -1 else l[t:ent + 1].min(); st = ext - side * TICK
        R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        tp = e + side * 2 * R if tgt == "2R" else (mid if tgt == "mid" else None)
        if tp is not None and (tp - e) * side <= 0: continue
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, flat + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[flat])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, oL, oH, t, ent, e, st, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", "2R", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (2R)")
        for r in T[:5]: say(f"  {r[0].date()} ON {r[4]:.2f}-{r[5]:.2f} sweep {hm(r[6])} IFVG {hm(r[7])} side {r[3]:+d} entry {r[8]:.2f} stop {r[9]:.2f} exit {r[10]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for tg in TGTS:
        a = S1.stat(trades("NQ", tg), 2012, 2019); grid.append((tg, a))
        say(f"  target {tg:5}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    tg, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: target {tg} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", tg, cost_mult, late, control)
    v = B.run(f"S5 overnight sweep -> IFVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 25: {v}")
    open(os.path.join(H, "r25_s5_on_ifvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
