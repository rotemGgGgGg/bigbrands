"""THE ALGO v7 - is the round 72 book better than OLD on ES too (data the choice never saw)? prop/RESULTS.md round 73.
    python prop\\algo7.py     (~20-40 min) -> prop\\algo7_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5
from algo4 import dd
A3, L5, L31, L40, L54 = A5.A3, A5.L5, A5.L31, A5.L40, A5.L5
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PER = ((2012, 2022), (2023, 2026), (2012, 2026))
OLD = ["RDM", "GOTOBI"]; BOOK = OLD + ["NB", "ASIA-VXN", "R31", "R40", "R54", "R58"]


def legs(S, D, cm):
    ser = A5.ser
    return {"RDM": A5.AC.rdm_series(S, cost=0.5 * cm), "GOTOBI": A3.gotobi(), "NB": A5.AC.nb_series(D, A5.PF.NB_FINAL, cost=0.5 * cm),
            "ASIA-VXN": ser(L5.r56("ES", cost_mult=cm)), "R31": ser(L31.trades("ES", cost_mult=cm)),
            "R40": ser(L40.trades("ES", 2.0, "fell", cost_mult=cm)), "R54": ser(L5.r54("ES", cost_mult=cm)), "R58": ser(L5.r58("ES", cost_mult=cm))}


if __name__ == "__main__":
    import dfr_zones
    dfr_zones.SYMBOL = "ES"; S = dfr_zones.load(); D = A5.NI.prep(S)
    say(f"THE ALGO v7 - ES {S[0]['d'].date()} .. {S[-1]['d'].date()} | the round 72 book vs OLD, every NQ leg run on ES\n")
    F1 = A3.frame(legs(S, D, 1.0)); F2 = A3.frame(legs(S, D, 2.0))
    say("LEGS on ES alone (Sharpe 2012-22 | 2023-26 | 2012-26)")
    for k in F1.columns: say(f"  {k:8} " + " | ".join(f"{A3.shp(F1[k], a, b):+5.2f}" for a, b in PER))
    o, b = A5.combine(F1, OLD), A5.combine(F1, BOOK); o2, b2 = A5.combine(F2, OLD), A5.combine(F2, BOOK)
    say("\n             Sharpe 2012-22 | 2023-26 | 2012-26 | %/yr | max DD | costs x2")
    for nm, r, r2 in (("OLD-ES", o, o2), ("BOOK-ES", b, b2)):
        say(f"  {nm:9} " + " | ".join(f"{A3.shp(r, a, c):+5.2f}" for a, c in PER) + f" | {100 * A5.ann(r):+5.1f} | {100 * dd(r):6.1f}% | {A3.shp(r2, 2012, 2026):+5.2f}")
    c1 = A3.shp(b, 2012, 2022) > A3.shp(o, 2012, 2022); c2 = A3.shp(b, 2023, 2026) > A3.shp(o, 2023, 2026)
    c3 = dd(b) >= dd(o); c4 = A3.shp(b2, 2012, 2026) > A3.shp(o2, 2012, 2026); ok = lambda z: "PASS" if z else "fail"
    say(f"\n2012-22 {ok(c1)} | 2023-26 {ok(c2)} | drawdown {ok(c3)} | costs x2 {ok(c4)}")
    say("VERDICT round 73: " + ("CONFIRMED - the round 72 book becomes The Algo" if all((c1, c2, c3, c4)) else "NOT confirmed - the 2027-06 paper rule stands"))
    say("\nYEAR BY YEAR on ES (% at 10 % vol): year | OLD-ES | BOOK-ES")
    for y in sorted(set(o.index.year)): say(f"  {y} {100 * ((1 + o[o.index.year == y]).prod() - 1):+7.1f} {100 * ((1 + b[b.index.year == y]).prod() - 1):+7.1f}")
    open(os.path.join(H, "algo7_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
