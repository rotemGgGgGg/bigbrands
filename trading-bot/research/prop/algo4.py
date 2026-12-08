"""THE ALGO v4 - can what rounds 54-69 found improve the LIVE Algo (RDM-NQ + Gotobi)? Long-term book, not prop.
Everything fixed BEFORE the run. Realistic costs (1.0 pt per NQ round trip on every NQ leg).
LEGS   RDM-NQ   as live (1 % stop, 1.0 pt)                    GOTOBI   lab/trades.json (as live)
       ASIA     long NQ 18:05 limit 2 pts under the open (valid to 19:30, filled only on a trade-through), out 03:00,
                stop 1.5 x the 20-day Asia range, 1.0 pt (round 62: t +2.43, all four blocks up)
       NB-NQ    noise band final rule, 1.0 pt (the book used 0.5 before)
BOOKS  OLD = RDM + Gotobi (live) | A = OLD + ASIA | B = OLD + ASIA + NB | C = OLD + NB (reference; failed in round 44)
       risk parity on the previous 60 days' vol, 10 % a year (portfolio.combine, as live).
GATE   a book replaces OLD only if ALL hold:
       G1 Sharpe above OLD in each of 2012-22, 2023-24, 2025-26      G2 max drawdown not deeper than OLD's
       G3 NQ-leg costs x2 (RDM, NB, ASIA at 2.0 pt): Sharpe 2012-26 above OLD at the same doubled costs
       G4 paired 20-day block bootstrap (1,000 draws, 2012-26): the book's Sharpe beats OLD's in >= 90 % of draws
       If A and B both pass, B is chosen only if its 2012-26 Sharpe beats A's by >= 0.10 (fewer legs otherwise).
    python prop\\algo4.py     (~15-30 min) -> prop\\algo4_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import noise_improve as NI, portfolio as PF, algo_checks as AC, algo3 as A3, asia4 as A4, asia2 as A2
J = A4.J
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PER = ((2012, 2022), (2023, 2024), (2025, 2026))
BOOKS = {"OLD": ["RDM-NQ", "GOTOBI"], "A": ["RDM-NQ", "GOTOBI", "ASIA"], "B": ["RDM-NQ", "GOTOBI", "ASIA", "NB-NQ"], "C": ["RDM-NQ", "GOTOBI", "NB-NQ"]}


def asia_series(S, cost):
    A4.COST = cost; Ar = A2.asr_of(S); r = pd.Series(0.0, index=pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S]))
    for i in range(21, len(S)):
        x = A4.night(S[i], 2, J(19, 30), 1.5 * Ar[i - 20:i].mean())
        if x is not None: r.iloc[i] += x[0] / x[2]
    return r


def legs(S, D, cost):
    return {"RDM-NQ": AC.rdm_series(S, cost=cost), "GOTOBI": A3.gotobi(), "ASIA": asia_series(S, cost), "NB-NQ": AC.nb_series(D, PF.NB_FINAL, cost=cost)}


def dd(r):
    eq = (1 + r).cumprod(); return float((eq / eq.cummax() - 1).min())


def boot(a, b, n=1000, blk=20, seed=7):
    x = pd.concat([a, b], axis=1).dropna().values; m = len(x); k = int(np.ceil(m / blk)); rng = np.random.default_rng(seed); win = 0
    for _ in range(n):
        idx = np.concatenate([np.arange(s, s + blk) % m for s in rng.integers(0, m, k)])[:m]; y = x[idx]
        s1 = y[:, 0].mean() / (y[:, 0].std() + 1e-12); s0 = y[:, 1].mean() / (y[:, 1].std() + 1e-12); win += s1 > s0
    return win / n


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = NI.prep(S)
    say(f"THE ALGO v4 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | books at 10 % vol, Sharpe per period\n")
    F1 = A3.frame(legs(S, D, 1.0)); F2 = A3.frame(legs(S, D, 2.0))
    say("LEGS alone (Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26)")
    for k in F1.columns: say(f"  {k:7} " + " | ".join(f"{A3.shp(F1[k], a, b):+5.2f}" for a, b in PER + ((2012, 2026),)))
    say("  correlations: " + ", ".join(f"{a}/{b} {F1[a].corr(F1[b]):+.2f}" for i, a in enumerate(F1.columns) for b in F1.columns[i + 1:]))
    R1 = {k: PF.combine(F1, v) for k, v in BOOKS.items()}; R2 = {k: PF.combine(F2, v) for k, v in BOOKS.items()}
    say("\nBOOKS (Sharpe 2012-22 | 2023-24 | 2025-26 | 2012-26 | %/yr | max DD | costs x2 2012-26)")
    for k, r in R1.items():
        st = PF.stats(r)
        say(f"  {k:3} {'+'.join(BOOKS[k]):28} " + " | ".join(f"{A3.shp(r, a, b):+5.2f}" for a, b in PER + ((2012, 2026),))
            + f" | {100 * st['ann']:+5.1f} | {100 * dd(r):6.1f}% | {A3.shp(R2[k], 2012, 2026):+5.2f}")
    say("\nGATE vs OLD")
    ok = {}
    for k in ("A", "B", "C"):
        g1 = all(A3.shp(R1[k], a, b) > A3.shp(R1["OLD"], a, b) for a, b in PER); g2 = dd(R1[k]) >= dd(R1["OLD"])
        g3 = A3.shp(R2[k], 2012, 2026) > A3.shp(R2["OLD"], 2012, 2026); p = boot(R1[k], R1["OLD"]); g4 = p >= 0.90
        ok[k] = g1 and g2 and g3 and g4
        say(f"  {k}: G1 periods {'yes' if g1 else 'NO'} | G2 drawdown {'yes' if g2 else 'NO'} | G3 costs x2 {'yes' if g3 else 'NO'} | "
            f"G4 bootstrap {100 * p:.0f}% {'yes' if g4 else 'NO'} -> {'PASS' if ok[k] else 'fail'}")
    pick = "OLD"
    if ok["A"] and ok["B"]: pick = "B" if A3.shp(R1["B"], 2012, 2026) >= A3.shp(R1["A"], 2012, 2026) + 0.10 else "A"
    elif ok["A"]: pick = "A"
    elif ok["B"]: pick = "B"
    elif ok["C"]: pick = "C"
    say(f"\nDECISION: The Algo v4 = {pick} ({' + '.join(BOOKS[pick])})")
    r, o = R1[pick], R1["OLD"]
    say("\nYEAR BY YEAR (% return at 10 % vol): year | OLD | v4")
    for y in sorted(set(o.index.year)):
        a = (1 + o[o.index.year == y]).prod() - 1; b = (1 + r[r.index.year == y]).prod() - 1
        say(f"  {y}  {100 * a:+6.1f}  {100 * b:+6.1f}")
    open(os.path.join(H, "algo4_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
