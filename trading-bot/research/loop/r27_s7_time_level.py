"""Round 27 - SETUP LAB S7: S1-S5 levels, touch only at 09:50-10:10 / 13:50-14:10, IFVG away (NQ, sister ES).
    python loop\r27_s7_time_level.py [--check]   -> loop\r27_s7_time_level_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, R0, R1, FLAT, NB = S1.TICK, S1.R0, S1.R1, S1.FLAT, S1.NB; TGTS = ("2R", "eod")
TURN = {4, 5, 6, 7, 52, 53, 54, 55}                                     # bars starting 09:50..10:05, 13:50..14:05


def event(o, h, l, c, lv, bars):
    """first S1-form event for level lv among touch bars `bars` -> (touch bar, entry bar, side) or None"""
    for t in bars:
        if not (l[t] <= lv <= h[t]) or t < 1 or c[t - 1] == lv: continue
        frm = 1 if c[t - 1] > lv else -1; fv = None
        for k in range(max(2, t - 5), t + 1):
            if frm == 1 and h[k] < l[k - 2]: fv = l[k - 2]
            if frm == -1 and l[k] > h[k - 2]: fv = h[k - 2]
        if fv is None: return None                                        # the level's first touch decides
        for k in range(t + 1, min(t + 7, NB)):
            if (c[k] > fv) if frm == 1 else (c[k] < fv): return t, k, frm
        return None
    return None


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    bars = [k for k in range(1, 60) if (k in TURN) != control]
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if s["d"].year < 2012 or (s["d"] - y["d"]).days > 4: continue
        poc, val, vah = S1.levels(sym, i - 1)
        L = [poc, vah, val, float(y["h"][R0:R1].max()), float(y["l"][R0:R1].min()), float(s["h"][:R0].max()), float(s["l"][:R0].min())]
        o, h, l, c = S1.bars5(s); best = None
        for lv in L:
            ev = event(o, h, l, c, lv, bars)
            if ev and (best is None or ev[0] < best[0]): best = ev
        if best is None: continue
        t, ent, side = best; m = R0 + 5 * ent + 5 + late
        if m > FLAT: continue
        e = float(s["o"][m]); ext = l[t:ent + 1].min() if side == 1 else h[t:ent + 1].max(); st = ext - side * TICK
        R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        tp = e + side * 2 * R if tgt == "2R" else None
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, FLAT + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, t, ent, e, st, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", "2R", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012 (2R)")
            for r in T[:4]: say(f"  {r[0].date()} touch {hm(r[4])} IFVG {hm(r[5])} side {r[3]:+d} entry {r[6]:.2f} stop {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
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
    v = B.run(f"S7 time x level x IFVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 27: {v}")
    open(os.path.join(H, "r27_s7_time_level_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
