"""Confirmation of ONE lead from avp_time.py: the FIRST touch of an L3 zone (VWAP +/- 3S) between 09:30 and 09:59 ->
FOLLOW (trade in the direction price was moving, through the zone). Nothing is chosen here.

From the map (chosen on 2012-19, then 2020-26):  120m  2012-19 t -3.83 (n 204)   2020-26 t -3.42, +34 pts/trade (n 129)
The map as a whole did NOT beat its null (real 4 kept cells vs null 2/1/4), so this cell may be the lucky one.
This script asks what the map cannot:
  1. NULL x 40: the same cell with every zone moved +/-0.25-0.75 S each day (a level at the same distance from VWAP,
     but NOT the AVP line). p = share of null runs whose 2020-26 'follow' t is at least as strong. If the real L3 line is
     not special, p is large - the effect would just be 'price far from VWAP at the open keeps going'.
  2. Year by year, and exits 15m / 30m / 60m / 120m / 15:45.
LEAD = p <= 0.05 at 120m AND 2020-26 follow t >= 2.5 AND at least 5 of 7 years 2020-26 positive.

    python dfr\\avp_l3_open.py        (~2-5 minutes)
"""
import numpy as np, pandas as pd
import tb_pda as TB
import avp_time as A

EXITS = {"15m": 15, "30m": 30, "60m": 60, "120m": 120, "15:45": None}
W0, W1, EOD, COST, NNULL = 930, 960, 1305, 1.0, 40


def l3_trades(s, off=0.0):
    """-> [(exit name, pts after cost)] for the day's first L3 touch if it falls in 09:30-09:59. Follow = -d."""
    Z = [z for z in A.zones(s, off) if z[0] == "L3"]
    T = [t for t in A.touches(s, Z) if t[3] == 0]           # first touch of each L3 side
    T = [t for t in T if W0 <= t[1] < W1]
    if not T: return []
    _, j, d, _ = min(T, key=lambda t: t[1]); c = s["c"]
    return [(k, -d * (c[min(j + h, EOD) if h else EOD] - c[j]) - COST) for k, h in EXITS.items()]


def run(S, idx, offs=None):
    rows = []
    for i in idx:
        for k, v in l3_trades(S[i], 0.0 if offs is None else offs[i]): rows.append((S[i]["d"], S[i]["d"].year, k, v))
    return pd.DataFrame(rows, columns=["day", "year", "exit", "v"])


def stat(D, k, y0, y1):
    x = D[(D.exit == k) & (D.year >= y0) & (D.year <= y1)].v
    if len(x) < 10: return len(x), np.nan, np.nan, np.nan
    return len(x), float(x.mean()), 100 * float((x > 0).mean()), float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); TB.prep(S, {})
    idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    D = run(S, idx)
    print(f"{len(idx)} sessions. FIRST L3 touch 09:30-09:59 -> FOLLOW (with the move), 1 pt cost\n")
    print(" exit  | 2012-19: n  pts/trade  win%    t  | 2020-26: n  pts/trade  win%    t")
    for k in EXITS:
        a, b = stat(D, k, 2012, 2019), stat(D, k, 2020, 2026)
        print(f" {k:5} | {a[0]:6d} {a[1]:+9.2f} {a[2]:5.1f} {a[3]:5.2f} | {b[0]:6d} {b[1]:+9.2f} {b[2]:5.1f} {b[3]:5.2f}")
    print("\n year   n  pts/trade(120m)")
    y = D[D.exit == "120m"].groupby("year").v.agg(["count", "mean"])
    for yr, r in y.iterrows(): print(f" {yr}  {int(r['count']):3d}  {r['mean']:+8.2f}")
    pos = int((y.loc[y.index >= 2020, "mean"] > 0).sum()); ny = int((y.index >= 2020).sum())
    real = stat(D, "120m", 2020, 2026)
    print(f"\nNULL x {NNULL} (zones moved +/-0.25-0.75 S - same distance from VWAP, not the AVP line) ...", flush=True)
    nt = []
    for q in range(NNULL):
        rng = np.random.default_rng(200 + q)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        nt.append(stat(run(S, idx, offs), "120m", 2020, 2026)[3])
    nt = np.array([x for x in nt if not np.isnan(x)])
    p = float((nt >= real[3]).mean())
    print(f"   null 2020-26 t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real[3]:+.2f}   ->  p = {p:.2f}")
    ok = p <= 0.05 and real[3] >= 2.5 and pos >= 5
    print(f"   2020-26 years positive: {pos}/{ny}")
    print("VERDICT: " + ("LEAD - the AVP L3 line at the open is special -> build a real trade (stop, size) next" if ok else
                        "NOT SPECIAL - the 4 cells were the map's lucky draw (or just 'far from VWAP at the open')"))
