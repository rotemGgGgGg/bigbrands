"""VWAP x 369 candle (user idea, 05.12.2026) - my coding of it, every unclear part turned into variants:
  window   10:00-11:30, either ISRAEL time (= 03:00-04:30 NY) or NEW YORK time; chart 1-min or 5-min
  369      a candle whose time label (HH:MM, chart time = Israel) has digit-sum root 3, 6 or 9 (e.g. 10:08 -> 9)
           CONTROL: the same with candles whose root is NOT 3/6/9 (is '369' special?)
  VWAP     session VWAP (from 18:00 NY, like TradingView's) and its +-1 sigma bands = the 3 lines
  signal   the first 369 candle in the window whose range holds one of the 3 lines
             line in the LOWER wick -> long, UPPER wick -> short ('enter on the wick')
             line in the BODY -> with the candle (body) or against it (fade) - both tried ('enter on the body')
  entry    market at the candle's close, or a limit back at the line within 15 min
  exit     +10/-20, +10/-40, +20/-40, +20/-60, +20/-100  (one loss = 2-5 wins)
Chosen on 2023-24 (best variant per window/chart), judged once on 2025-26, next to the non-369 control and random side.
    python prop\\vwap369.py      (~10-15 min)  -> prop\\vwap369_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
EXITS = ((10, 20), (10, 40), (20, 40), (20, 60), (20, 100))


def root(hh, mm):
    n = sum(int(ch) for ch in f"{hh:02d}{mm:02d}"); return 0 if n == 0 else 1 + (n - 1) % 9


def signals(S, tz, tf, is369, body_mode, entry):
    """-> events (i, k, side, px, lvl_flag)"""
    a, b = (J(3, 0), J(4, 30)) if tz == "IL" else (J(10, 0), J(11, 30)); ev = []
    for i, s in enumerate(S):
        if s["d"].year < 2023: continue
        h, l, c, o, v = s["h"], s["l"], s["c"], s["o"], np.maximum(s["v"], 1)
        tp_ = (h + l + c) / 3; cv = np.cumsum(tp_ * v) / np.cumsum(v); sd = np.sqrt(np.maximum(np.cumsum(v * tp_ ** 2) / np.cumsum(v) - cv ** 2, 0))
        for k0 in range(a - a % tf, b, tf):
            if k0 < a: continue
            k1 = k0 + tf - 1; ny = (k0 + 18 * 60) % 1440; il = (ny + 7 * 60) % 1440; hh, mm = divmod(il, 60)
            if (root(hh, mm) in (3, 6, 9)) != is369: continue
            bh, bl, bo, bc = h[k0:k1 + 1].max(), l[k0:k1 + 1].min(), o[k0], c[k1]; top, bot = max(bo, bc), min(bo, bc)
            lines = [cv[k1], cv[k1] + sd[k1], cv[k1] - sd[k1]]; hit = next((x for x in lines if bl <= x <= bh), None)
            if hit is None: continue
            if hit > top: side = -1                                         # upper wick -> short
            elif hit < bot: side = 1                                        # lower wick -> long
            else:
                d = int(np.sign(bc - bo))
                if d == 0: continue
                side = d if body_mode == "with" else -d
            if entry == "close": ev.append((i, k1, side, float(bc), False))
            else:
                f = [m for m in range(k1 + 1, min(k1 + 16, 1379)) if (l[m] <= hit if side == 1 else h[m] >= hit)]
                if f: ev.append((i, f[0], side, float(hit), True))
            break                                                            # first signal of the window only
    return ev


def score(S, ev, tp, sl, yr):
    P = paths(S, ev); out = {}
    for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
        r = [trade(p[0], tp, sl)[0] for e, p in zip(ev, P) if p[0] is not None and y0 <= yr[e[0]] <= y1]
        o = [trade(p[1], tp, sl)[0] for e, p in zip(ev, P) if p[1] is not None and y0 <= yr[e[0]] <= y1]
        out[per] = (len(r), np.mean(np.array(r) > 0) if r else np.nan, np.mean(r) if r else np.nan, (np.mean(r) + np.mean(o)) / 2 if r else np.nan)
    return out


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); yr = np.array([s["d"].year for s in S]); rows = []
    for tz, tf, bm, en in itertools.product(("IL", "NY"), (1, 5), ("with", "fade"), ("close", "limit")):
        E = {g: signals(S, tz, tf, g, bm, en) for g in (True, False)}
        for tp, sl in EXITS:
            a, c = score(S, E[True], tp, sl, yr), score(S, E[False], tp, sl, yr)
            rows.append(dict(window=f"10:00-11:30 {tz}", tf=tf, body=bm, entry=en, tp=tp, sl=sl, is_n=a["is"][0], is_win=a["is"][1], is_avg=a["is"][2],
                             n=a["oos"][0], win=a["oos"][1], avg=a["oos"][2], rnd=a["oos"][3], ctrl_is=c["is"][2], ctrl=c["oos"][2]))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "vwap369_grid.csv"), index=False)
    L_ = ["VWAP x 369 candle - NQ 2023-26 (chosen on 2023-24, judged on 2025-26; pts per trade after cost)", "",
          f"{'variant':52} {'win 23-24':>9} {'win 25-26':>9} {'1 loss =':>9} {'avg 23-24':>9} {'avg 25-26':>9} {'non-369 25-26':>13} {'rnd 25-26':>9}"]
    for (w, tf), g in D.groupby(["window", "tf"]):
        r = g.sort_values("is_avg", ascending=False).iloc[0]
        L_.append(f"{w + f', {tf}m, body {r.body}, {r.entry}, +{r.tp}/-{r.sl}':52} {r.is_win:9.1%} {r.win:9.1%} {f'{(r.sl + COST) / (r.tp - COST):.1f} wins':>9} "
                  f"{r.is_avg:+9.2f} {r.avg:+9.2f} {r.ctrl:+13.2f} {r.rnd:+9.2f}")
    pos = D[D.is_avg > 0]
    L_ += ["", f"All {len(D)} variants: positive on 2023-24 {len(pos)}, of those positive again on 2025-26: {(pos.avg > 0).mean():.0%} (noise = 50%)",
           f"369 vs non-369 on 2025-26 (all variants): 369 beats its control in {(D.avg > D.ctrl).mean():.0%} of variants (noise = 50%)"]
    open(os.path.join(H, "vwap369_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
