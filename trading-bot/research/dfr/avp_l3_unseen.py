"""The L3-open lead on data that took NO part in finding it. The rule is frozen - nothing is chosen here:
    FIRST touch of an L3 zone (prev VWAP +/- 3S) between 09:30 and 09:59 -> FOLLOW (with the move), exit after 120 min.
Why: the AVP x TIME map used 2012-19 to choose AND 2020-26 to keep its cells, so NQ 2012-2026 is spent.
  A. NQ before 2012 (whatever the Databento file holds; few trades).
  B. ES proxy (HistData S&P 500, 2010-2025) - another market. HistData has no volume, so the 'VWAP' there is
     time-weighted (an approximation of the user's line). Cost 0.5 pt. 40 nulls (zones moved +/-0.25-0.75 S).
PASS = ES follow t >= 2.0 AND p <= 0.05 AND more positive years than negative.

    python dfr\\avp_l3_unseen.py
"""
import numpy as np, pandas as pd
import tb_pda as TB
import avp_l3_open as L

NNULL = 40


def show(name, D):
    x = D[D.exit == "120m"]
    if len(x) < 10: print(f" {name}: only {len(x)} trades"); return None
    t = float(x.v.mean() / x.v.std(ddof=1) * np.sqrt(len(x)))
    print(f" {name}: {len(x)} trades, {x.v.mean():+.2f} pts/trade, win {100 * (x.v > 0).mean():.1f}%, t {t:.2f}")
    return t


if __name__ == "__main__":
    import dfr_zones as DZ
    S = DZ.load(); TB.prep(S, {})
    idx = [k for k, s in enumerate(S) if s["d"].year < 2012]
    print("A. NQ before 2012 (never used)")
    if idx: print(f"    {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}"); show("NQ <2012", L.run(S, idx))
    else: print("    no NQ sessions before 2012 in the file")
    print("\nB. ES proxy (another market, never used)")
    DZ.SYMBOL = "ES"; E = DZ.load(); TB.prep(E, {})
    L.COST = 0.5
    ie = list(range(len(E)))
    print(f"    {len(E)} sessions {E[0]['d'].date()} .. {E[-1]['d'].date()}")
    D = L.run(E, ie); real = show("ES", D)
    y = D[D.exit == "120m"].groupby("year").v.agg(["count", "mean"])
    print("    " + "  ".join(f"{yr}:{r['mean']:+.1f}({int(r['count'])})" for yr, r in y.iterrows()))
    up, dn = int((y["mean"] > 0).sum()), int((y["mean"] < 0).sum())
    print(f"\n    NULL x {NNULL} ...", flush=True); nt = []
    for q in range(NNULL):
        rng = np.random.default_rng(300 + q)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(E[i]["Sx"]) for i in ie}
        x = L.run(E, ie, offs); x = x[x.exit == "120m"].v
        if len(x) >= 10: nt.append(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))))
    nt = np.array(nt); p = float((nt >= real).mean()) if real is not None else np.nan
    print(f"    null t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real:+.2f}   ->  p = {p:.2f}   years +{up} / -{dn}")
    ok = real is not None and real >= 2.0 and p <= 0.05 and up > dn
    print("VERDICT: " + ("PASS on another market - real candidate, next: the trade (stop/size) + paper" if ok else "FAIL on unseen data - the NQ lead was the map's luck"))
