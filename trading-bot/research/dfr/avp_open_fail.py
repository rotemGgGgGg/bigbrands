"""AVP OPEN-FAIL - the user's trade of 2026-12-01, as a fixed rule.

The trade (MNQ 1m): at the 09:30 open price ran up toward the AVP zone above, almost touched it, failed and fell.
Limit buy at the near (top) edge of the zone below, stop at the near edge of the next zone below it (the blue zone),
target = the near edge of the zone that the open failed to reach. Filled, target hit: 1:2.

Rule (fixed before the run; everything symmetric for shorts):
  zones   = the 7 AVP zones of the day (blue + 3 ladder lines each side); overlapping zones are merged into one.
  window  = 09:30 .. 09:30+W minutes.  p0 = the close of the last window minute.
  ABOVE   = the nearest zone fully above p0, BELOW = the nearest zone fully below p0. (Missing -> no trade.)
  near miss (filter q): the window's high came at least q of the way from the 09:30 open to ABOVE's low edge but did
            not touch it -> LONG setup. Mirror (low toward BELOW, no touch) -> SHORT setup. q = 0: no filter, both sides.
  LONG    : limit at BELOW's top edge; stop 2 ticks under the top edge of the next zone below BELOW; target = ABOVE's low.
  SHORT   : limit at ABOVE's low edge; stop 2 ticks over the low edge of the next zone above ABOVE; target = BELOW's top.
  Fill    = price trades 2 ticks through the limit, from the end of the window to 15:45. Both sides armed -> the first
            fill wins (one trade a day). Engine = ote_core.exit_trade (stop checked in the fill minute, stop first inside
            a minute). Flat 15:45. Cost 1 pt (also shown at 2.25). Risk under 4 pt -> no trade.
Grid (9): W in 5 / 15 / 30 minutes x q in 0 / 0.5 / 0.75. Chosen on 2012-19 by t (>= 100 trades). Judged on 2020-26 ONCE.
NULL x 40: the same rule with all zones moved by one random +/-0.25-0.75 S per day (a ladder of the same shape and scale,
not the AVP's place). p = share of null runs whose 2020-26 t is at least the real one.
LEAD = 2020-26 t >= 2.5 AND avg R > 0 after 2.25 pt AND p <= 0.05 AND >= 5 of 7 years 2020-26 positive.

    python dfr\\avp_open_fail.py                     (~3-10 minutes)
    python dfr\\avp_open_fail.py --day 2026-12-01    (one day, every number, to compare with the chart)
    python dfr\\avp_open_fail.py --minrr 2           (second and LAST variant: only 1:2-or-better setups, like the trade)

RESULT 1 (user's PC, 2026-12-01, data to 2026-11-27): every setting negative in 2012-19; chosen W30 q.5 -> 2020-26 +0.018R
  t 0.39, 0.000R at 2.25 pt, shifted-zone null p 0.28. No edge as a plain rule.
RESULT 2 (--minrr 2): chosen W30 q.5 -> 2020-26 n 98, +0.095R, win 35.7%, t 0.51, +0.057R at 2.25 pt, null p 0.40,
  4/7 years up. No edge. Mechanical version closed; the user's discretion is tested live in avp_journal.csv.
"""
import sys, numpy as np, pandas as pd
import tb_pda as TB
import ote_core as K

TICK, EOD, OPEN, MIN_RISK, NNULL = 0.25, 1305, 930, 4.0, 40
MIN_RR = 0.0                      # --minrr 2: only setups whose target is >= 2R away (the user's 1:2)
WS, QS = (5, 15, 30), (0.0, 0.5, 0.75)


def merged(s, off=0.0):
    """the day's zones as sorted, non-overlapping (lo, hi)."""
    Z = sorted((a + off, b + off) for _, a, b in TB.avp_zones(s))
    out = [list(Z[0])]
    for a, b in Z[1:]:
        if a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [tuple(z) for z in out]


