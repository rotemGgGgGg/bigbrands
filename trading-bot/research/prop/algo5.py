"""THE ALGO v5 - every reasonable leg into the live book? Pre-registration: prop/RESULTS.md round 71 (71b: weight fix).
BOOKS  OLD = RDM + GOTOBI | P = OLD + NB + ASIA-VXN | ALL = P + R31 R40 R44 R54 R58 (loop near-misses, rules untouched)
WEIGHTS 71b: fixed equal risk (1 / 2012-19 daily std per leg, as lab/book_build.py), book at 10 % a year on previous-60-day vol
GATE   G1 Sharpe > OLD in 2012-22, 2023-24, 2025-26 | G2 max DD not deeper | G3 costs x2 Sharpe > OLD x2 | G4 bootstrap >= 90 %
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python prop\\algo5.py     (~20-40 min) -> prop\\algo5_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(H, "..", "dfr"), H, os.path.join(H, "..", "lab"), os.path.join(H, "..", "loop")): sys.path.insert(0, p)
import noise_improve as NI, portfolio as PF, algo_checks as AC, algo3 as A3
from algo4 import dd, boot
import r54_58 as L5, r31_onexhaust as L31, r40_margincall as L40, r44_weekmon as L44
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PER = ((2012, 2022), (2023, 2024), (2025, 2026))
OLD = ["RDM-NQ", "GOTOBI"]; P = OLD + ["NB-NQ", "ASIA-VXN"]; NEAR = ["R31", "R40", "R44", "R54", "R58"]
BOOKS = {"OLD": OLD, "P": P, "ALL": P + NEAR}


def ser(rows):
    return pd.Series([g - c for d, g, c in rows], index=pd.DatetimeIndex([pd.Timestamp(d.date()) for d, g, c in rows])).groupby(level=0).sum()


def legs(S, D, cm):
    return {"RDM-NQ": AC.rdm_series(S, cost=1.0 * cm), "GOTOBI": A3.gotobi(), "NB-NQ": AC.nb_series(D, PF.NB_FINAL, cost=1.0 * cm),
            "ASIA-VXN": ser(L5.r56("NQ", cost_mult=cm)), "R31": ser(L31.trades("NQ", cost_mult=cm)),
            "R40": ser(L40.trades("NQ", 2.0, "fell", cost_mult=cm)), "R44": ser(L44.trades("NQ", 1.0, cost_mult=cm)),
            "R54": ser(L5.r54("NQ", cost_mult=cm)), "R58": ser(L5.r58("NQ", cost_mult=cm))}


def combine(L, names):
    """71b: equal risk with FIXED weights = 1 / each leg's 2012-19 daily std (lab/book_build.py). Round 71's rolling
    252-day weights blew up after quiet spells (a leg with no trades for a year -> std ~0 -> weight x100+), so single
    nights dominated whole books. Book scaled to 10 % a year on its previous-60-day vol, as before."""
    X = L[names]; w = 1 / X[X.index.year <= 2019].std()
    p = (X * w).sum(axis=1) / len(names)
    pv = p.rolling(60, min_periods=40).std().shift(1)
    return (p * (0.10 / np.sqrt(252)) / pv).replace([np.inf, -np.inf], np.nan).dropna()


def ann(r): eq = (1 + r).cumprod(); return eq.iloc[-1] ** (252 / len(r)) - 1


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = NI.prep(S)
    say(f"THE ALGO v5 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | books at 10 % vol | pre-registration: prop/RESULTS.md round 71\n")
    F1 = A3.frame(legs(S, D, 1.0)); F2 = A3.frame(legs(S, D, 2.0))
    say("LEGS alone (Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26 | trading days)")
    for k in F1.columns: say(f"  {k:8} " + " | ".join(f"{A3.shp(F1[k], a, b):+5.2f}" for a, b in PER + ((2012, 2026),)) + f" | {int((F1[k] != 0).sum())}")
    act = F1.where(F1 != 0); say("\nCORRELATION (days both traded):\n" + act.corr(min_periods=30).round(2).to_string())
    R1 = {k: combine(F1, v) for k, v in BOOKS.items()}; R2 = {k: combine(F2, v) for k, v in BOOKS.items()}
    hdr = "Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26 | %/yr | max DD | costs x2"
    row = lambda r, r2: " | ".join(f"{A3.shp(r, a, b):+5.2f}" for a, b in PER + ((2012, 2026),)) + f" | {100 * ann(r):+5.1f} | {100 * dd(r):6.1f}% | {A3.shp(r2, 2012, 2026):+5.2f}"
    say(f"\nBOOKS ({hdr})")
    for k in BOOKS: say(f"  {k:4} {row(R1[k], R2[k])}   [{' + '.join(BOOKS[k])}] | biggest day {100 * R1[k].abs().max():.1f}% ({R1[k].abs().idxmax().date()})")
    say(f"\nOLD + ONE LEG (reported, not gated) ({hdr})")
    for k in [c for c in F1.columns if c not in OLD]: say(f"  +{k:8} {row(combine(F1, OLD + [k]), combine(F2, OLD + [k]))}")
    say("\nGATE vs OLD"); ok = {}
    for k in ("P", "ALL"):
        g1 = all(A3.shp(R1[k], a, b) > A3.shp(R1["OLD"], a, b) for a, b in PER); g2 = dd(R1[k]) >= dd(R1["OLD"])
        g3 = A3.shp(R2[k], 2012, 2026) > A3.shp(R2["OLD"], 2012, 2026); pb = boot(R1[k], R1["OLD"]); g4 = pb >= 0.90
        ok[k] = g1 and g2 and g3 and g4
        say(f"  {k:4}: G1 periods {'yes' if g1 else 'NO'} | G2 drawdown {'yes' if g2 else 'NO'} | G3 costs x2 {'yes' if g3 else 'NO'} | "
            f"G4 bootstrap {100 * pb:.0f}% {'yes' if g4 else 'NO'} -> {'PASS' if ok[k] else 'fail'}")
    pick = "OLD"
    if ok["P"] and ok["ALL"]: pick = "ALL" if A3.shp(R1["ALL"], 2012, 2026) >= A3.shp(R1["P"], 2012, 2026) + 0.10 else "P"
    elif ok["P"]: pick = "P"
    elif ok["ALL"]: pick = "ALL"
    say(f"\nDECISION: The Algo v5 = {pick} ({' + '.join(BOOKS[pick])})")
    say("\nYEAR BY YEAR (% at 10 % vol): year |  OLD  |   P   |  ALL")
    for y in sorted(set(R1["OLD"].index.year)):
        say(f"  {y} " + " ".join(f"{100 * ((1 + R1[k][R1[k].index.year == y]).prod() - 1):+6.1f}" for k in BOOKS))
    open(os.path.join(H, "algo5_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
