"""THE ALGO page data for the 8-leg book (round 72: OLD + NB + ASIA-VXN + R31 + R40 + R54 + R58), in the layout of
lab/algo3.json so the Edge Lab "The Algo" view shows it unchanged. Units: R = the book's planned daily vol (0.63 % of
the account at 10 % a year). Legs, costs and weights as algo5.py (71b). Checks as algo3.py (C1-C4, same thresholds).
Writes research/lab/algo_book.json and edge-lab/public/data/algo_book.json.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python prop\\algo_book.py        (~30-60 min: the walk-forward tries 128 books a year)
    git add lab\\algo_book.json ..\\edge-lab\\public\\data\\algo_book.json
    git commit -m "algo book data"
    git push
"""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5, algo8 as A8
A3 = A5.A3
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
BOOK = A5.OLD + ["NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
RUNIT = 0.10 / np.sqrt(252)
INFO = {
    "RDM-NQ": ("RDM", "NQ", "09:45: the morning (09:44 close vs 09:00 open) disagrees with yesterday's RTH candle -> trade today's direction at the 09:44 close; 1% stop; flat 15:45."),
    "GOTOBI": ("Gotobi", "JPY", "Yen fix flow on gotobi days (5th, 10th, 15th, 20th, 25th, month end): USDJPY / EURJPY / GBPJPY around the 09:55 Tokyo fix."),
    "NB-NQ": ("Noise Band", "NQ", "Zarattini noise area: checks at 10:00, 10:30 .. 15:30; enter when price leaves the day's normal noise band and VWAP agrees; exit back inside; flat 15:55."),
    "ASIA-VXN": ("Asia VXN", "NQ", "Fear nights: when the VXN closes above 67 % of its last year, long NQ from the 18:00 open to the 03:00 open."),
    "R31": ("Overnight fade", "NQ", "After an overnight range 1.5x its average, fade the overnight move from 09:30 to 12:00."),
    "R40": ("Margin-call open", "NQ", "After a crash day (below -2 sigma) and a weak open, buy at 10:00, flat 15:55."),
    "R54": ("Post-opex week", "NQ", "The week after monthly options expiration: long from Monday 09:30 to Friday 15:55."),
    "R58": ("Month-end night", "NQ", "The night between a month's last session and the next month's first: long 15:59 -> 09:30."),
}


def legs_late(S, D):
    ser, L5 = A5.ser, A5.L5
    return {"RDM-NQ": A5.AC.rdm_series(S, cost=1.0, ent=945), "GOTOBI": A3.gotobi(), "NB-NQ": A5.AC.nb_series(D, A5.PF.NB_FINAL, cost=1.0, lag=2),
            "ASIA-VXN": ser(L5.r56("NQ", late=1)), "R31": ser(A5.L31.trades("NQ", late=1)), "R40": ser(A5.L40.trades("NQ", 2.0, "fell", late=1)),
            "R44": ser(A5.L44.trades("NQ", 1.0, late=1)), "R54": ser(L5.r54("NQ", late=1)), "R58": ser(L5.r58("NQ", late=1))}


def sh(r): return float(r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252)) if len(r) > 40 else float("nan")


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S)
    F = A3.frame(A5.legs(S, D, 1.0)); F2 = A3.frame(A5.legs(S, D, 2.0)); FL = A3.frame(legs_late(S, D))
    base = A5.combine(F, BOOK); base = base[base.index.year >= 2012]; old = A5.combine(F, A5.OLD); old = old[old.index.year >= 2012]
    say(f"THE ALGO book - {base.index[0].date()} .. {base.index[-1].date()} | Sharpe {sh(base):+.2f} (old {sh(old):+.2f})")
    W1, _ = A8.walk(F, A8.SUBS); c1 = sh(W1); say(f"C1 walk-forward (choice from the past only, 2016-26) {c1:+.2f}")
    c2 = sh(A5.combine(F2, BOOK)); say(f"C2 costs x2 {c2:+.2f}")
    c3 = sh(A5.combine(FL, BOOK)); say(f"C3 one minute late {c3:+.2f}")
    r = base.values; rng = np.random.default_rng(11)
    bs = [sh(pd.Series(np.concatenate([r[s:s + 20] for s in rng.integers(0, len(r) - 20, len(r) // 20)]))) for _ in range(2000)]
    p5 = float(np.percentile(bs, 5)); ys = base.groupby(base.index.year).sum(); best = int(ys.idxmax()); nobest = sh(base[base.index.year != best])
    c4 = p5 > 0.3 and nobest >= 0.8; say(f"C4 bootstrap 5th pct {p5:+.2f} | without {best} {nobest:+.2f}")
    V = dict(C1=bool(c1 >= 0.8), C2=bool(c2 >= 0.8), C3=bool(c3 >= 0.8), C4=bool(c4))

    Rr = base / RUNIT; legR = {n: (A5.combine(F, [n]) / RUNIT) for n in BOOK}
    yrs = []
    for y, g in Rr.groupby(Rr.index.year):
        eq = g.cumsum(); row = dict(year=int(y), R=round(float(g.sum()), 1), sharpe=round(sh(g), 2), maxdd=round(float((eq - eq.cummax().clip(lower=0)).min()), 1), days=int(len(g)))
        for n in BOOK: row[n] = round(float(legR[n].reindex(g.index).sum()), 1)
        yrs.append(row)
    mon = Rr.groupby([Rr.index.year, Rr.index.month]).sum()
    def mc(x):
        rg = np.random.default_rng(5); e, d = [], []
        for _ in range(5000):
            z = np.concatenate([x[s:s + 20] for s in rg.integers(0, len(x) - 20, 13)])[:252]; q = np.cumsum(z)
            e.append(q[-1]); d.append((q - np.maximum.accumulate(np.r_[0, q])[1:]).min())
        e, d = np.array(e), np.array(d); f = lambda a, p: round(float(np.percentile(a, p)), 1)
        return dict(median=f(e, 50), p5=f(e, 5), p95=f(e, 95), losing_pct=round(float(np.mean(e < 0) * 100), 1), dd_median=f(d, 50), dd_p5=f(d, 5))
    eqall = Rr.cumsum(); ddall = eqall - eqall.cummax().clip(lower=0)
    shp = lambda r, a, b: sh(r[(r.index.year >= a) & (r.index.year <= b)])
    legs = []
    for n in BOOK:
        x = F[n][(F.index.year >= 2012) & (F[n] != 0)]; w, l = x[x > 0], x[x < 0]; nm, mk, rule = INFO[n]
        legs.append(dict(id=n, name=nm, market=mk, rule=rule, trades_yr=int(round(len(x) / len(set(Rr.index.year)))), win=round(float(np.mean(x > 0) * 100), 1),
                         rr=round(float(w.mean() / -l.mean()), 2) if len(w) and len(l) else None))
    active = F[BOOK][(F[BOOK] != 0).any(axis=1)]; cm = active.where(active != 0).corr(min_periods=30).values
    corr_avg = float(np.nanmean(cm[np.triu_indices_from(cm, 1)]))
    out = dict(name="The Algo v2", status="Backtest 2012-2026, contract rolls fixed 19 Dec 2026; on paper since 1 Dec 2026.", generated=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
               r_unit=dict(definition="1R = the book's planned daily volatility = 10%/sqrt(252) = 0.63% of the account", pct_of_account=round(RUNIT * 100, 3)),
               legs=legs, weights="Equal risk: each leg sized by 1 / its 2012-19 daily volatility; the book is scaled to 10% a year with its previous 60-day volatility.",
               compare={"OLD": dict(legs=A5.OLD, sharpe=round(sh(old), 2), s2023_26=round(shp(old, 2023, 2026), 2)),
                        "NEW": dict(legs=BOOK, sharpe=round(sh(base), 2), s2023_26=round(shp(base, 2023, 2026), 2))},
               compare_pill="OLD VS NEW",
               compare_note="NEW passed 3 of 4 tests on data its choice never saw (NQ 2023-26, ES, walk-forward) and tied OLD at doubled costs. It trades on paper from 1 Dec 2026 and replaces OLD with real money only if it beats it over the same days.",
               stats=dict(total_R=round(float(Rr.sum()), 1), per_year_R=round(float(Rr.mean() * 252), 1), sharpe=round(sh(Rr), 2), maxdd_R=round(float(ddall.min()), 1),
                          years_up=int(sum(1 for y in yrs if y["R"] > 0)), years=len(yrs), days_up_pct=round(float((Rr > 0).mean() * 100), 1), corr_legs=round(corr_avg, 2)),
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
    for f in (os.path.join(H, "..", "lab", "algo_book.json"), os.path.join(H, "..", "..", "edge-lab", "public", "data", "algo_book.json")):
        json.dump(clean(out), open(f, "w", encoding="utf-8"), separators=(",", ":"))
    say(f"wrote lab/algo_book.json + edge-lab/public/data/algo_book.json ({len(out['curve'])} days) | verdict {V}")
    say("next:  git add lab\\algo_book.json ..\\edge-lab\\public\\data\\algo_book.json  &&  git commit -m \"algo book data\"  &&  git push")
    open(os.path.join(H, "algo_book_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
