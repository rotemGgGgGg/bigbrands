"""THE ALGO v3 (round 44). The live Algo is The Book = RDM (NQ) + Gotobi (JPY fix flow) - lab/book_build.py. Question:
does the noise band (NQ) improve it? Everything fixed BEFORE the run.
LEGS  RDM-NQ   The Algo rule, 1% stop, 1 pt cost (computed here from 1-min data, as algo_checks.py)
      GOTOBI   lab/trades.json 'gotobi' (normalised R per day, costs included, as The Book uses it)
      NB-NQ    noise band final rule (round 41), 0.5 pt
BOOKS risk parity on previous-60-day vol, scaled to 10% a year (portfolio.py combine): OLD = RDM + Gotobi |
      V2 = NB + RDM | V3 = NB + RDM + Gotobi. Period 2012-26 (Gotobi starts 2012).
GATE  NB joins only if V3 beats OLD on 2012-24 (choose) AND 2025-26 (judge).
CHECKS on the chosen book (same thresholds as round 43): C1 walk-forward (NB width / trail / confirm and RDM stop re-chosen
      each year from past years; Gotobi unchanged) >= 0.8 | C2 NB and RDM costs x2 >= 0.8 | C3 NB and RDM 1 minute late
      >= 0.8 | C4 bootstrap 5th pct > 0.3 and Sharpe without its best year >= 0.8.
Writes lab/algo3.json (same layout as algo2.json + the Gotobi leg) for the page.
    python prop\\algo3.py     (~20-40 min)  -> prop\\algo3_results.txt + lab\\algo3.json
"""
import os, sys, json, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import avp_engine2 as E2
import noise_improve as NI
import portfolio as PF
import algo_checks as AC
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
RUNIT = PF.TARGET / np.sqrt(252)
LEGNAMES = {"NB-NQ": "Noise Band (NQ)", "RDM-NQ": "RDM (NQ)", "GOTOBI": "Gotobi (JPY)"}


def gotobi():
    T = json.load(open(os.path.join(H, "..", "lab", "trades.json")))["gotobi"]
    return pd.Series(T["r"], index=pd.to_datetime(T["t"]).normalize()).groupby(level=0).sum()


def frame(legs):
    L = pd.DataFrame(legs).sort_index(); L = L[(L.index.year >= 2012) & (L.index.day_of_week < 5)]
    return L.fillna(0.0)


def bk(legs, names): return PF.combine(frame(legs), names)


def sh(r): return r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252) if len(r) > 40 else np.nan


def shp(r, a, b): return sh(r[(r.index.year >= a) & (r.index.year <= b)])


def per(r): return " | ".join(f"{a}-{str(b)[2:]} {shp(r, a, b):+.2f}" for a, b in ((2012, 2022), (2023, 2024), (2025, 2026), (2012, 2024), (2012, 2026)))


