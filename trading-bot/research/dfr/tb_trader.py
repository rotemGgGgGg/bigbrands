"""LOOP round 1 - Time-based PDA traded the way a discretionary trader trades it (not as a blind limit order).

What tb_pda.py did NOT do, and a trader does:
  1. WAITS FOR A REACTION. No limit order. Price must come into a time-based wick zone and a 5-minute candle must CLOSE
     back out of it (long: came from above, low inside the zone, close above it). Entry at that close; stop 2 ticks
     below the reaction low (never < 8 pt).
  2. TRADES ANY ZONE REACHED DURING THE DAY, not only the one picked at the start.
  3. WANTS CONFLUENCE. score = how many different same-weekday candles have a zone the reaction candle tagged and held.
     'avp' = an AVP zone overlaps the tag too.
  4. TRADES ONLY IN ITS HOURS: 'lon' 01:30-04:00, 'ny' 09:30-11:30, 'all' 01:00-15:00.
  5. RESPECTS THE DAY'S SIDE ('bias'): long only above yesterday's close (blue), short only below - or 'none'.
  Zones (the user's rule, as in tb_pda): same-weekday daily candles, 200 weeks back, back-adjusted. LONG from UPPER wicks
  (below price), SHORT from LOWER wicks (above). Target 'next' = the next opposite wick at least 1R away (the user's
  'next time-based level'), or 2R / 3R / 15:45. First signal of the day that passes the filters; flat 15:45; cost 1 pt.
  3 scores x 2 avp x 3 windows x 2 bias x 4 targets = 144 combinations.
CONTROL 'other weekday': the same code with the zones of a RANDOM OTHER weekday. If the real weekday is not clearly
better, 'time-based' adds nothing - the reaction alone does the work.
Choose on 2012-19 (>= 100 trades), judge 2020-26 once. ALIVE = 2020-26 t >= 2.5 and above the control.

    python dfr\\tb_trader.py                      (~5-15 minutes)
    python dfr\\tb_trader.py --day 2026-10-21     (every reaction signal of one day, to compare with the chart)
"""
import itertools, numpy as np, pandas as pd
import ote_core as K
import tb_pda as TB

TICK, COST, MIN_STOP, EOD, TOL = 0.25, 1.0, 8.0, 1305, 2.0
SCORES, AVPS, WINS, BIAS, TGTS = (1, 2, 3), ("any", "need"), ("lon", "ny", "all"), ("none", "with"), ("next", "2R", "3R", "15:45")
WIN = {"lon": (90, 120), "ny": (186, 210), "all": (84, 252)}            # 5-min bar index: 0 = 18:00


def day_zones(S, i, wd, lb="200w", min_age=0):
    """-> arrays (lo, hi, kind +1 = upper wick, src candle) of the same-weekday zones, back-adjusted to day i.
    min_age: skip candles younger than this many calendar days (controls: other weekdays use min_age 5, so their
    youngest candle is 5-9 days old like the real weekday's 7 - otherwise the control gets yesterday's candle)."""
    lo, hi, kd, src = [], [], [], []
    for k in TB.matching(S, i, lb, wd):
        if (S[i]["d"] - S[k]["d"]).days < min_age: continue
        for (a, b), kind in zip(TB.zones_of(S, k, i), (1, -1)):
            lo.append(a); hi.append(b); kd.append(kind); src.append(k)
    return np.array(lo), np.array(hi), np.array(kd), np.array(src)


def signals(s, Z):
    """-> list of (bar, d, score, avp, entry, stop, levels) - every 5-min reaction at a time-based zone, any time."""
    lo, hi, kd, src = Z
    if not len(lo): return []
    O = s["o"][0::5].astype(float); H = s["h"].reshape(276, 5).max(1); L = s["l"].reshape(276, 5).min(1); C = s["c"][4::5].astype(float)
    A = TB.avp_zones(s); out = []
    for b in range(WIN["all"][0], WIN["all"][1]):
        for d in (1, -1):
            m = kd == d                                                  # long: upper wicks, short: lower wicks
            if d == 1: tag = m & (C[b - 1] > hi) & (L[b] <= hi) & (L[b] >= lo - TOL) & (C[b] > hi)
            else:      tag = m & (C[b - 1] < lo) & (H[b] >= lo) & (H[b] <= hi + TOL) & (C[b] < lo)
            if not tag.any(): continue
            score = len(set(src[tag].tolist()))
            zl, zh = lo[tag].min(), hi[tag].max()
            avp = any(a <= zh and bb >= zl for _, a, bb in A)
            e = float(C[b]); st = (L[b] - 2 * TICK) if d == 1 else (H[b] + 2 * TICK)
            if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
            lev = np.sort(lo[(kd == -1) & (lo > e)]) if d == 1 else -np.sort(-hi[(kd == 1) & (hi < e)])
            out.append((b, d, score, avp, e, st, lev))
    return out


