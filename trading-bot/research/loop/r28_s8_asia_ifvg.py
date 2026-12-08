"""Round 28 - SETUP LAB S8: London sweeps the Asia high / low; an IFVG at 09:30-10:30 -> toward Asia (NQ, sister ES).
    python loop\r28_s8_asia_ifvg.py [--check]   -> loop\r28_s8_asia_ifvg_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, R0, R1, FLAT, NB = S1.TICK, S1.R0, S1.R1, S1.FLAT, S1.NB; TGTS = ("2R", "mid", "12:00"); A1, L1x = 540, 840


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    rng_ = [float(s["h"][R0:R1].max() - s["l"][R0:R1].min()) for s in S]
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        aH, aL = float(s["h"][:A1].max()), float(s["l"][:A1].min())
        if control:
            sh = np.random.default_rng(int(s["d"].strftime("%Y%m%d"))).choice([-1, 1]) * 0.5 * np.mean(rng_[i - 20:i])
            aH, aL = aH + sh, aL + sh
        mid = (aH + aL) / 2; up = s["h"][A1:L1x].max() >= aH + TICK; dn = s["l"][A1:L1x].min() <= aL - TICK
        if up == dn: continue
        dirn = 1 if up else -1; side = -dirn
        o, h, l, c = S1.bars5(s); ent = fa = None
        for k in range(1, 12):
            for f in range(k - 1, max(1, k - 6) - 1, -1):                 # FVG third bar f, most recent first
                if f < 2: continue
                if dirn == 1 and l[f] > h[f - 2] and c[k] < h[f - 2]: ent, fa = k, f - 2; break
                if dirn == -1 and h[f] < l[f - 2] and c[k] > l[f - 2]: ent, fa = k, f - 2; break
            if ent is not None: break
        if ent is None: continue
        m = R0 + 5 * ent + 5 + late; flat = 1079 if tgt == "12:00" else FLAT
        e = float(s["o"][m])
        if (mid - e) * side <= 0: continue
        ext = h[fa:ent + 1].max() if side == -1 else l[fa:ent + 1].min(); st = ext - side * TICK; R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        tp = e + side * 2 * R if tgt == "2R" else (mid if tgt == "mid" else None)
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, flat + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[flat])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, aL, aH, ent, e, st, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", "mid", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (mid target)")
        for r in T[:5]: say(f"  {r[0].date()} Asia {r[4]:.2f}-{r[5]:.2f} IFVG {hm(r[6])} side {r[3]:+d} entry {r[7]:.2f} stop {r[8]:.2f} exit {r[9]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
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
    v = B.run(f"S8 Asia/London sweep -> IFVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 28: {v}")
    open(os.path.join(H, "r28_s8_asia_ifvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
