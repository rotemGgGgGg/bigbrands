"""ALGO SIZE - the user's goal is the highest average return, risk accepted. The lever is the book's vol target, not new
legs. The live Algo (OLD = RDM + Gotobi) and C (OLD + noise band, round 70 paper candidate) at vol targets 10 % (today)
.. 40 % a year, realistic costs (1.0 pt per NQ round trip). Per book x target, 2012-26:
average yearly return (compounded), max drawdown, worst year, worst month, losing years, longest time under water
(trading days), and the same at costs x2. Nothing is chosen here - it is the menu.
    python prop\\algo_size.py     (~10-20 min) -> prop\\algo_size_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import noise_improve as NI, portfolio as PF, algo_checks as AC, algo3 as A3
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
BOOKS = {"OLD (live)": ["RDM-NQ", "GOTOBI"], "C = OLD + NB": ["RDM-NQ", "GOTOBI", "NB-NQ"]}
TARGETS = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40)


def desc(r):
    eq = (1 + r).cumprod(); dd = eq / eq.cummax() - 1; ann = eq.iloc[-1] ** (252 / len(r)) - 1
    yrs = (1 + r).groupby(r.index.year).prod() - 1; mo = (1 + r).groupby([r.index.year, r.index.month]).prod() - 1
    uw = (dd < 0).astype(int); run = longest = 0
    for x in uw: run = run + 1 if x else 0; longest = max(longest, run)
    return ann, dd.min(), yrs.min(), mo.min(), int((yrs < 0).sum()), len(yrs), longest


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = NI.prep(S)
    F = {c: A3.frame({"RDM-NQ": AC.rdm_series(S, cost=c), "GOTOBI": A3.gotobi(), "NB-NQ": AC.nb_series(D, PF.NB_FINAL, cost=c)}) for c in (1.0, 2.0)}
    say(f"ALGO SIZE - 2012-26, risk parity books scaled to a yearly vol target (today: 10 %)\n")
    for name, legs in BOOKS.items():
        say(f"{name}")
        say("   vol target | avg / year | max drawdown | worst year | worst month | losing years | longest under water | avg/yr at costs x2")
        for T in TARGETS:
            PF.TARGET = T; r1 = PF.combine(F[1.0], legs); r2 = PF.combine(F[2.0], legs)
            a, dd, wy, wm, ly, ny, uw = desc(r1); a2 = desc(r2)[0]
            say(f"      {100 * T:3.0f} %   |  {100 * a:+6.1f} %  |   {100 * dd:6.1f} %   |  {100 * wy:+6.1f} %  |   {100 * wm:+6.1f} %   |    {ly}/{ny}     |   {uw:4d} days ({uw / 21:.0f} mo)  |  {100 * a2:+6.1f} %")
        say("")
    PF.TARGET = 0.10
    open(os.path.join(H, "algo_size_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