if __name__ == "__main__":
    S = E2.load("NQ"); D = NI.prep(S); FIN = PF.NB_FINAL
    nb0 = AC.nb_series(D, FIN); rd0 = AC.rdm_series(S); gt = gotobi()
    legs = {"NB-NQ": nb0, "RDM-NQ": rd0, "GOTOBI": gt}
    say(f"THE ALGO v3 - 2012-26. Cells: Sharpe of the book at 10% vol. Gotobi data to {gt.index[-1]:%Y-%m-%d}.")
    say(f"daily correlation (days any leg trades): \n{frame(legs).corr().round(2).to_string()}")
    say("")
    for n in legs: say(f"{n + ' alone':22} {per(bk(legs, [n]))}")
    B = {"OLD  RDM + Gotobi": ["RDM-NQ", "GOTOBI"], "V2   NB + RDM": ["NB-NQ", "RDM-NQ"], "V3   NB + RDM + Gotobi": ["NB-NQ", "RDM-NQ", "GOTOBI"]}
    R = {k: bk(legs, v) for k, v in B.items()}
    for k, r in R.items(): say(f"{k:22} {per(r)}")
    old, v3 = R["OLD  RDM + Gotobi"], R["V3   NB + RDM + Gotobi"]
    join = shp(v3, 2012, 2024) > shp(old, 2012, 2024) and shp(v3, 2025, 2026) > shp(old, 2025, 2026)
    names = B["V3   NB + RDM + Gotobi"] if join else B["OLD  RDM + Gotobi"]
    say(f"\nGATE: noise band {'JOINS -> The Algo v3 = NB + RDM + Gotobi' if join else 'does NOT join -> keep the old book (RDM + Gotobi)'}")
    base = bk(legs, names); say(f"CHOSEN {per(base)}")

    say("\n## C1 walk-forward")
    grid = list(itertools.product((1.0, 1.25, 1.5), ("max", "vwap", "band"), (False, True)))
    NBV = {g: AC.nb_series(D, dict(NI.BASE, k=g[0], trail=g[1], confirm=g[2])) for g in grid} if "NB-NQ" in names else {}
    RDV = {st: AC.rdm_series(S, stop=st) for st in (0.005, 0.01, 0.015, 0.02)}
    nbw, rdw = [], []
    for y in range(2012, max(rd0.index.year) + 1):
        st = max(RDV, key=lambda k: sh(RDV[k][RDV[k].index.year < y]) if (RDV[k].index.year < y).sum() > 40 else -9); rdw.append(RDV[st][RDV[st].index.year == y])
        if NBV:
            g = max(grid, key=lambda g: sh(NBV[g][NBV[g].index.year < y]) if (NBV[g].index.year < y).sum() > 40 else -9); nbw.append(NBV[g][NBV[g].index.year == y])
    wl = dict(legs, **{"RDM-NQ": pd.concat(rdw)}); wl.update({"NB-NQ": pd.concat(nbw)} if NBV else {})
    wf = bk(wl, names); c1 = sh(wf); say(f"WALK-FORWARD {per(wf)} -> C1 {'PASS' if c1 >= 0.8 else 'FAIL'} ({c1:+.2f})")
    say("\n## C2 costs x2 (NB, RDM; Gotobi as recorded)")
    cl = dict(legs, **{"NB-NQ": AC.nb_series(D, FIN, cost=1.0), "RDM-NQ": AC.rdm_series(S, cost=2.0)}); c2r = bk(cl, names); c2 = sh(c2r)
    say(f"COSTS x2     {per(c2r)} -> C2 {'PASS' if c2 >= 0.8 else 'FAIL'} ({c2:+.2f})")
    say("\n## C3 one minute late (NB, RDM)")
    ll = dict(legs, **{"NB-NQ": AC.nb_series(D, FIN, lag=2), "RDM-NQ": AC.rdm_series(S, ent=945)}); c3r = bk(ll, names); c3 = sh(c3r)
    say(f"LATE 1 MIN   {per(c3r)} -> C3 {'PASS' if c3 >= 0.8 else 'FAIL'} ({c3:+.2f})")
    say("\n## C4 luck")
    r = base.values; rng = np.random.default_rng(11)
    bs = [sh(pd.Series(np.concatenate([r[s:s + 20] for s in rng.integers(0, len(r) - 20, len(r) // 20)]))) for _ in range(2000)]
    p5 = float(np.percentile(bs, 5)); ys = base.groupby(base.index.year).sum(); best = int(ys.idxmax()); nobest = sh(base[base.index.year != best])
    c4 = p5 > 0.3 and nobest >= 0.8
    say(f"bootstrap 5th pct {p5:+.2f} | without {best}: {nobest:+.2f} -> C4 {'PASS' if c4 else 'FAIL'}")
    V = dict(C1=bool(c1 >= 0.8), C2=bool(c2 >= 0.8), C3=bool(c3 >= 0.8), C4=bool(c4))
    say("\n######## VERDICT"); [say(f"{k} {'PASS' if v else 'FAIL'}") for k, v in V.items()]

    # ---- page data (R units, same layout as algo2.json) ----
    Rr = base / RUNIT; F = frame(legs)
    legR = {n: PF.combine(F, [n]) / RUNIT for n in names}
    yrs = []
    for y, g in Rr.groupby(Rr.index.year):
        eq = g.cumsum(); row = dict(year=int(y), R=round(float(g.sum()), 1), sharpe=round(sh(g), 2), maxdd=round(float((eq - eq.cummax().clip(lower=0)).min()), 1), days=int(len(g)))
        for n in names: row[n] = round(float(legR[n].reindex(g.index).sum()), 1)
        yrs.append(row)
    mon = Rr.groupby([Rr.index.year, Rr.index.month]).sum()
    def mc(x, dd=False):
        rng = np.random.default_rng(5); e, d = [], []
        for _ in range(5000):
            z = np.concatenate([x[s:s + 20] for s in rng.integers(0, len(x) - 20, 13)])[:252]; q = np.cumsum(z)
            e.append(q[-1]); d.append((q - np.maximum.accumulate(np.r_[0, q])[1:]).min())
        e, d = np.array(e), np.array(d); f = lambda a, p: round(float(np.percentile(a, p)), 1)
        return dict(median=f(e, 50), p5=f(e, 5), p95=f(e, 95), losing_pct=round(float(np.mean(e < 0) * 100), 1), dd_median=f(d, 50), dd_p5=f(d, 5))
    eqall = Rr.cumsum(); ddall = eqall - eqall.cummax().clip(lower=0)
    rules = {"NB-NQ": "Zarattini noise area: 14-day average move from the open by minute; checks at 10:00, 10:30 .. 15:30; enter beyond the band AND VWAP; exit back inside the band; flat 15:55.",
             "RDM-NQ": "09:45: 09:44 close vs 09:00 open disagrees with yesterday's RTH candle -> trade today's direction at the 09:44 close; 1% stop; flat 15:45.",
             "GOTOBI": "Yen fix flow on gotobi days (5th, 10th, 15th, 20th, 25th, month end): USDJPY / EURJPY / GBPJPY around the 09:55 Tokyo fix (lab/book_build.py)."}
    out = dict(name="The Algo v3" if join else "The Algo", generated=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
               r_unit=dict(definition="1R = the book's planned daily volatility = 10%/sqrt(252) = 0.63% of the account", pct_of_account=round(RUNIT * 100, 3)),
               legs=[dict(id=n, name=LEGNAMES[n], rule=rules[n]) for n in names],
               weights="risk parity: each leg sized by 1 / its previous 60-day volatility; book scaled to 10% a year with its previous 60-day volatility",
               compare={k.split()[0]: dict(legs=v, sharpe=round(shp(R[k], 2012, 2026), 2), s2025_26=round(shp(R[k], 2025, 2026), 2)) for k, v in B.items()},
               stats=dict(total_R=round(float(Rr.sum()), 1), per_year_R=round(float(Rr.mean() * 252), 1), sharpe=round(sh(Rr), 2), maxdd_R=round(float(ddall.min()), 1),
                          years_up=int(sum(1 for y in yrs if y["R"] > 0)), years=len(yrs), days_up_pct=round(float((Rr > 0).mean() * 100), 1)),
               corr=F[names].corr().round(2).to_dict(),
               periods={k: round(shp(Rr, a, b), 2) for k, a, b in (("2012-22", 2012, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026))},
               years=yrs, months=[dict(y=int(y), m=int(m), R=round(float(v), 1)) for (y, m), v in mon.items()],
               mc=dict(basis="5,000 one-year paths from 20-day blocks", recent=dict(days="2023-26", **mc(Rr[Rr.index.year >= 2023].values)),
                       longrun=dict(days="2012-22", **mc(Rr[Rr.index.year <= 2022].values))),
               checks=dict(walk_forward=round(c1, 2), costs_2x=round(c2, 2), late_1min=round(c3, 2), bootstrap_p5=round(p5, 2), without_best_year=round(nobest, 2), verdict=V),
               curve=[[d.strftime("%Y-%m-%d"), round(float(v), 2)] for d, v in eqall.items()])
    def clean(x):
        if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
        if isinstance(x, list): return [clean(v) for v in x]
        return None if isinstance(x, float) and not np.isfinite(x) else x
    json.dump(clean(out), open(os.path.join(H, "..", "lab", "algo3.json"), "w"), separators=(",", ":"))
    say(f"\nwrote lab/algo3.json ({len(out['curve'])} days)")
    open(os.path.join(H, "algo3_results.txt"), "w").write("\n".join(OUT) + "\n")
