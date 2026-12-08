"""ELIAV x CONTEXT - his entry (decoded in botnq/GROUND_TRUTH.md) + the day's context. Fixed BEFORE the run.
Base: a fresh 2-min break of the prior 30-min high (long) / low (short), in his windows 05:45-07:10 and 09:30-12:30 NY,
entered at the break bar's close. His exit shape: +15, stop 55, out at market after 10 min (EXIT; stops < 40 are not
judged on 1-min bars - round 49). Also shown: +10 / 55 / 5 min and +20 / 55 / 15 min.
CONTEXT FILTERS (all known at the break bar's close; each on its own, value chosen on 2023-24):
  bias1h    last 1H MSS points the trade's way (his fingerprint, 10/11)
  daywk     price above (long) / below (short) today's 18:00 open AND the close 5 sessions ago
  vwapside  price on the trade's side of the session (ETH) VWAP           vwapslope  VWAP rose / fell over the last 30 min
  ibout     after 10:30: price beyond the 09:30-10:30 range the trade's way (a trend day); before 10:30 -> no value
  odrive    after 10:00: the 09:30-10:00 move points the trade's way
  rdm       after 09:45: the trade agrees with today's RDM signal (our proven leg; no RDM signal today -> 'none')
  nb        after 10:00: price beyond the noise band AND VWAP the trade's way (our second proven leg)
  gap       today's 09:30 open vs yesterday's close points the trade's way   expand  today's range so far > 60 % of the 10-day average
  eslead    NQ moved more than ES since 18:00 the trade's way (NQ leads)     second  2nd+ fresh break of the window today
  window    early (05:45-07:10) / NY (09:30-12:30)                           side    long / short
Judge per filter: 2025-26 vs the base and vs 200 random subsets of the same size (95th pct); 2020-22 = second judge.
COMBO: filters chosen on 2023-24, stacked by 2023-24 gain while >= 150 trades remain on 2023-24 -> judged once on
2025-26 and 2020-22, next to random-side twins (same minutes, coin-flip side).
    python prop\\eliav_ctx.py     (~10-20 min; NQ + ES) -> prop\\eliav_ctx_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "botnq"))
sys.path.insert(0, os.path.join(H, "..", "lab")); sys.path.insert(0, H)
from fp_hist import bias_1h
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
WINS = ((J(5, 45), J(7, 10)), (J(9, 30), J(12, 30))); COST = 0.5
EXITS = {"e15": (15, 55, 10), "e10": (10, 55, 5), "e20": (20, 55, 15)}; MAIN = "e15"
R930, IB, OD, RDMT = J(9, 30), J(10, 30), J(10, 0), J(9, 45)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def exit_(s, k, side, tp, sl, tmax):
    h, l, c = s["h"], s["l"], s["c"]; e = c[k]
    for m in range(k + 1, min(k + 1 + tmax, 1380)):
        if ((e - l[m]) if side == 1 else (h[m] - e)) >= sl: return -sl - COST
        if ((h[m] - e) if side == 1 else (e - l[m])) >= tp: return tp - COST
    return (c[min(k + tmax, 1379)] - e) * side - COST


def events(S, SE):
    import algo_build as AB, noise_improve as NI, portfolio as PF
    B = bias_1h(S); byd = {s["d"]: s for s in SE}
    rdm = {S[i]["d"]: d for i, d in AB.signals(S)}
    NB = {d["d"]: d for d in NI.prep(S)}; kk = PF.NB_FINAL["k"]
    adr = np.array([s["h"].max() - s["l"].min() for s in S]); rows = []
    for i in range(10, len(S)):
        s = S[i]
        if s["d"].year < 2020: continue
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]; so = o[0]; c5 = S[i - 5]["c"][-1]; pc = S[i - 1]["c"][-1]
        tp = (h + l + c) / 3; vv = np.where(v > 0, v, 1.0); vw = np.cumsum(tp * vv) / np.cumsum(vv)
        hi_so_far = np.maximum.accumulate(h); lo_so_far = np.minimum.accumulate(l); a10 = adr[i - 10:i].mean()
        e = byd.get(s["d"]); nb = NB.get(s["d"])
        if nb is not None: nup = nb["ub"] * (1 + kk * nb["sig"]); nlo = nb["lb_"] * (1 - kk * nb["sig"])
        for wi, (wa, wb) in enumerate(WINS):
            prev = {1: False, -1: False}; nfresh = 0
            for k in range(wa + 1 if (wa + 1) % 2 else wa + 2, wb, 2):
                bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k]); rh, rl = h[k - 31:k - 1].max(), l[k - 31:k - 1].min()
                for sd in (1, -1):
                    br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                    if not fr: continue
                    nfresh += 1; f = dict(year=s["d"].year)
                    f["bias1h"] = bool(B[i, (k + 1) // 60 - 1] == sd)
                    f["daywk"] = bool(np.sign(c[k] - so) == sd and np.sign(c[k] - c5) == sd)
                    f["vwapside"] = bool((c[k] - vw[k]) * sd > 0); f["vwapslope"] = bool((vw[k] - vw[k - 30]) * sd > 0)
                    f["ibout"] = (bool((c[k] - h[R930:IB].max()) > 0) if sd == 1 else bool((c[k] - l[R930:IB].min()) < 0)) if k >= IB else None
                    f["odrive"] = bool(np.sign(c[OD - 1] - o[R930]) == sd) if k >= OD else None
                    f["rdm"] = (("agree" if rdm[s["d"]] == sd else "against") if s["d"] in rdm else "none") if k >= RDMT else None
                    if nb is not None and k >= OD:
                        t = k - R930; f["nb"] = bool((c[k] > nup[t] and c[k] > nb["vw"][t]) if sd == 1 else (c[k] < nlo[t] and c[k] < nb["vw"][t]))
                    else: f["nb"] = None
                    f["gap"] = bool(np.sign(o[R930] - pc) == sd) if k >= R930 else None
                    f["expand"] = bool(hi_so_far[k] - lo_so_far[k] > 0.6 * a10)
                    f["eslead"] = bool(((c[k] / so - 1) - (e["c"][k] / e["o"][0] - 1)) * sd > 0) if e is not None else None
                    f["second"] = nfresh >= 2; f["window"] = "early" if wi == 0 else "NY"; f["side"] = "long" if sd == 1 else "short"
                    for name, (a, b, t_) in EXITS.items(): f[name] = exit_(s, k, sd, a, b, t_); f[name + "_o"] = exit_(s, k, -sd, a, b, t_)
                    rows.append(f)
    return pd.DataFrame(rows)


def st(r):
    r = np.asarray(r, float)
    if len(r) < 2: return dict(n=len(r), win=np.nan, avg=np.nan, t=np.nan)
    sd = r.std(ddof=1); return dict(n=len(r), win=100 * np.mean(r > 0), avg=r.mean(), t=r.mean() / sd * np.sqrt(len(r)) if sd > 0 else np.nan)


def fm(x): return f"n {x['n']:5d} win {x['win']:5.1f}% avg {x['avg']:+5.2f} (MNQ ${2 * x['avg']:+5.2f}) t {x['t']:+5.2f}" if x["n"] > 1 else f"n {x['n']}"


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); dfr_zones.SYMBOL = "NQ"
    D = events(S, SE); A, Bp, C = (D.year >= 2023) & (D.year <= 2024), D.year >= 2025, D.year <= 2022
    say(f"ELIAV x CONTEXT: {len(D)} fresh 2-min breaks 2020-26 in his windows (pts per trade after 0.5 cost)\n")
    for ex in EXITS:
        say(f"BASE {ex} (+{EXITS[ex][0]} / -{EXITS[ex][1]}, {EXITS[ex][2]} min): 23-24 {fm(st(D[ex][A]))} | 25-26 avg {D[ex][Bp].mean():+.2f} | 20-22 avg {D[ex][C].mean():+.2f} | random side 25-26 {((D[ex][Bp] + D[ex + '_o'][Bp]) / 2).mean():+.2f}")
    r = D[MAIN].values; rng = np.random.default_rng(13); chosen = {}; keep = []
    say(f"\n== FILTERS on {MAIN} (value chosen on 2023-24; judged on 2025-26 vs base + 200 random subsets; 2020-22 second judge)")
    feats = [c for c in D.columns if c not in ("year",) and not c.startswith("e1") and not c.startswith("e2")]
    for fe in feats:
        col = np.array([str(x) for x in D[fe].values]); best = None
        for val in sorted(set(col) - {"None", "nan"}):
            m = (col == val) & A
            if m.sum() >= 150 and (best is None or r[m].mean() > best[1]): best = (val, r[m].mean())
        if best is None or best[1] <= r[A].mean(): say(f"  {fe:9} no value beats the base on 2023-24"); continue
        val = best[0]; m = col == val; chosen[fe] = (val, best[1] - r[A].mean())
        b = r[m & Bp]; base_b = r[Bp]; n = len(b)
        rs = [rng.choice(base_b, n, replace=False).mean() for _ in range(200)] if 1 < n < len(base_b) else [np.nan]
        p95 = np.nanpercentile(rs, 95); ok = n >= 30 and b.mean() > p95; keep.append(b.mean() > base_b.mean() if n else False)
        c22 = r[m & C]
        say(f"  {fe:9} = {val:7} | 23-24 {fm(st(r[m & A]))}")
        say(f"  {'':9}           | 25-26 {fm(st(b))} | base {base_b.mean():+.2f}, random subsets 95th {p95:+.2f} -> {'PASS' if ok else 'fail'}")
        say(f"  {'':9}           | 20-22 {fm(st(c22))} | base {r[C].mean():+.2f} -> {'better' if len(c22) > 1 and c22.mean() > r[C].mean() else 'not better'}")
    if keep: say(f"  -> {sum(keep)} of {len(keep)} filters chosen on 2023-24 also beat the base on 2025-26 (noise ~50 %)")
    m = np.ones(len(D), bool); used = []
    for fe, (val, g) in sorted(chosen.items(), key=lambda z: -z[1][1]):
        mm = m & (np.array([str(x) for x in D[fe].values]) == val)
        if (mm & A).sum() < 150: continue
        m = mm; used.append(f"{fe}={val}")
    say(f"\n== COMBO (stacked by 2023-24 gain while >= 150 trades remain): {used or 'none'}")
    for ex in EXITS:
        for p, pm in (("23-24", A), ("25-26", Bp), ("20-22", C)):
            x = D[ex][m & pm]; xo = D[ex + "_o"][m & pm]
            say(f"  {ex} {p}: {fm(st(x))} | random side {((x + xo) / 2).mean():+.2f} | trades per year {len(x) / {'23-24': 2, '25-26': 1.9, '20-22': 3}[p]:.0f}")
    open(os.path.join(H, "eliav_ctx_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
