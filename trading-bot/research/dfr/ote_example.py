"""Export two REAL OTE trades (one winner, one loser) for Edge Lab's Theory Board.

Same rules as ote_live.py (NY 09:30-15:45, target B + 0.27 x leg, 2-tick fills, 1 pt cost, one position at a time).
Picks the most recent 2025-26 trades whose leg is a typical size (1-2 x the 0.25% threshold) and lasted 10-150 minutes.
Writes trading-bot/edge-lab/public/js/theories/ote_examples.js (local only, not committed) - reload the Theory Board.

    python dfr/ote_example.py
"""
import os, json, math, numpy as np
from dfr_zones import load
import ote_zones as OZ
from ote_live import TICK, COST

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "edge-lab", "public", "js", "theories", "ote_examples.js")
W0, W1 = 930, 1305


def trades(s):
    """ote_live.day_trades with the leg's pivot times kept, returning full trade records."""
    h, l, c = s["h"], s["l"], s["c"]; th = OZ.TH * s["C"]; out = []
    state, piv, pivT = 0, None, None; hi, lo, hiT, loT = h[OZ.T0], l[OZ.T0], OZ.T0, OZ.T0
    legs = {1: None, -1: None}; pos = None
    for j in range(OZ.T0, OZ.T1):
        if pos is not None:
            hit = None
            if (pos["d"] == 1 and l[j] <= pos["st"]) or (pos["d"] == -1 and h[j] >= pos["st"]): hit = (pos["st"], -1.0 - COST / pos["R"])
            elif (pos["d"] == 1 and h[j] >= pos["tp"]) or (pos["d"] == -1 and l[j] <= pos["tp"]):
                hit = (pos["tp"], (pos["tp"] - pos["e"]) * pos["d"] / pos["R"] - COST / pos["R"])
            if hit: out.append(dict(pos, jx=j, px=hit[0], r=hit[1], th=th)); pos = None
        for d in (1, -1):
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * 0.705 * size
            if (d == 1 and l[j] <= e - 2 * TICK) or (d == -1 and h[j] >= e + 2 * TICK):
                g[2] = True
                if pos is None and W0 <= j < W1:
                    st = A - d * 2 * TICK
                    pos = dict(d=d, A=A, B=B, jA=g[3], jB=g[4], e=e, st=st, tp=B + d * 0.27 * size, R=abs(e - st), ji=j, size=size)
        if state == 1:
            if h[j] > hi: hi, hiT = h[j], j; legs[1] = [piv, hi, False, pivT, hiT]
            if l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        elif state == -1:
            if l[j] < lo: lo, loT = l[j], j; legs[-1] = [piv, lo, False, pivT, loT]
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
        else:
            if h[j] > hi: hi, hiT = h[j], j
            if l[j] < lo: lo, loT = l[j], j
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
            elif l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    if pos is not None: out.append(dict(pos, jx=OZ.T1 - 1, px=float(c[OZ.T1 - 1]), r=(c[OZ.T1 - 1] - pos["e"]) * pos["d"] / pos["R"] - COST / pos["R"], th=th))
    return out


def export(s, t, label):
    a = max(OZ.T0, t["jA"] - 15); b = min(OZ.T1, t["jx"] + 25); n = b - a
    k = max(1, math.ceil(n / 150))                                   # aggregate to k-minute bars, at most ~150 candles
    bars = []
    for x in range(a, b, k):
        y = min(x + k, b)
        bars.append([int(x), round(float(s["o"][x]), 2), round(float(s["h"][x:y].max()), 2), round(float(s["l"][x:y].min()), 2), round(float(s["c"][y - 1]), 2)])
    hm = lambda j: f"{(18 * 60 + j) // 60 % 24:02d}:{(18 * 60 + j) % 60:02d}"
    rnd = lambda v: round(float(v), 2)
    return dict(label=label, date=str(s["d"].date()), tf=k, start=a, bars=bars, dir=t["d"], A=rnd(t["A"]), B=rnd(t["B"]),
                tA=hm(t["jA"]), tB=hm(t["jB"]), iA=(t["jA"] - a) // k, iB=(t["jB"] - a) // k, entry=rnd(t["e"]), stop=rnd(t["st"]),
                target=rnd(t["tp"]), exit=rnd(t["px"]), tIn=hm(t["ji"]), tOut=hm(t["jx"]), iIn=(t["ji"] - a) // k, iOut=(t["jx"] - a) // k,
                f62=rnd(t["B"] - t["d"] * 0.62 * t["size"]), f79=rnd(t["B"] - t["d"] * 0.79 * t["size"]), leg=rnd(t["size"]),
                risk=rnd(t["R"]), r=round(float(t["r"]), 2), minutes=int(t["jx"] - t["ji"]))


if __name__ == "__main__":
    S = [s for s in load() if s["d"].year >= 2025]
    win = loss = None
    for s in reversed(S):
        for t in trades(s):
            ok = t["th"] <= t["size"] <= 2 * t["th"] and 10 <= t["jx"] - t["ji"] <= 150 and t["jA"] >= OZ.T0
            if not ok: continue
            if win is None and t["r"] > 2.5: win = export(s, t, "win")
            if loss is None and t["r"] < -0.9: loss = export(s, t, "loss")
        if win and loss: break
    ex = [x for x in (win, loss) if x]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("// generated by research/dfr/ote_example.py from your NQ data - local only\nexport default " + json.dumps(ex) + ";\n")
    for x in ex: print(f"{x['label']}: {x['date']} {'long' if x['dir'] == 1 else 'short'} entry {x['tIn']} {x['entry']} stop {x['stop']} target {x['target']} -> {x['tOut']} {x['r']:+.2f}R")
    print(f"saved {os.path.abspath(OUT)} - reload the Theory Board in Edge Lab")
