"""Breakout lab - what we learned from Eliav's BOT NQ, plus new ingredients, scored for the prop goal.
Base event: a 2-min bar breaks the prior 30-min high (long) / low (short), fresh (the bar before did not), 09:30-12:30 NY
(+ his early window 05:45-07:10). Ingredients (each on / off, and every pair):
  trend    1H last MSS + session + week all point the trade's way (his fingerprint)
  squeeze  the 30-min range being broken is narrow: < 60% of the median 30-min range of the last 5 days at that hour
  volume   the break bar's volume > 2x the average 2-min volume of the prior 30 min
  es       ES breaks its own prior 30-min level the same way within 2 min (ES confirmed 11/11 of his breaks)
  first    the first fresh break of that window today
  clean    the break bar closes in its outer third (no long wick back inside)
Exits (his trades hit +10..+20 within ~1 minute, so the time stop is part of the idea):
  scalp10  +10 / -20, out at market after 3 min        scalp15  +15 / -30, out after 5 min
  run20    +20 / -40, out after 15 min                  retest   limit back at the broken level within 10 min, +15 / -30
Chosen on 2023-24 (n >= 60), judged once on 2025-26 next to the same minutes with a random side.
    python prop\\brk_lab.py     (~10-20 min; loads NQ and ES)  -> prop\\brk_lab_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "botnq")); sys.path.insert(0, H)
from fp_hist import bias_1h
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
WINS = ((J(5, 45), J(7, 10)), (J(9, 30), J(12, 30))); COST = 0.5; Y0 = 2023
ING = ["trend", "squeeze", "volume", "es", "first", "clean"]
EXITS = {"scalp10": (10, 20, 3, False), "scalp15": (15, 30, 5, False), "run20": (20, 40, 15, False), "retest": (15, 30, 30, True)}


def es_breaks(SE, dates):
    """ES: per session date -> boolean arrays (up break, down break) of the prior 30-min range, per minute."""
    out = {}
    for s in SE:
        d = s["d"].normalize()
        if d not in dates: continue
        h, l = s["h"], s["l"]; up = np.zeros(1380, bool); dn = np.zeros(1380, bool)
        rh = pd.Series(h).rolling(30).max().shift(1).values; rl = pd.Series(l).rolling(30).min().shift(1).values
        up[30:] = h[30:] > rh[30:]; dn[30:] = l[30:] < rl[30:]; out[d] = (up, dn)
    return out


def exit_(s, k, side, lvl, tp, sl, tmax, retest):
    """-> pts after cost, or None (retest not filled). Entry at the close of minute k (or a limit at lvl)."""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k]; m0 = k + 1
    if retest:
        f = [m for m in range(k + 1, min(k + 11, 1379)) if (l[m] <= lvl if side == 1 else h[m] >= lvl)]
        if not f: return None
        e = lvl; m0 = f[0]
        adv0 = (e - l[m0]) if side == 1 else (h[m0] - e)
        if adv0 >= sl: return -sl - COST
        m0 += 1
    for m in range(m0, min(m0 + tmax, 1379)):
        adv = (e - l[m]) if side == 1 else (h[m] - e); fav = (h[m] - e) if side == 1 else (e - l[m])
        if adv >= sl: return -sl - COST
        if fav >= tp: return tp - COST
    m = min(m0 + tmax, 1379) - 1; return (c[m] - e) * side - COST


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); B = bias_1h(S); dates = {s["d"].normalize() for s in S if s["d"].year >= Y0}
    dfr_zones.SYMBOL = "ES"; ESB = es_breaks(dfr_zones.load(), dates); dfr_zones.SYMBOL = "NQ"
    rows = []
    for i in range(5, len(S)):
        s = S[i]
        if s["d"].year < Y0: continue
        h, l, c, o, v = s["h"], s["l"], s["c"], s["o"], s["v"]; so = o[0]; c5 = S[i - 5]["c"][-1]; eb = ESB.get(s["d"].normalize())
        for wa, wb in WINS:
            prev = {1: False, -1: False}; nfresh = 0
            for k in range(wa + 1 if (wa + 1) % 2 else wa + 2, wb, 2):
                bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k]); rh, rl = h[k - 31:k - 1].max(), l[k - 31:k - 1].min()
                for sd in (1, -1):
                    br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                    if not fr: continue
                    nfresh += 1; lvl = rh if sd == 1 else rl; rng = rh - rl
                    past = [S[i - q]["h"][k - 31:k - 1].max() - S[i - q]["l"][k - 31:k - 1].min() for q in range(1, 6)]
                    vol30 = v[k - 31:k - 1].sum() / 15
                    q = (c[k] - bl) / max(bh - bl, 0.25)
                    f = dict(trend=B[i, (k + 1) // 60 - 1] == sd and np.sign(c[k] - so) == sd and np.sign(c[k] - c5) == sd,
                             squeeze=rng < 0.6 * np.median(past), volume=(v[k - 1] + v[k]) > 2 * max(vol30, 1),
                             es=bool(eb is not None and (eb[0] if sd == 1 else eb[1])[max(k - 2, 0):k + 3].any()), first=nfresh == 1,
                             clean=(q >= 2 / 3) if sd == 1 else (q <= 1 / 3))
                    rec = dict(y=s["d"].year, **f)
                    for name, (tp, sl, tm, rt) in EXITS.items():
                        rec[name] = exit_(s, k, sd, lvl, tp, sl, tm, rt); rec[name + "_o"] = exit_(s, k, -sd, lvl, tp, sl, tm, rt)
                    rows.append(rec)
    D = pd.DataFrame(rows); out = []
    for ex in EXITS:
        for combo in [()] + [(a,) for a in ING] + list(itertools.combinations(ING, 2)) + list(itertools.combinations(ING, 3)):
            m = np.ones(len(D), bool)
            for a in combo: m &= D[a].values
            for per, pm in (("IS", D.y <= 2024), ("OOS", D.y >= 2025)):
                x = D[m & pm.values]; r = x[ex].dropna(); ro = x[ex + "_o"].dropna()
                if len(r) < 30: continue
                out.append(dict(exit=ex, combo="+".join(combo) or "all breaks", part=per, n=len(r), win=(r > 0).mean(), avg=r.mean(),
                                t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), rand_avg=(r.mean() + ro.mean()) / 2, rand_win=((r > 0).mean() + (ro > 0).mean()) / 2))
    R = pd.DataFrame(out); R.to_csv(os.path.join(H, "brk_lab_grid.csv"), index=False)
    I = R[(R.part == "IS") & (R.n >= 60)].sort_values("avg", ascending=False); O = R[R.part == "OOS"].set_index(["exit", "combo"])
    L_ = [f"Breakout lab - NQ 2023-26, {len(D)} fresh 2-min breaks, chosen on 2023-24, judged on 2025-26 (pts per trade after cost)", "",
          f"{'exit':8} {'ingredients':24} {'23-24 n':>7} {'avg':>6} | {'25-26 n':>7} {'win':>6} {'avg':>6} {'t':>5} {'random avg':>10}  1 loss = wins"]
    for _, r in I.head(15).iterrows():
        o = O.loc[(r.exit, r.combo)] if (r.exit, r.combo) in O.index else None; tp, sl = EXITS[r.exit][:2]
        L_.append(f"{r.exit:8} {r.combo:24} {r.n:7d} {r.avg:+6.2f} | " + (f"{int(o.n):7d} {o.win:6.1%} {o.avg:+6.2f} {o.t:+5.2f} {o.rand_avg:+10.2f}" if o is not None else "   (too few on 2025-26)")
                  + f"  {(sl + COST) / (tp - COST):.1f}")
    pos = I.head(15)
    L_ += ["", f"Of the top 15 on 2023-24, positive on 2025-26: {sum(1 for _, r in pos.iterrows() if (r.exit, r.combo) in O.index and O.loc[(r.exit, r.combo)].avg > 0)}/15",
           f"All {len(I)} combos with n >= 60 on 2023-24: share positive on 2025-26 among those positive on 2023-24: "
           f"{np.mean([O.loc[(r.exit, r.combo)].avg > 0 for _, r in I[I.avg > 0].iterrows() if (r.exit, r.combo) in O.index]):.0%} (50% = noise)"]
    open(os.path.join(H, "brk_lab_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
