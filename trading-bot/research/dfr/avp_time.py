"""AVP x TIME map: every touch of every AVP zone, by WHEN it happened, and what NQ does after it.

Zones (the user's AVP): blue = previous 17:00 close +/-0.15%, ladders L1/L2/L3 = previous VWAP +/- k*S (half-height 0.1*S).
Touch = a 1-minute bar that enters the zone from outside. Direction of approach: from above (price came down) or below.
Cell = zone (blue / L1 / L2 / L3) x 30-min slot of the touch (46 slots, 18:00 .. 16:30 New York) x touch number
(first of that zone today / a repeat) x horizon (15 / 30 / 60 / 120 minutes after the touch).
Value of a touch = the move from the touch minute's close to the close h minutes later, signed so that + = price went
BACK the way it came (a 'bounce'); - = it went through. t on daily sums of the raw move; the 1 pt cost is charged
AFTER the direction is chosen (charging it before would hand every 'follow' cell +1 pt for free).
  5,888 cells. The direction (fade or follow) is NOT chosen in advance: a cell's sign in 2012-19 decides it.
PROTOCOL (what killed PSP's luck):
  1. 2012-19: cells with |t| >= 3.0 and >= 80 touches -> direction = their sign.
  2. 2020-26: the same cells, same direction: how many keep the sign and stay positive after cost.
  3. NULL: everything again with every zone moved by a random +/-0.25-0.75 x S each day (between the real ladder lines,
     same scale, so about as many touches; 3 runs). If the null produces as many surviving cells, it is luck.
  4. The surviving cells, sorted, with points per trade after cost and trades per year - the raw material for algos.

    python dfr\\avp_time.py           (~5-15 minutes)
"""
import numpy as np, pandas as pd
import tb_pda as TB

COST, HOR, SLOT = 1.0, (15, 30, 60, 120), 30
ZN = ("blue", "L1", "L2", "L3")


def zones(s, off=0.0):
    """[(name, low, high)] - both ladder sides share the name."""
    return [("L" + n.lstrip("+-") if n != "blue" else n, a + off, b + off) for n, a, b in TB.avp_zones(s)]


def touches(s, Z):
    """-> list of (zone name, minute, approach d (+1 = came from above), touch number 0/1)."""
    h, l, c = s["h"], s["l"], s["c"]; out = []
    for name, a, b in Z:
        inside = (h >= a) & (l <= b)
        prev_out_above = np.r_[False, (l[:-1] > b)]
        prev_out_below = np.r_[False, (h[:-1] < a)]
        k = 0
        for j in np.flatnonzero(inside & (prev_out_above | prev_out_below)):
            if j >= 1380 - 1: continue
            out.append((name, int(j), 1 if prev_out_above[j] else -1, 0 if k == 0 else 1)); k += 1
    return out


def values(s, T):
    """-> rows (zone index, slot, first/repeat, horizon index, raw signed move - no cost)."""
    c = s["c"]; rows = []
    for name, j, d, rep in T:
        for q, hz in enumerate(HOR):
            k = min(j + hz, 1379)
            rows.append((ZN.index(name), j // SLOT, rep, q, d * (c[k] - c[j])))   # raw: + = bounced back
    return rows


def table(S, idx, offs=None):
    """-> DataFrame of all touch values with day and year."""
    out = []
    for i in idx:
        s = S[i]; Z = zones(s, 0.0 if offs is None else offs[i])
        for r in values(s, touches(s, Z)): out.append((s["d"], s["d"].year) + r)
    return pd.DataFrame(out, columns=["day", "year", "z", "slot", "rep", "h", "v"])


def cells(D, y0, y1):
    """-> DataFrame per cell: n, mean, t (on daily sums)."""
    x = D[(D.year >= y0) & (D.year <= y1)]
    g = x.groupby(["z", "slot", "rep", "h", "day"]).v.sum().reset_index()
    a = g.groupby(["z", "slot", "rep", "h"]).v.agg(["mean", "std", "count"])
    n = x.groupby(["z", "slot", "rep", "h"]).v.agg(["count", "mean"]).rename(columns={"count": "n", "mean": "pts"})
    a = a.join(n); a["t"] = a["mean"] / a["std"] * np.sqrt(a["count"])
    return a[["n", "pts", "t"]]


def survivors(D):
    A, B = cells(D, 2012, 2019), cells(D, 2020, 2026)
    sel = A[(A.t.abs() >= 3.0) & (A.n >= 80)]
    J = sel.join(B, rsuffix="_oos", how="left")
    sign = np.sign(J.t)
    J["is_pts"] = sign * J.pts - COST                                # in the chosen direction (fade if +, follow if -), after cost
    J["oos_pts"] = sign * J.pts_oos - COST
    J["keep"] = (np.sign(J.t_oos) == sign) & (J.oos_pts > 0)
    return J


def hm(slot):
    m = 18 * 60 + slot * SLOT
    return f"{m // 60 % 24:02d}:{m % 60:02d}"


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); TB.prep(S, {})
    idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    print(f"{len(idx)} sessions 2012-2026. Touch table ...", flush=True)
    D = table(S, idx)
    J = survivors(D)
    print(f"  real: {len(D) // len(HOR)} touches", flush=True)
    nulls = []
    for q in range(3):
        rng = np.random.default_rng(50 + q)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        Dn = table(S, idx, offs); Jn = survivors(Dn)
        nulls.append((len(Jn), int(Jn.keep.sum())))
        print(f"  null {q + 1}: {len(Dn) // len(HOR)} touches, {len(Jn)} cells |t|>=3 in 2012-19, {int(Jn.keep.sum())} kept in 2020-26", flush=True)
    print(f"\nREAL: {len(J)} cells |t|>=3 in 2012-19 (of {len(cells(D, 2012, 2019))}), {int(J.keep.sum())} kept the sign and stayed positive in 2020-26")
    print(f"NULL: {[n for n, k in nulls]} cells, {[k for n, k in nulls]} kept   <- the real numbers must be clearly above these\n")
    yrs = 15
    print(" zone  touch   slot   after  | 2012-19: n   pts/trade   t   | 2020-26: n   pts/trade   t   | direction | trades/yr")
    for (z, sl, rep, h), r in J.sort_values("t", key=lambda x: -x.abs()).iterrows():
        print(f" {ZN[z]:5} {'first ' if rep == 0 else 'repeat'}  {hm(sl)}  {HOR[h]:4}m  | {int(r.n):6d} {r.is_pts:+8.2f} {r.t:6.2f} | {int(r.n_oos) if not np.isnan(r.n_oos) else 0:6d} "
              f"{r.oos_pts:+8.2f} {r.t_oos:6.2f} | {'FADE  ' if r.t > 0 else 'FOLLOW'}    | {(r.n + (0 if np.isnan(r.n_oos) else r.n_oos)) / yrs:6.1f}  {'KEPT' if r.keep else ''}")
