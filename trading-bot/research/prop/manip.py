"""Manipulation -> value area (user idea, 06.12.2026). Window 04:00-05:30 Israel = 21:00-22:30 New York.
  manipulation  ref = max(open of 04:22, close of 04:21); compare with the close of 04:45 (1-min):
                price went UP -> look for SHORTS; DOWN -> LONGS ('the other way').    [also tried: WITH the manipulation]
  value area    5-min candles from 04:45: volume profile (1-min bars, 70%) of the 04:45 + 04:50 candles; SHORT limit at
                the value-area HIGH (long at the LOW). Not filled -> extend the profile one 5-min candle at a time and
                use the new VAH / VAL. Entries until 05:30 Israel. One trade a night.
  exits         mine to choose -> tried: stop beyond the profile's extreme +2 or fixed 15 / 25 / 40;
                target +5 / +10 / +15 / +20, or the other side of the value area.
Chosen on 2023-24, judged once on 2025-26, next to the random side.  (Israel = New York + 7 most of the year.)
    python prop\\manip.py     (~5 min)  -> prop\\manip_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from asia_fib import value_area
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
IL = lambda hh, mm: J((hh - 7) % 24, mm)                       # Israel clock -> session minute


def setups(S, mode):
    out = []
    for i, s in enumerate(S):
        if s["d"].year < 2023: continue
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], np.maximum(s["v"], 1)
        ref = max(o[IL(4, 22)], c[IL(4, 21)]); move = c[IL(4, 45)] - ref
        if move == 0: continue
        side = -int(np.sign(move)) if mode == "against" else int(np.sign(move))
        a = IL(4, 45); end = IL(5, 30)
        for q in range(a + 10, end, 5):                        # profile = a .. q (closed 5-min candles), live for the next 5 min
            vah, val = value_area(h[a:q], l[a:q], v[a:q]); e = vah if side == -1 else val
            seg = (h[q:q + 5] >= e) if side == -1 else (l[q:q + 5] <= e); f = np.nonzero(seg)[0]
            if len(f):
                out.append(dict(i=i, k=q + f[0], side=side, px=float(e), hi=float(h[a:q].max()), lo=float(l[a:q].min()), other=float(val if side == -1 else vah)))
                break
    return out


def score(S, rows, yr, stop, tgt):
    ev = [(r["i"], r["k"], r["side"], r["px"], True) for r in rows]; P = paths(S, ev); res = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        out, opp, lw = [], [], []
        for r, p in zip(rows, P):
            if p[0] is None or not y0 <= yr[r["i"]] <= y1: continue
            sl = (r["hi"] - r["px"] + 2 if r["side"] == -1 else r["px"] - r["lo"] + 2) if stop == "extreme" else float(stop)
            tp = abs(r["px"] - r["other"]) if tgt == "va" else float(tgt)
            if tp < 2 or sl < 2: continue
            out.append(trade(p[0], tp, sl)[0]); opp.append(trade(p[1], tp, sl)[0]); lw.append((sl + COST) / (tp - COST))
        res[per] = (len(out), np.mean(np.array(out) > 0) if out else np.nan, np.mean(out) if out else np.nan, (np.mean(out) + np.mean(opp)) / 2 if out else np.nan, np.median(lw) if lw else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); rows = []
    for mode in ("against", "with"):
        R = setups(S, mode)
        for stop, tgt in itertools.product(("extreme", 15, 25, 40), (5, 10, 15, 20, "va")):
            sc = score(S, R, yr, stop, tgt)
            if sc["is"][0] < 20: continue
            rows.append(dict(mode=mode, var=f"{'against' if mode == 'against' else 'WITH'} the manipulation, stop {stop}, target {tgt}",
                             **{f"{p}_{x}": sc[p][j] for p in ("is", "oos") for j, x in enumerate(("n", "win", "avg", "rnd", "loss"))}))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "manip_grid.csv"), index=False)
    L_ = ["Manipulation -> value area, 04:00-05:30 Israel - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", ""]
    for mode, g in D.groupby("mode"):
        pos = g[g.is_avg > 0]
        L_ += [f"=== {mode} the manipulation: {len(g)} variants, positive on 2023-24 {len(pos)}, of those positive on 2025-26 {(pos.oos_avg > 0).mean() if len(pos) else float('nan'):.0%} (noise = 50%)",
               f"{'variant':52} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rnd 25-26':>9} {'n 25-26':>7}"]
        for _, r in g.sort_values("is_avg", ascending=False).head(8).iterrows():
            L_.append(f"{r['var']:52} {r.is_win:9.1%} {r.oos_win:9.1%} {f'{r.oos_loss:.1f} wins':>9} {r.is_avg:+9.2f} {r.oos_avg:+9.2f} {r.oos_rnd:+9.2f} {int(r.oos_n):7d}")
        L_.append("")
    open(os.path.join(H, "manip_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
