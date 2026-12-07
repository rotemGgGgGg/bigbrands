"""THE ALGO v2 - last backtest checks before paper trading (round 43). Book = NB-NQ + RDM-NQ (portfolio.py), risk parity,
10% a year volatility. Pass/fail FIXED HERE before the run (base Sharpe 2011-26 = 1.19):
  C1 WALK-FORWARD   every year from 2012, each leg's settings are re-chosen using ONLY the years before it
                    (noise band: width 1 / 1.25 / 1.5 x trailing max / VWAP / band x confirm yes / no; RDM stop 0.5 / 1 /
                    1.5 / 2 %) and traded on the next year.                                     PASS = Sharpe >= 0.8
  C2 COSTS          noise band 0.5 -> 1.0 / 1.5 pts, RDM 1.0 -> 2.0 / 3.0 pts.                    PASS = at 2x Sharpe >= 0.8
  C3 LATE BY 1 MIN  every entry and exit one minute later (noise band: the open after next; RDM: the 09:45 close).
                                                                                                 PASS = Sharpe >= 0.8
  C4 LUCK           block bootstrap (20-day blocks, 2,000 x) 5th pct of the 2011-26 Sharpe > 0.3, and Sharpe without its
                    best year >= 0.8.
Writes lab/algo2.json for the Edge Lab / Lovable page: daily results in R (1R = the book's planned daily volatility,
10% / sqrt(252) = 0.63% of the account), per year / month, Monte Carlo in R, legs, checks.
    python prop\\algo_checks.py     (~20-40 min)  -> prop\\algo_checks_results.txt + lab\\algo2.json
"""
import os, sys, json, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import avp_engine2 as E2
import noise_improve as NI
import portfolio as PF
J, O930, FLAT = NI.J, NI.O930, NI.FLAT
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
RUNIT = PF.TARGET / np.sqrt(252)                                       # 1R = planned daily vol of the book


def nb_day(d, p, cost, lag=1):
    """noise_improve.day with an execution lag (1 = the next minute's open, as the paper)"""
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + p["k"] * d["sig"]); lo = d["lb_"] * (1 - p["k"] * d["sig"])
    pos = 0; e = 0.0; tot = 0.0
    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1; px, nxt = c[t], o[t + lag]
        if pos:
            stp = {"max": max(up[t], vw[t]), "vwap": vw[t], "band": up[t]}[p["trail"]] if pos == 1 else \
                  {"max": min(lo[t], vw[t]), "vwap": vw[t], "band": lo[t]}[p["trail"]]
            if (px < stp) if pos == 1 else (px > stp): tot += (nxt - e) * pos - cost; pos = 0
        if pos == 0:
            sd = 1 if px > up[t] else -1 if px < lo[t] else 0
            if sd and p["confirm"] and ((px <= vw[t]) if sd == 1 else (px >= vw[t])): sd = 0
            if sd: pos, e = sd, nxt
    if pos: tot += (c[FLAT - O930 - 2 + lag] - e) * pos - cost
    return tot / o[0]


def nb_series(D, p, cost=0.5, lag=1):
    return pd.Series([nb_day(d, p, cost, lag) for d in D], index=pd.DatetimeIndex([pd.Timestamp(d["d"].date()) for d in D]))


def rdm_series(S, stop=0.01, cost=1.0, ent=944):
    import algo_build as AB
    r = pd.Series(0.0, index=pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S]))
    for i, d in AB.signals(S):
        s = S[i]; e = float(s["c"][ent]); st = e * (1 - d * stop)
        lo, hi = s["l"][ent + 1:AB.EOD + 1], s["h"][ent + 1:AB.EOD + 1]
        hit = np.flatnonzero(lo <= st) if d > 0 else np.flatnonzero(hi >= st)
        x = st - d * AB.TICK if len(hit) else float(s["c"][AB.EOD + (ent - 944)])
        r[pd.Timestamp(s["d"].date())] += (d * (x - e) - cost) / e
    return r


def book(nb, rdm):
    L = pd.DataFrame({"NB-NQ": nb, "RDM-NQ": rdm}).sort_index(); L = L[(L.index.year >= 2011) & L["NB-NQ"].notna()].fillna(0.0)
    return PF.combine(L, ["NB-NQ", "RDM-NQ"])


def sh(r): return r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252)


def per(r): return " | ".join(f"{a}-{str(b)[2:]} {sh(r[(r.index.year >= a) & (r.index.year <= b)]):+.2f}" for a, b in ((2011, 2022), (2023, 2024), (2025, 2026), (2011, 2026)))