def take(s, sig, score, avp, win, bias, tgt):
    """first signal passing the filters -> R after cost, or None."""
    w0, w1 = WIN[win]
    for b, d, sc, av, e, st, lev in sig:
        if not (w0 <= b < w1) or sc < score or (avp == "need" and not av): continue
        if bias == "with" and d * (e - float(s["C"])) <= 0: continue
        f = 5 * (b + 1)
        if f >= EOD: return None
        risk = abs(e - st)
        if tgt == "next": tp = next((x for x in lev if abs(x - e) >= risk), None)
        elif tgt == "15:45": tp = None
        else: tp = e + d * float(tgt[:-1]) * risk
        pts, _ = K.exit_trade(s, f, d, e, st, tp, EOD)
        return (pts - COST) / risk
    return None


def stat(rows, a, b):
    x = [r for y, r in rows if a <= y <= b]
    if len(x) < 30: return len(x), np.nan, np.nan, np.nan
    r = np.array(x); return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(r.mean() / r.std(ddof=1) * np.sqrt(len(r)))


def factory(S, idx, SIG):
    res = {}
    for combo in itertools.product(SCORES, AVPS, WINS, BIAS, TGTS):
        rows = [(S[i]["d"].year, r) for i in idx for r in [take(S[i], SIG[i], *combo)] if r is not None]
        res[combo] = (stat(rows, 2012, 2019), stat(rows, 2020, 2026))
    return res


def day_trace(S, date):
    """every reaction signal of one day, in NY time, with the candles behind it - to compare with the chart."""
    i = next((k for k, s in enumerate(S) if str(s["d"].date()) == date), None)
    if i is None: raise SystemExit(f"{date}: no session")
    s = S[i]; wd = s["d"].weekday(); Z = day_zones(S, i, wd)
    print(f"{date} ({s['d'].day_name()}): {len(Z[0])} zones from {len(set(Z[3].tolist()))} earlier {s['d'].day_name()}s (200 weeks), "
          f"yesterday's close {float(s['C']):.2f}")
    sig = signals(s, Z)
    if not sig: print("  no reaction signal today")
    for b, d, sc, av, e, st, lev in sig:
        t = 18 * 60 + 5 * b; hm = f"{t // 60 % 24:02d}:{t % 60:02d}"
        lo, hi, kd, src = Z
        L = s["l"][5 * b:5 * b + 5].min(); H = s["h"][5 * b:5 * b + 5].max()
        m = (kd == d) & ((hi >= L) & (lo <= L) if d == 1 else (lo <= H) & (hi >= H))
        cs = sorted({str(S[k]["d"].date()) for k in src[m]})
        nx = next((x for x in lev if abs(x - e) >= abs(e - st)), None)
        print(f"  {hm}  {'LONG ' if d == 1 else 'SHORT'} at {e:.2f}  stop {st:.2f}  score {sc}  AVP {'yes' if av else 'no '}"
              f"  next level >= 1R: {'%.2f' % nx if nx is not None else 'none'}  candles: {', '.join(cs[:4])}")


if __name__ == "__main__":
    import sys
    from dfr_zones import load
    S = load(); TB.prep(S)
    if "--day" in sys.argv: day_trace(S, sys.argv[sys.argv.index("--day") + 1]); raise SystemExit
    idx = [i for i, s in enumerate(S) if s["d"].year >= 2012]
    rng = np.random.default_rng(21)
    print(f"{len(idx)} sessions. Signals (real weekday and a random other weekday) ...", flush=True)
    SR, SC = {}, {}
    for q, i in enumerate(idx):
        wd = S[i]["d"].weekday()
        SR[i] = signals(S[i], day_zones(S, i, wd))
        SC[i] = signals(S[i], day_zones(S, i, int(rng.choice([w for w in range(5) if w != wd])), min_age=5))
        if q % 500 == 0: print(f"  {q}/{len(idx)}", flush=True)
    R, Cn = factory(S, idx, SR), factory(S, idx, SC)
    print("\n score avp  win bias  tgt   |  2012-19: n  win%   avgR    t  |  2020-26: n  win%   avgR    t  | other weekday 20-26")
    ok = lambda X, k: X[k][0][3] if X[k][0][0] >= 100 and not np.isnan(X[k][0][3]) else -99
    top = sorted(R, key=lambda k: -ok(R, k))[:25]
    for k in top:
        a, b = R[k]; c = Cn[k][1]
        print(f"   {k[0]}   {k[1]:4} {k[2]:3} {k[3]:4} {k[4]:5} | {a[0]:6d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:6d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} |"
              f" {c[2]:+.3f} t {c[3]:5.2f}")
    both = lambda X: sum(1 for v in X.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
    print(f"\ncombos with t >= 2 in BOTH periods: REAL {both(R)} vs OTHER WEEKDAY {both(Cn)}")
    k = top[0]; a, b = R[k]; c = Cn[k][1]
    alive = b[3] >= 2.5 and b[2] > np.nan_to_num(c[2], nan=-9)
    print(f"CHOSEN on 2012-19: {k} (t {a[3]:.2f})\nJUDGED on 2020-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | other weekday {c[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - time-based zones + reaction is a candidate" if alive else "NO EDGE in round 1"))
