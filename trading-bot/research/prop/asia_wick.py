"""Three user ideas (06.12.2026), all from 10:00 Israel = 03:00 New York, Asia = 18:00-00:00 NY (also 20:00).
A) WICK LADDER. Price at 03:00 ABOVE the Asia 0.5 -> take the 15-min candle that made the Asia high, its upper wick
   (body top -> high), fib 0.1..1.0 over it. Price rises into the 0.5-0.9 part of the wick and does not run past its top
   (also tried 0.6-0.9 and the whole wick 0-1.0),
   then drops D points from its high since the touch (user: 20; tried 10 / 30) -> SHORT. Mirror below the 0.5 with the
   lower wick of the Asia-low candle -> LONG. Stops: beyond the Asia extreme +2, beyond the high since the touch +2, or
   fixed 40 / 60. Targets: +20, +40, or the Asia 0.5. One trade per day, 03:00-12:00 NY.
B) REVERSED: the same trigger, the opposite side.
C) SWEEP + CLOSE + VALUE AREA. A candle (5 or 15 min) trades below the Asia low (03:00-11:00); wait for a later candle
   to CLOSE above that sweep candle's high (within 12 candles); volume profile from the sweep candle to the closing
   candle (1-min bars, 70%) -> LONG limit at its value-area LOW. Mirror: sweep of the high, close below the sweep
   candle's low, SHORT at the value-area HIGH. Stop: beyond the sweep extreme +2 or fixed 40; targets +20 / +40 / Asia 0.5.
Chosen on 2023-24, judged once on 2025-26, next to the random side.
    python prop\\asia_wick.py     (~10-15 min)  -> prop\\asia_wick_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from asia_fib import value_area
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
K0, K1 = J(3, 0), J(12, 0)


def wick(S, i, asia, zone, D):
    """-> list of trade dicts (0 or 1) for idea A"""
    s = S[i]; o, h, l, c = s["o"], s["h"], s["l"], s["c"]; a0, a1 = J(*asia), J(0, 0)
    ah, al = h[a0:a1].max(), l[a0:a1].min(); mid = (ah + al) / 2; px = c[K0 - 1]
    bars = [(b, b + 15) for b in range(a0, a1, 15)]
    if px > mid:
        b0, b1 = max(bars, key=lambda x: h[x[0]:x[1]].max()); top = max(o[b0], c[b1 - 1]); w = ah - top
        if w < 2: return []
        zlo = top + zone[0] * w; seg = h[K0:K1]; hit = np.nonzero(seg >= zlo)[0]
        if not len(hit): return []
        t0 = K0 + hit[0]; rmax = np.maximum.accumulate(h[t0:K1]); trig = np.nonzero(l[t0:K1] <= rmax - D)[0]
        if not len(trig) or rmax[trig[0]] > top + zone[1] * w: return []          # ran past the zone's top = not a rejection inside it
        k = t0 + trig[0]; e = rmax[trig[0]] - D
        return [dict(i=i, k=k, side=-1, px=float(e), ext=float(max(ah, rmax[trig[0]])), runx=float(rmax[trig[0]]), mid=float(mid))]
    b0, b1 = min(bars, key=lambda x: l[x[0]:x[1]].min()); bot = min(o[b0], c[b1 - 1]); w = bot - al
    if w < 2: return []
    zhi = bot - zone[0] * w; hit = np.nonzero(l[K0:K1] <= zhi)[0]
    if not len(hit): return []
    t0 = K0 + hit[0]; rmin = np.minimum.accumulate(l[t0:K1]); trig = np.nonzero(h[t0:K1] >= rmin + D)[0]
    if not len(trig) or rmin[trig[0]] < bot - zone[1] * w: return []
    k = t0 + trig[0]; e = rmin[trig[0]] + D
    return [dict(i=i, k=k, side=1, px=float(e), ext=float(min(al, rmin[trig[0]])), runx=float(rmin[trig[0]]), mid=float(mid))]


def sweep(S, i, asia, tf):
    s = S[i]; o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], np.maximum(s["v"], 1); a0, a1 = J(*asia), J(0, 0)
    ah, al = h[a0:a1].max(), l[a0:a1].min(); mid = (ah + al) / 2; out = []
    for side in (1, -1):
        for b in range(K0, J(11, 0), tf):
            bh, bl = h[b:b + tf].max(), l[b:b + tf].min()
            if (side == 1 and bl < al) or (side == -1 and bh > ah):
                for q in range(b + tf, min(b + tf * 13, K1), tf):
                    cl = c[q + tf - 1]
                    if (side == 1 and cl > bh) or (side == -1 and cl < bl):
                        vah, val = value_area(h[b:q + tf], l[b:q + tf], v[b:q + tf]); e = val if side == 1 else vah
                        f = np.nonzero((l[q + tf:K1] <= e) if side == 1 else (h[q + tf:K1] >= e))[0]
                        if len(f): out.append(dict(i=i, k=q + tf + f[0], side=side, px=float(e), ext=float(bl if side == 1 else bh), runx=float(bl if side == 1 else bh), mid=float(mid)))
                        break
                break
    return out


def exits(r, stop, tgt):
    e, sd = r["px"], r["side"]
    sl = {"extreme": abs(e - r["ext"]) + 2, "run": abs(e - r["runx"]) + 2, "40": 40.0, "60": 60.0}[stop]
    tp = {"20": 20.0, "40": 40.0, "mid": (r["mid"] - e) * sd}[tgt]
    return tp, sl


def score(S, rows, yr, stop, tgt, flip=False):
    if not rows: return None
    ev = [(r["i"], r["k"], -r["side"] if flip else r["side"], r["px"], True) for r in rows]; P = paths(S, ev); res = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        out, opp, lw = [], [], []
        for r, p in zip(rows, P):
            if p[0] is None or not y0 <= yr[r["i"]] <= y1: continue
            tp, sl = exits(r, stop, tgt)
            if flip: tp, sl = sl, tp                                                   # reversed: the old stop is the new target
            if tp < 3 or sl < 3: continue
            out.append(trade(p[0], tp, sl)[0]); opp.append(trade(p[1], tp, sl)[0]); lw.append((sl + COST) / (tp - COST))
        res[per] = (len(out), np.mean(np.array(out) > 0) if out else np.nan, np.mean(out) if out else np.nan, (np.mean(out) + np.mean(opp)) / 2 if out else np.nan, np.median(lw) if lw else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); rows = []; idx = [i for i in range(1, len(S)) if yr[i] >= 2023]
    for asia in ((18, 0), (20, 0)):
        for zone, D in itertools.product(((0.5, 0.9), (0.6, 0.9), (0.0, 1.0)), (10, 20, 30)):
            R = [t for i in idx for t in wick(S, i, asia, zone, D)]
            for stop, tgt, flip in itertools.product(("extreme", "run", "40", "60"), ("20", "40", "mid"), (False, True)):
                sc = score(S, R, yr, stop, tgt, flip)
                if sc and sc["is"][0] >= 20:
                    rows.append(dict(idea="B reversed" if flip else "A wick ladder", var=f"Asia {asia[0]}:00, zone {zone[0]}-{zone[1]}, D {D}, stop {stop}, target {tgt}", **{f"{p}_{x}": sc[p][j] for p in ("is", "oos") for j, x in enumerate(("n", "win", "avg", "rnd", "loss"))}))
        for tf in (5, 15):
            R = [t for i in idx for t in sweep(S, i, asia, tf)]
            for stop, tgt in itertools.product(("extreme", "40"), ("20", "40", "mid")):
                sc = score(S, R, yr, stop, tgt)
                if sc and sc["is"][0] >= 20:
                    rows.append(dict(idea="C sweep + VA", var=f"Asia {asia[0]}:00, {tf}-min candles, stop {stop}, target {tgt}", **{f"{p}_{x}": sc[p][j] for p in ("is", "oos") for j, x in enumerate(("n", "win", "avg", "rnd", "loss"))}))
    D_ = pd.DataFrame(rows); D_.to_csv(os.path.join(H, "asia_wick_grid.csv"), index=False)
    L_ = ["Asia wick ladder / reversed / sweep + value area - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", ""]
    for idea, g in D_.groupby("idea"):
        pos = g[g.is_avg > 0]
        L_ += [f"=== {idea}: {len(g)} variants, positive on 2023-24 {len(pos)}, of those positive on 2025-26 {(pos.oos_avg > 0).mean() if len(pos) else float('nan'):.0%} (noise = 50%)",
               f"{'variant':62} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rnd 25-26':>9} {'n 25-26':>7}"]
        for _, r in g.sort_values("is_avg", ascending=False).head(6).iterrows():
            L_.append(f"{r['var']:62} {r.is_win:9.1%} {r.oos_win:9.1%} {f'{r.oos_loss:.1f} wins':>9} {r.is_avg:+9.2f} {r.oos_avg:+9.2f} {r.oos_rnd:+9.2f} {int(r.oos_n):7d}")
        L_.append("")
    open(os.path.join(H, "asia_wick_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
