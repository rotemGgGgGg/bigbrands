"""Round 21 - SETUP LAB S1: yesterday's POC touched, then an approach FVG is inverted -> trade away (NQ, sister ES).
    python loop\\r21_s1_poc_ifvg.py [--check]   -> loop\\r21_s1_poc_ifvg_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, R1, FLAT, NB = 930, 1320, 1314, 78; _S, _L = {}, {}
TGTS = ("2R", "VA", "eod")


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def levels(sym, i):
    """yesterday's (session i) RTH POC, VAL, VAH"""
    if (sym, i) in _L: return _L[(sym, i)]
    s = load(sym)[i]; h, l, c = (s[k][R0:R1].astype(float) for k in "hlc"); v = s["v"][R0:R1].astype(float)
    if v.sum() <= 0: v = np.ones_like(v)
    tp = (h + l + c) / 3; bw = tp.mean() * 0.00025; lo0 = tp.min()
    prof = np.bincount(np.floor((tp - lo0) / bw).astype(int), weights=v); poc = int(prof.argmax()); lo = hi = poc; tot = prof[poc]
    while tot < 0.70 * prof.sum():
        up = prof[hi + 1] if hi + 1 < len(prof) else -1.0; dn = prof[lo - 1] if lo > 0 else -1.0
        if up < 0 and dn < 0: break
        if up >= dn: hi += 1; tot += up
        else: lo -= 1; tot += dn
    _L[(sym, i)] = (lo0 + (poc + 0.5) * bw, lo0 + lo * bw, lo0 + (hi + 1) * bw); return _L[(sym, i)]


def bars5(s):
    o = s["o"][R0:R1].reshape(NB, 5)[:, 0].astype(float); c = s["c"][R0:R1].reshape(NB, 5)[:, -1].astype(float)
    h = s["h"][R0:R1].reshape(NB, 5).max(1).astype(float); l = s["l"][R0:R1].reshape(NB, 5).min(1).astype(float)
    return o, h, l, c


def trades(sym, tgt, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    rng_ = [float(s["h"][R0:R1].max() - s["l"][R0:R1].min()) for s in S]
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012 or (s["d"] - S[i - 1]["d"]).days > 4: continue
        poc, val, vah = levels(sym, i - 1)
        if control:
            sh = np.random.default_rng(int(s["d"].strftime("%Y%m%d"))).choice([-1, 1]) * 0.5 * np.mean(rng_[i - 20:i])
            poc, val, vah = poc + sh, val + sh, vah + sh
        o, h, l, c = bars5(s); t = next((k for k in range(6, 60) if l[k] <= poc <= h[k]), None)   # bars 6..59 = 10:00 .. 14:55
        if t is None or c[t - 1] == poc: continue
        frm = 1 if c[t - 1] > poc else -1                                    # +1 = came down from above
        fv = None
        for k in range(max(2, t - 5), t + 1):                                # third bar k within the 6 bars up to the touch
            if frm == 1 and h[k] < l[k - 2]: fv = (k, l[k - 2])              # bearish FVG, far side = a.low
            if frm == -1 and l[k] > h[k - 2]: fv = (k, h[k - 2])             # bullish FVG, far side = a.high
        if fv is None: continue
        far = fv[1]; ent = None
        for k in range(t + 1, min(t + 7, NB)):
            if (c[k] > far) if frm == 1 else (c[k] < far): ent = k; break
        if ent is None: continue
        side = frm; m = R0 + 5 * ent + 5 + late                               # next 1-min open after the bar's close
        if m > FLAT: continue
        e = float(s["o"][m]); ext = l[t:ent + 1].min() if side == 1 else h[t:ent + 1].max(); st = ext - side * TICK
        R = (e - st) * side
        if R <= 0 or R < 0.001 * e: continue
        tp = e + side * 2 * R if tgt == "2R" else ((vah if side == 1 else val) if tgt == "VA" else None)
        if tp is not None and (tp - e) * side <= 0: continue
        x = None; H1, L1, C1 = s["h"], s["l"], s["c"]
        for j in range(m, FLAT + 1):
            if (L1[j] <= st) if side == 1 else (H1[j] >= st): x = st - side * TICK; break
            if tp is not None and ((H1[j] >= tp) if side == 1 else (L1[j] <= tp)): x = tp; break
        if x is None: x = float(C1[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, poc, t, ent, e, st, tp, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda k: f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", "2R", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control (moved POC) ' if ctl else ''}trades in 2012 (2R)")
            for r in T[:5]: say(f"  {r[0].date()} POC {r[4]:.2f} touch bar {hm(r[5])} IFVG bar {hm(r[6])} side {r[3]:+d} entry {r[7]:.2f} stop {r[8]:.2f} tgt {r[9]:.2f} exit {r[10]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for tg in TGTS:
        a = stat(trades("NQ", tg), 2012, 2019); grid.append((tg, a))
        say(f"  target {tg:3}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    tg, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: target {tg} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", tg, cost_mult, late, control)
    v = B.run(f"S1 POC touch -> IFVG NQ (target {tg}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 21: {v}")
    open(os.path.join(H, "r21_s1_poc_ifvg_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