if __name__ == "__main__":
    S = E2.load("NQ"); D = NI.prep(S); FIN = PF.NB_FINAL
    nb0 = nb_series(D, FIN); rd0 = rdm_series(S)
    ref_nb = PF.nb_leg(S, "NQ"); ref_rd = PF.rdm_leg(S, "NQ")
    ok0 = np.allclose(nb0.values, ref_nb.values, atol=1e-12) and np.allclose(rd0.reindex(ref_rd.index).values, ref_rd.values, atol=1e-12)
    base = book(nb0, rd0)
    say(f"THE ALGO v2 checks - NQ {D[0]['d']:%Y-%m-%d} .. {D[-1]['d']:%Y-%m-%d}. Sharpe of the book (10% vol).")
    say(f"P0 this file reproduces portfolio.py legs: {'OK' if ok0 else 'MISMATCH - results below not trustworthy'}")
    say(f"BASE            {per(base)}")

    say("\n## C1 walk-forward (settings re-chosen each year from the years before it only)")
    grid = list(itertools.product((1.0, 1.25, 1.5), ("max", "vwap", "band"), (False, True)))
    NBV = {g: nb_series(D, dict(NI.BASE, k=g[0], trail=g[1], confirm=g[2])) for g in grid}
    RDV = {st: rdm_series(S, stop=st) for st in (0.005, 0.01, 0.015, 0.02)}
    nbw, rdw, picks = [], [], []
    for y in range(2012, max(nb0.index.year) + 1):
        g = max(grid, key=lambda g: sh(NBV[g][NBV[g].index.year < y])); st = max(RDV, key=lambda k: sh(RDV[k][RDV[k].index.year < y]))
        nbw.append(NBV[g][NBV[g].index.year == y]); rdw.append(RDV[st][RDV[st].index.year == y]); picks.append((y, g, st))
    wf = book(pd.concat(nbw), pd.concat(rdw))
    for y, g, st in picks: say(f"   {y}: noise band width {g[0]}, trail {g[1]}, confirm {g[2]} | RDM stop {st:.1%}")
    c1 = sh(wf); say(f"WALK-FORWARD    {per(wf)}  -> C1 {'PASS' if c1 >= 0.8 else 'FAIL'} ({c1:+.2f})")

    say("\n## C2 costs")
    c2 = None
    for f in (1, 2, 3):
        b = book(nb_series(D, FIN, cost=0.5 * f), rdm_series(S, cost=1.0 * f)); say(f"costs x{f} (NB {0.5 * f} / RDM {1.0 * f} pts)  {per(b)}")
        if f == 2: c2 = sh(b)
    say(f"-> C2 {'PASS' if c2 >= 0.8 else 'FAIL'} ({c2:+.2f} at 2x)")

    say("\n## C3 one minute late")
    late = book(nb_series(D, FIN, lag=2), rdm_series(S, ent=945)); c3 = sh(late)
    say(f"LATE 1 MIN       {per(late)}  -> C3 {'PASS' if c3 >= 0.8 else 'FAIL'} ({c3:+.2f})")

    say("\n## C4 luck")
    r = base.values; rng = np.random.default_rng(11); bs = []
    for _ in range(2000):
        x = np.concatenate([r[s:s + 20] for s in rng.integers(0, len(r) - 20, len(r) // 20)]); bs.append(sh(pd.Series(x)))
    p5 = float(np.percentile(bs, 5)); yrs = base.groupby(base.index.year).sum(); best = int(yrs.idxmax())
    nobest = sh(base[base.index.year != best])
    c4 = p5 > 0.3 and nobest >= 0.8
    say(f"bootstrap Sharpe 5th pct {p5:+.2f} (needs > 0.3) | without best year {best}: {nobest:+.2f} (needs >= 0.8) -> C4 {'PASS' if c4 else 'FAIL'}")

    V = dict(C1=bool(c1 >= 0.8), C2=bool(c2 >= 0.8), C3=bool(c3 >= 0.8), C4=bool(c4))
    say("\n######## VERDICT (criteria fixed before the run)")
    for k, v in V.items(): say(f"{k} {'PASS' if v else 'FAIL'}")
    say("ALL PASS -> paper trade The Algo v2." if all(V.values()) and ok0 else "NOT ALL PASS -> read the failing check before paper trading.")

    # ---- data for the page (R units) ----
    R = base / RUNIT; legs_r = {}
    L = pd.DataFrame({"NB-NQ": nb0, "RDM-NQ": rd0}).sort_index(); L = L[(L.index.year >= 2011) & L["NB-NQ"].notna()].fillna(0.0)
    for n in L: legs_r[n] = PF.combine(L, [n]) / RUNIT
    yrs = []
    for y, g in R.groupby(R.index.year):
        eq = g.cumsum(); yrs.append(dict(year=int(y), R=round(float(g.sum()), 1), sharpe=round(sh(g), 2), maxdd=round(float((eq - eq.cummax().clip(lower=0)).min()), 1),
                                        days=int(len(g)), nb=round(float(legs_r["NB-NQ"].reindex(g.index).sum()), 1), rdm=round(float(legs_r["RDM-NQ"].reindex(g.index).sum()), 1)))
    mon = R.groupby([R.index.year, R.index.month]).sum()
    rr = R[R.index.year >= 2023].values; rng = np.random.default_rng(5); ends, dds = [], []
    for _ in range(5000):
        x = np.concatenate([rr[s:s + 20] for s in rng.integers(0, len(rr) - 20, 13)])[:252]; eq = np.cumsum(x)
        ends.append(eq[-1]); dds.append((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    rl = R[R.index.year <= 2022].values; ends2 = []
    if len(rl) < 60: rl = rr                                       # (test data without old years)
    for _ in range(5000):
        x = np.concatenate([rl[s:s + 20] for s in rng.integers(0, len(rl) - 20, 13)])[:252]; ends2.append(x.sum())
    q = lambda a, p: round(float(np.percentile(a, p)), 1)
    eqall = R.cumsum(); ddall = eqall - eqall.cummax().clip(lower=0)
    out = dict(name="The Algo v2", generated=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
               r_unit=dict(definition="1R = the book's planned daily volatility = 10%/sqrt(252) = 0.63% of the account", pct_of_account=round(RUNIT * 100, 3)),
               legs=[dict(id="NB-NQ", name="Noise Band (NQ)", rule="Zarattini noise area: 14-day average move from the open by minute; checks at 10:00, 10:30 .. 15:30; enter beyond the band AND VWAP; exit back inside the band; flat 15:55.", cost_pts=0.5),
                     dict(id="RDM-NQ", name="RDM (NQ)", rule="09:45: 09:44 close vs 09:00 open disagrees with yesterday's RTH candle -> trade today's direction at the 09:44 close; 1% stop; flat 15:45.", cost_pts=1.0)],
               weights="risk parity: each leg sized by 1 / its previous 60-day volatility; book scaled to 10% a year with its previous 60-day volatility",
               stats=dict(total_R=round(float(R.sum()), 1), per_year_R=round(float(R.mean() * 252), 1), sharpe=round(sh(R), 2), maxdd_R=round(float(ddall.min()), 1),
                          years_up=int(sum(1 for y in yrs if y["R"] > 0)), years=len(yrs), days_up_pct=round(float((R > 0).mean() * 100), 1),
                          corr_legs=round(float(L.corr().iloc[0, 1]), 2)),
               periods={k: round(sh(R[(R.index.year >= a) & (R.index.year <= b)]), 2) for k, a, b in (("2011-22", 2011, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026))},
               years=yrs, months=[dict(y=int(y), m=int(m), R=round(float(v), 1)) for (y, m), v in mon.items()],
               mc=dict(basis="5,000 one-year paths from 20-day blocks", recent=dict(days="2023-26", median=q(ends, 50), p5=q(ends, 5), p95=q(ends, 95), losing_pct=round(float(np.mean(np.array(ends) < 0) * 100), 1), dd_median=q(dds, 50), dd_p5=q(dds, 5)),
                       longrun=dict(days="2011-22", median=q(ends2, 50), p5=q(ends2, 5), p95=q(ends2, 95), losing_pct=round(float(np.mean(np.array(ends2) < 0) * 100), 1))),
               checks=dict(walk_forward=round(c1, 2), costs_2x=round(c2, 2), late_1min=round(c3, 2), bootstrap_p5=round(p5, 2), without_best_year=round(nobest, 2), verdict=V),
               curve=[[d.strftime("%Y-%m-%d"), round(float(v), 2)] for d, v in eqall.items()])
    def clean(x):
        if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
        if isinstance(x, list): return [clean(v) for v in x]
        return None if isinstance(x, float) and not np.isfinite(x) else x
    out = clean(out)
    json.dump(out, open(os.path.join(H, "..", "lab", "algo2.json"), "w"), separators=(",", ":"))
    say(f"\nwrote lab/algo2.json ({len(out['curve'])} days). 1R = {RUNIT:.2%} of the account a day (planned).")
    open(os.path.join(H, "algo_checks_results.txt"), "w").write("\n".join(OUT) + "\n")