def plan(s, W, q, off=0.0):
    """-> list of armed sides [(d, entry, stop, target)] or [] (no setup)."""
    Z = merged(s, off); j0 = OPEN + W
    h, l, c, o = s["h"], s["l"], s["c"], s["o"]
    p0, o0 = float(c[j0 - 1]), float(o[OPEN])
    hi, lo = float(h[OPEN:j0].max()), float(l[OPEN:j0].min())
    up = [k for k, z in enumerate(Z) if z[0] > p0]; dn = [k for k, z in enumerate(Z) if z[1] < p0]
    if not up or not dn: return []
    a, b = up[0], dn[-1]; A, B = Z[a], Z[b]
    out = []
    # LONG: the open ran toward A and failed (q = 0: no condition)
    miss_up = hi < A[0] and (q == 0 or (A[0] > o0 and hi - o0 >= q * (A[0] - o0)))
    if miss_up and b >= 1:
        e, st, tp = B[1], Z[b - 1][1] - 2 * TICK, A[0]
        if e - st >= MIN_RISK and (tp - e) >= MIN_RR * (e - st): out.append((1, e, st, tp))
    miss_dn = lo > B[1] and (q == 0 or (B[1] < o0 and o0 - lo >= q * (o0 - B[1])))
    if miss_dn and a + 1 < len(Z):
        e, st, tp = A[0], Z[a + 1][0] + 2 * TICK, B[1]
        if st - e >= MIN_RISK and (e - tp) >= MIN_RR * (st - e): out.append((-1, e, st, tp))
    return out


def trade(s, W, q, off=0.0, cost=1.0):
    """-> (R after cost, pts after cost, planned R:R, d, fill minute) or None."""
    P = plan(s, W, q, off)
    if not P: return None
    h, l, j0 = s["h"], s["l"], OPEN + W
    fills = []
    for d, e, st, tp in P:
        x = np.flatnonzero(l[j0:EOD] <= e - 2 * TICK) if d == 1 else np.flatnonzero(h[j0:EOD] >= e + 2 * TICK)
        if len(x): fills.append((j0 + int(x[0]), d, e, st, tp))
    if not fills: return None
    fills.sort()
    if len(fills) == 2 and fills[0][0] == fills[1][0]: return None          # both in one minute: order unknown
    j, d, e, st, tp = fills[0]
    pts, _ = K.exit_trade(s, j, d, e, st, tp, EOD)
    risk = abs(e - st)
    return (pts - cost) / risk, pts - cost, abs(tp - e) / risk, d, j


def run(S, idx, W, q, offs=None, cost=1.0):
    rows = []
    for i in idx:
        r = trade(S[i], W, q, 0.0 if offs is None else offs[i], cost)
        if r: rows.append((S[i]["d"], S[i]["d"].year) + r)
    return pd.DataFrame(rows, columns=["day", "year", "R", "pts", "rr", "d", "j"])


def stat(D, y0, y1):
    x = D[(D.year >= y0) & (D.year <= y1)]
    if len(x) < 10: return dict(n=len(x), R=np.nan, win=np.nan, t=np.nan, pts=np.nan, rr=np.nan)
    r = x.R
    return dict(n=len(x), R=float(r.mean()), win=100 * float((r > 0).mean()), t=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))),
                pts=float(x.pts.mean()), rr=float(x.rr.mean()))


def fmt(a): return f"{a['n']:5d} {a['R']:+7.3f} {a['win']:5.1f} {a['rr']:5.2f} {a['pts']:+8.2f} {a['t']:6.2f}"


def load_all():
    from dfr_zones import load
    S = load()
    try: R = TB.rolls(S)
    except SystemExit: R = {}; print("(no NQ_rolls.json: zones not back-adjusted on roll days)")
    TB.prep(S, R); return S


