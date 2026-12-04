"""POC touch + two confirming candles (user idea, 06.12.2026).
  profile   fixed-range volume profile 07:00-10:00 Israel (= 00:00-03:00 New York), 1-min bars -> POC
  touch     after 10:00 Israel, the first touch of the POC. Came from ABOVE -> we want a rise: the next two 5-min
            candles must both close UP (no doji: body >= 10% of the range and >= 1 pt) -> LONG at the second close.
            Came from BELOW -> two DOWN closes -> SHORT. Otherwise no trade that day.
  window    the touch until 12:00 Israel (user's example 11:30) - also tried until 14:00
  variants  two closes beyond the POC too; the REVERSED side
  exits     stop under the low of the touch + 2 candles (-2) or fixed 15 / 25 / 40; target +10 / +20 / +30 or 1R / 2R
Chosen on 2023-24, judged once on 2025-26, next to the random side.
    python prop\\poc.py     (~3-5 min)  -> prop\\poc_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
IL = lambda hh, mm: J((hh - 7) % 24, mm)


def poc(h, l, v, rows=100):
    lo, hi = l.min(), h.max(); rh = (hi - lo) / rows
    if rh <= 0: return None
    a = np.clip(((l - lo) / rh).astype(int), 0, rows - 1); b = np.clip(((h - lo) / rh).astype(int), 0, rows - 1)
    per = v / (b - a + 1); prof = np.zeros(rows + 1); np.add.at(prof, a, per); np.add.at(prof, b + 1, -per); prof = np.cumsum(prof)[:rows]
    p = int(np.argmax(prof)); return lo + (p + 0.5) * rh


def setups(S, until, beyond):
    out = []
    for i, s in enumerate(S):
        if s["d"].year < 2023: continue
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], np.maximum(s["v"], 1)
        a, b = IL(7, 0), IL(10, 0); P = poc(h[a:b], l[a:b], v[a:b])
        if P is None or abs(c[b - 1] - P) < 2: continue
        above = c[b - 1] > P; end = IL(*until)
        hit = np.nonzero((l[b:end] <= P) & (h[b:end] >= P))[0]
        if not len(hit): continue
        t = b + hit[0]; q0 = t - (t - b) % 5 + 5                     # the 5-min candle after the touching one
        if q0 + 10 > 1379: continue
        side = 1 if above else -1; ok = True
        for q in (q0, q0 + 5):
            co, cc, rg = o[q], c[q + 4], h[q:q + 5].max() - l[q:q + 5].min()
            if (cc - co) * side < max(1.0, 0.1 * rg): ok = False
            if beyond and (cc - P) * side <= 0: ok = False
        if not ok: continue
        k = q0 + 9; ext = l[t:k + 1].min() if side == 1 else h[t:k + 1].max()
        out.append(dict(i=i, k=k, side=side, px=float(c[k]), risk=float(abs(c[k] - ext) + 2)))
    return out


def score(S, rows, yr, stop, tgt, flip):
    ev = [(r["i"], r["k"], -r["side"] if flip else r["side"], r["px"], False) for r in rows]; P = paths(S, ev); res = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        out, opp, lw = [], [], []
        for r, p in zip(rows, P):
            if p[0] is None or not y0 <= yr[r["i"]] <= y1: continue
            sl = r["risk"] if stop == "structure" else float(stop)
            tp = {"1R": sl, "2R": 2 * sl}.get(tgt, None) or float(tgt)
            if tp < 2 or sl < 2: continue
            out.append(trade(p[0], tp, sl)[0]); opp.append(trade(p[1], tp, sl)[0]); lw.append((sl + COST) / (tp - COST))
        res[per] = (len(out), np.mean(np.array(out) > 0) if out else np.nan, np.mean(out) if out else np.nan, (np.mean(out) + np.mean(opp)) / 2 if out else np.nan, np.median(lw) if lw else np.nan)
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); rows = []
    for until, beyond, flip in itertools.product(((12, 0), (14, 0)), (False, True), (False, True)):
        R = setups(S, until, beyond)
        for stop, tgt in itertools.product(("structure", 15, 25, 40), (10, 20, 30, "1R", "2R")):
            if stop != "structure" and tgt in ("1R", "2R"): continue
            sc = score(S, R, yr, stop, tgt, flip)
            if sc["is"][0] < 20: continue
            rows.append(dict(var=f"{'REVERSED, ' if flip else ''}until {until[0]}:00 IL{', closes beyond POC' if beyond else ''}, stop {stop}, target {tgt}", flip=flip,
                             **{f"{p}_{x}": sc[p][j] for p in ("is", "oos") for j, x in enumerate(("n", "win", "avg", "rnd", "loss"))}))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "poc_grid.csv"), index=False)
    L_ = ["POC touch + two confirming 5-min closes - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", ""]
    for flip, g in D.groupby("flip"):
        pos = g[g.is_avg > 0]
        L_ += [f"=== {'REVERSED' if flip else 'as described'}: {len(g)} variants, positive on 2023-24 {len(pos)}, of those positive on 2025-26 {(pos.oos_avg > 0).mean() if len(pos) else float('nan'):.0%} (noise = 50%)",
               f"{'variant':66} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'rnd 25-26':>9} {'n 25-26':>7}"]
        for _, r in g.sort_values("is_avg", ascending=False).head(8).iterrows():
            L_.append(f"{r['var']:66} {r.is_win:9.1%} {r.oos_win:9.1%} {f'{r.oos_loss:.1f} wins':>9} {r.is_avg:+9.2f} {r.oos_avg:+9.2f} {r.oos_rnd:+9.2f} {int(r.oos_n):7d}")
        L_.append("")
    open(os.path.join(H, "poc_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
