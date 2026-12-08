"""IL 30 - the 30-point 1-min candle rule, only for signals between 15:00 and 17:00 Israel time (08:00-10:00 NY; 09:00-11:00
in the weeks the clocks differ by 6 h). Trade in the candle's direction. Everything below is fixed BEFORE the run.

  BODY   the 1-min candle closes with a body >= 30 pts -> enter at its close
  TOUCH  price reaches the 1-min candle's open +/- 30 -> enter at that level (stop order; in that minute only a close
         beyond the stop counts and the target does not)
  stop    10, 15, 20, 25, 30, 40, 50, 60 pts
  target  5, 10, 15, 20, 30, 40 pts, or none
  trail   off, or STEP: the stop moves 5 pts for every 5 pts in favour
  -> 8 x 7 x 2 = 112 variants per signal type. Out at the stop / target or at 15:55 NY. Cost 0.5 pt. One trade at a time.
  1-min order unknown -> stop before target; the trail moves only after the minute is checked; a gap through the stop fills
  at the open.

JUDGING (as in every round): each variant's 2023-24 and 2025-26 are printed side by side (so you can see them all), but
the formal pick is fixed now: per signal type the highest t on 2023-24 (n >= 50) is judged once on 2025-26 -> avg > 0,
t >= 2, above the 95th pct of 200 random-side twins. Also reported: the share of 2023-24 positives that stay positive on
2025-26 (pure noise gives ~50 %). 2020-22 = information.
    python prop\\il30.py            (~1-3 min) -> prop\\il30_results.txt + prop\\il30_grid.csv
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import body30 as B, trail30 as T
J, FLAT, COST = B.J, B.FLAT, B.COST
PTS = float(os.environ.get("BODY_PTS", 30))                         # BODY_PTS: engine tests only
STOPS, TGTS, TRAILS, STEP = (10, 15, 20, 25, 30, 40, 50, 60), (5, 10, 15, 20, 30, 40, None), (False, True), 5.0
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def signals(S, kind):
    """-> list of dict(di, y, m, side, e, first, path arrays o/h/l/c from the first minute that is fully after entry)"""
    out = []
    for di, s in enumerate(S):
        a, b = T.il_window(s["d"]); o, h, l, c = s["o"], s["h"], s["l"], s["c"]
        for m in range(a, min(b, FLAT)):
            if kind == "BODY":
                bd = c[m] - o[m]
                if abs(bd) < PTS: continue
                side = 1 if bd > 0 else -1; e = c[m]; gate = None
            else:
                up, dn = h[m] - o[m] >= PTS, o[m] - l[m] >= PTS
                if up == dn: continue
                side = 1 if up else -1; e = o[m] + side * PTS; gate = c[m]             # entry minute: its close only
            out.append(dict(di=di, y=s["d"].year, m=m, side=side, e=e, gate=gate,
                            o=o[m + 1:FLAT + 1], h=h[m + 1:FLAT + 1], l=l[m + 1:FLAT + 1], c=c[m + 1:FLAT + 1]))
    return out


def trade(g, side, stop, tgt, trail):
    """-> (pts before cost, exit minute) - vectorised over the path"""
    e = g["e"]; m0 = g["m"] + 1
    if g["gate"] is not None and (g["gate"] - (e - side * stop)) * side <= 0: return -stop, g["m"]
    o, h, l, c = g["o"], g["h"], g["l"], g["c"]
    if not len(c): return (g["gate"] - e) * side if g["gate"] is not None else 0.0, g["m"]
    fav = (h - e) if side == 1 else (e - l); adv = (e - l) if side == 1 else (h - e)
    if trail:
        best = np.concatenate(([0.0], np.maximum.accumulate(np.maximum(fav, 0))[:-1]))   # best move BEFORE this minute
        dist = stop - STEP * np.floor(best / STEP)                                       # stop distance from entry (can go < 0 = locked profit)
    else:
        dist = np.full(len(c), float(stop))
    hit_s = adv >= dist; hit_t = fav >= tgt if tgt else np.zeros(len(c), bool)
    js = np.argmax(hit_s) if hit_s.any() else 10 ** 6; jt = np.argmax(hit_t) if hit_t.any() else 10 ** 6
    if js == jt == 10 ** 6: return (c[-1] - e) * side, m0 + len(c) - 1
    if js <= jt:
        lvl = e - side * dist[js]; fill = min(lvl, o[js]) if side == 1 else max(lvl, o[js])
        return (fill - e) * side, m0 + js
    return float(tgt), m0 + jt


def book(sig, years, stop, tgt, trail, rng=None):
    rows, busy = [], (-1, -1)
    for g in sig:
        if not years[0] <= g["y"] <= years[1] or (g["di"], g["m"]) <= busy: continue
        sd = g["side"] if rng is None else (1 if rng.random() < 0.5 else -1)
        p, x = trade(g, sd, stop, tgt, trail); rows.append((g["y"], p - COST)); busy = (g["di"], x)
    return np.array(rows, float).reshape(-1, 2)


if __name__ == "__main__":
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ"); S = [s for s in dfr_zones.load() if s["d"].year >= 2020]
    say(f"IL 30 on NQ: signals 15:00-17:00 Israel time, {PTS:.0f}-pt 1-min candle, trade its direction, cost {COST}\n")
    rows = []
    for kind in ("BODY", "TOUCH"):
        sig = signals(S, kind); say(f"===== {kind}: {len(sig)} signals 2020-26 ({sum(g['y'] in (2023, 2024) for g in sig)} in 2023-24, {sum(g['y'] >= 2025 for g in sig)} in 2025-26)")
        for st, tg, tr in itertools.product(STOPS, TGTS, TRAILS):
            a, b = B.stats(book(sig, (2023, 2024), st, tg, tr)), B.stats(book(sig, (2025, 2026), st, tg, tr))
            rows.append(dict(kind=kind, stop=st, target=tg or "none", trail="step5" if tr else "off",
                             n_a=a["n"], win_a=a["win"], avg_a=a["avg"], t_a=a["t"], n_b=b["n"], win_b=b["win"], avg_b=b["avg"], t_b=b["t"]))
        G = pd.DataFrame([r for r in rows if r["kind"] == kind])
        say("  stop target trail  |  2023-24: win    avg     t  |  2025-26: win    avg     t")
        for _, r in G.iterrows():
            say(f"  {r.stop:4d} {str(r.target):>6} {r.trail:>5}  |  {r.win_a:5.1f}% {r.avg_a:+6.2f} {r.t_a:+5.2f}  |  {r.win_b:5.1f}% {r.avg_b:+6.2f} {r.t_b:+5.2f}")
        pos = G[G.avg_a > 0]; keep = 100 * (pos.avg_b > 0).mean() if len(pos) else float("nan")
        say(f"\n  {len(pos)} of {len(G)} variants positive on 2023-24; of those {keep:.0f} % stay positive on 2025-26 (noise ~50 %)")
        ok = G[G.n_a >= 50]
        if not len(ok): say("  fewer than 50 trades on 2023-24 in every variant -> nothing to judge\n"); continue
        r = ok.sort_values("t_a", ascending=False).iloc[0]; st, tg, tr = int(r.stop), (None if r.target == "none" else int(r.target)), r.trail == "step5"
        Bk = book(sig, (2025, 2026), st, tg, tr); sb = B.stats(Bk); rng = np.random.default_rng(5)
        tw = np.array([B.stats(book(sig, (2025, 2026), st, tg, tr, rng))["avg"] for _ in range(200)]); p95 = np.nanpercentile(tw, 95)
        gate = sb["n"] >= 50 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95
        say(f"  CHOSEN on 2023-24 (highest t): stop {st}, target {tg or 'none'}, trail {r.trail}")
        say(f"    2023-24: {B.fmt(B.stats(book(sig, (2023, 2024), st, tg, tr)))}")
        say(f"    2025-26 JUDGE: {B.fmt(sb)}")
        if len(Bk) > 1: say(f"      {B.detail(Bk)}")
        say(f"      random-side twins: median {np.nanmedian(tw):+.2f}, 95th pct {p95:+.2f}")
        say(f"      GATE: avg>0 {sb['avg'] > 0} | t>=2 {sb['t'] >= 2} | beats twins {sb['avg'] > p95}  ->  {'PASS' if gate else 'FAIL'}")
        say(f"    2020-22 (info): {B.fmt(B.stats(book(sig, (2020, 2022), st, tg, tr)))}\n")
    pd.DataFrame(rows).to_csv(os.path.join(H, "il30_grid.csv"), index=False)
    open(os.path.join(H, "il30_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