def day_trace(S, date):
    k = next((i for i, s in enumerate(S) if str(s["d"].date()) == date), None)
    if k is None: raise SystemExit(f"{date} is not in the data (last day {S[-1]['d'].date()})")
    s = S[k]
    print(f"{date}: open {s['o'][OPEN]:.2f}   zones (lo-hi): " + "  ".join(f"{a:.2f}-{b:.2f}" for a, b in merged(s)))
    for W in WS:
        for q in QS:
            print(f"  W {W:2d} q {q:.2f}: plan {[(d, round(e, 2), round(st, 2), round(tp, 2)) for d, e, st, tp in plan(s, W, q)]}"
                  f"  -> {trade(s, W, q)}")


if __name__ == "__main__":
    if "--minrr" in sys.argv: MIN_RR = float(sys.argv[sys.argv.index("--minrr") + 1]); print(f"ONLY setups with target >= {MIN_RR}R")
    S = load_all()
    if "--day" in sys.argv: day_trace(S, sys.argv[sys.argv.index("--day") + 1]); raise SystemExit
    idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    print(f"{len(idx)} sessions. AVP open-fail, cost 1 pt.  cols: n  avgR  win%  plannedRR  pts/trade  t\n")
    print("  W   q   |            2012-19                    |            2020-26")
    best, G = None, {}
    for W in WS:
        for q in QS:
            D = run(S, idx, W, q); a, b = stat(D, 2012, 2019), stat(D, 2020, 2026); G[(W, q)] = D
            print(f" {W:3d} {q:.2f} | {fmt(a)} | {fmt(b)}")
            if a["n"] >= 100 and not np.isnan(a["t"]) and (best is None or a["t"] > best[2]): best = (W, q, a["t"])
    if best is None: raise SystemExit("no setting has 100 trades in 2012-19")
    W, q, _ = best; D = G[(W, q)]
    real = stat(D, 2020, 2026); c2 = stat(run(S, idx, W, q, cost=2.25), 2020, 2026)
    print(f"\nCHOSEN on 2012-19: W {W} q {q}.  2020-26: n {real['n']}  avg R {real['R']:+.3f}  win {real['win']:.1f}%  t {real['t']:.2f}"
          f"   | at 2.25 pt cost: avg R {c2['R']:+.3f}  t {c2['t']:.2f}")
    print(" longs / shorts 2020-26: " + "  ".join(f"{'long' if d == 1 else 'short'} n {len(g)} R {g.R.mean():+.3f}"
                                               for d, g in D[D.year >= 2020].groupby("d")))
    y = D.groupby("year").R.agg(["count", "mean", "sum"])
    print(" year:  " + "  ".join(f"{yr}:{r['sum']:+.1f}R({int(r['count'])})" for yr, r in y.iterrows()))
    pos = int((y.loc[y.index >= 2020, "sum"] > 0).sum()); ny = int((y.index >= 2020).sum())
    print(f"\nNULL x {NNULL} (all zones moved +/-0.25-0.75 S per day) ...", flush=True)
    nt = []
    for r in range(NNULL):
        rng = np.random.default_rng(500 + r)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        nt.append(stat(run(S, idx, W, q, offs), 2020, 2026)["t"])
    nt = np.array([x for x in nt if not np.isnan(x)]); p = float((nt >= real["t"]).mean())
    print(f"   null 2020-26 t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real['t']:+.2f}   ->  p = {p:.2f}")
    print(f"   2020-26 years positive: {pos}/{ny}")
    ok = real["t"] >= 2.5 and c2["R"] > 0 and p <= 0.05 and pos >= 5
    print("VERDICT: " + ("LEAD - the open-fail at AVP zones beats its shifted twins -> build sizing / prop sim next" if ok else
                        "NOT YET - fails: " + ", ".join(k for k, v in [("t<2.5", real["t"] < 2.5), ("R<=0 at 2.25pt", c2["R"] <= 0),
                                                                    ("p>0.05", p > 0.05), ("<5 years up", pos < 5)] if v)))
