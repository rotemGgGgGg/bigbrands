"""MNQ contracts per leg for AlgoBook.cs (NinjaTrader), and the research trade list to check its entries against.
The book (prop/algo5.combine, round 71b): each leg at weight 1 / its 2012-19 daily std, averaged over the 8 legs, scaled so
the book runs at the chosen yearly vol on its previous 60 days. A leg's position = account x scale x weight / 8 of notional.
Gotobi (USDJPY / EURJPY / GBPJPY) is not on the NinjaTrader chart; its weight is kept so the NQ legs keep their book size.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python lab\\algo_sizes.py 50000 normal     -> prints the contracts; writes lab\\algo_research_trades.csv (2026 trades)
Levels: careful 5 % | normal 10 % | bold 15 % | aggressive 20 % a year.
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "prop"))
import algo5 as A5
LEVEL = {"careful": 0.05, "normal": 0.10, "bold": 0.15, "aggressive": 0.20}
BOOK = A5.OLD + ["NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
NQ_LEGS = ["RDM-NQ", "NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
NT_NAME = {"RDM-NQ": "RDM", "NB-NQ": "NB", "ASIA-VXN": "ASIAVXN", "R31": "R31", "R40": "R40", "R54": "R54", "R58": "R58"}

if __name__ == "__main__":
    acc = float(sys.argv[1]) if len(sys.argv) > 1 else 50000.0
    lvl = sys.argv[2] if len(sys.argv) > 2 else "normal"
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S); F = A5.A3.frame(A5.legs(S, D, 1.0))
    X = F[BOOK]; w = 1 / X[X.index.year <= 2019].std()
    p = (X * w).sum(axis=1) / len(BOOK); pv = float(p.iloc[-60:].std())
    scale = (LEVEL[lvl] / np.sqrt(252)) / pv
    px = float(S[-1]["c"][1319])
    print(f"account ${acc:,.0f} | level {lvl} ({100 * LEVEL[lvl]:.0f} % a year) | book scale {scale:.4f} (from the last 60 days)"
          f" | NQ {px:,.2f} on {S[-1]['d']:%Y-%m-%d} (1 MNQ = ${2 * px:,.0f} notional)\n")
    print(f"{'leg':10} {'NinjaTrader Leg':16} {'notional $':>12} {'MNQ exact':>10} {'contracts':>10}")
    for n in BOOK:
        notional = acc * scale * float(w[n]) / len(BOOK)
        if n in NQ_LEGS:
            k = notional / (2 * px)
            print(f"{n:10} {NT_NAME[n]:16} {notional:12,.0f} {k:10.2f} {max(1, int(round(k))):10d}")
        else:
            print(f"{n:10} {'(not on NT)':16} {'-':>12}   Gotobi is in R units, not a return: its size is set separately")
    print("\nA leg rounded up from under 0.5 to 1 contract runs bigger than the book; that is fine for checking entries.")
    # research trades from 2026 for the entry check (one row per leg-day that traded)
    rows = [dict(day=d.date(), leg=NT_NAME[n], r=float(v)) for n in NQ_LEGS for d, v in F[n].items() if d.year >= 2026 and v != 0]
    pd.DataFrame(rows).sort_values(["day", "leg"]).to_csv(os.path.join(H, "algo_research_trades.csv"), index=False)
    print(f"wrote lab/algo_research_trades.csv ({len(rows)} leg-days in 2026)")
