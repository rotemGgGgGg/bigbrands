"""Time-based PDA x AVP zones (the user's theory, Sav FX 'Time based PDA', Focus Mode = Day, Weeks Lookback 200).
User's trades: 2026-10-20 (Tue, long from the green AVP zone) and 2026-10-21 (Wed, long 01:30 at 29,854.75 where a red AVP
zone half-overlapped the lower wick of the Wednesday 2026-07-08 candle; stop 29,693.25 below that candle zone; target
30,077.25 = the next time-based level above; R:R 1.37).

Rules, fixed before the run:
  1. Matching candles ('blue'): daily candles (18:00-17:00 session) with the SAME WEEKDAY as today, inside the lookback:
     '200w' (the indicator setting) or '52w'. (On the chart every Wednesday is blue - checked on the daily screenshot.)
  2. Each matching candle gives two zones: upper wick [max(o,c), h] and lower wick [l, min(o,c)].
     A wick smaller than 2 pt counts as 'no wick' -> the zone is the body plus that wick.
  3. A LONG only comes from the UPPER wick of a candle below price, a SHORT only from the LOWER wick of a candle above
     (the user's rule; no wick -> the body). The target of a long is the next LOWER wick above (and the mirror).
     At the START (18:00 session open, or 09:30), among those zones fully below or above price (price sits inside some
     wick almost every day with 200 weeks of candles): 'near' = the closest one; 'cluster' = the closest one whose near
     edge has another candle's near edge within 10 pt (Jun 10 + Jul 8 in the 2026-10-21 trade).
     Zone below -> long, above -> short.
  4. Only if an AVP zone (blue = prev close +/-0.15%, ladders = VWAP +/- k*S, half-height 0.1*S) overlaps that zone.
     Entry 'avp' = limit at the near edge of the overlap; 'zone' = limit at the near edge of the time-based zone.
     Filled only if price trades 2 ticks through, from the start until 15:45. Engine = ote_core.exit_trade (stop checked
     in the fill minute, no target in the fill minute, stop before target inside a minute). One trade per day. Flat 15:45.
     Cost 1 pt.
  5. Stop: 'candle' = 2 ticks beyond the far edge of the time-based zone; 'avp' = 2 ticks beyond the far edge of the AVP
     zone. Never closer than 8 pt.
  6. Target: 'next' = the near edge of the next time-based zone in the trade direction (none -> hold to 15:45);
     'next1R' = the first such level at least 1R away; also 2R / 3R / 15:45.
Prices are BACK-ADJUSTED like the user's TradingView chart (B-ADJ): the data is raw NQ.v.0, so at every quarterly roll
the real gap (new contract - old contract at 17:00, from multi/databento_rolls.py) is added to every older candle, and
to C and M (the AVP inputs) on the roll day.
Without it a July candle would sit ~250 pt away from where the indicator draws it.
Controls (the same code, one thing changed):
  OTHER DAYS - matching candles from each of the 4 OTHER weekdays (mean of the 4). Tests 'time based'.
  NO AVP     - the same trade without the AVP overlap condition. Tests the AVP part.
Choose on 2020-23, judge 2024-26 once. ALIVE = 2024-26 daily t >= 3.0 AND real beats both controls in 2024-26.

    python dfr\tb_pda.py                     (~5-10 minutes)
    python dfr\tb_pda.py --day 2026-10-21    (one day, every number, to compare with the chart)
"""
import sys, itertools, numpy as np, pandas as pd
import ote_core as K

TICK, COST, MIN_STOP, WICK, EOD, HP = 0.25, 1.0, 8.0, 2.0, 1305, 0.0015
LBS, STARTS, ENTRIES, PICKS = ("200w", "52w"), ("18:00", "09:30"), ("avp", "zone"), ("near", "cluster")
CLUSTER = 10.0
STOPS, TGTS = ("candle", "avp"), ("next", "next1R", "2R", "3R", "15:45")
START_MIN = {"18:00": 0, "09:30": 930}


def avp_zones(s):
    C, M, Sx = s["C"], s["M"], s["Sx"]; H = HP * C; h = 0.1 * Sx
    z = [("blue", C - H, C + H)]
    for k in (1, 2, 3): z += [(f"+{k}", M + k * Sx - h, M + k * Sx + h), (f"-{k}", M - k * Sx - h, M - k * Sx + h)]
    return z


def candle(s):
    """daily OHLC of a session (18:00-17:00)."""
    return float(s["o"][0]), float(s["h"].max()), float(s["l"].min()), float(s["c"][-1])


def candle_zones(o, h, l, c):
    top, bot = max(o, c), min(o, c)
    up = (top, h) if h - top >= WICK else (bot, h)
    dn = (l, bot) if bot - l >= WICK else (l, top)
    return [up, dn]


def rolls(S):
    """-> {session index: gap} from $EDGE_DATA/databento/NQ_rolls.json (multi/databento_rolls.py: the real spread between
    the old and the new contract at 17:00 before NQ.v.0 switches). Guessing from 1-minute gaps does not work: a weekend
    gap looks the same as a roll (it found 'rolls' of -394 on a Monday)."""
    import os, json
    from dfr_zones import DATA, SYMBOL
    f = DATA + f"databento/{SYMBOL}_rolls.json"
    if not os.path.exists(f):
        raise SystemExit(f"missing {f}\nrun first:  python multi\\databento_rolls.py   (shows the price)  then  --yes")
    G = json.load(open(f)); pos = {str(s["d"].date()): k for k, s in enumerate(S)}
    return {pos[d]: g for d, g in G.items() if d in pos}


def prep(S, R=None):
    """daily candles, back-adjustment and the raw zones, once. R = {session index: roll gap} (None = from the file,
    {} = no adjustment). S[k]['G'] = sum of the roll gaps up to session k."""
    R = rolls(S) if R is None else R; G = 0.0
    for k, s in enumerate(S):
        if k in R:
            G += R[k]; s["C"] = s["C"] + R[k]; s["M"] = s["M"] + R[k]      # AVP inputs come from the old contract
        s["G"], s["roll"] = G, R.get(k)
        if "zones" not in s: s["zones"] = candle_zones(*candle(s))


def zones_of(S, k, i):
    """the zones of candle k as the chart shows them on day i (back-adjusted to day i's contract)."""
    a = S[i]["G"] - S[k]["G"]
    return [(lo + a, hi + a) for lo, hi in S[k]["zones"]]


def matching(S, i, lb, wd):
    """indices of earlier sessions with weekday wd inside the lookback ('200w', '52w' or '5c' = the last 5)."""
    d0 = S[i]["d"]; out = []
    lim = None if lb.endswith("c") else d0 - pd.Timedelta(weeks=int(lb[:-1]))
    for k in range(i - 1, -1, -1):
        if lim is not None and S[k]["d"] < lim: break
        if S[k]["d"].weekday() == wd: out.append(k)
        if lb.endswith("c") and len(out) == int(lb[:-1]): break
    return out


def pick_zone(Z, p0, pick):
    """-> (candle index, zone) or None. Only zones fully below or fully above price count (on the chart price sits
    inside some wick almost every day with 200 weeks of candles). 'near' = the closest such zone. 'cluster' = the
    closest zone whose near edge has the near edge of ANOTHER candle's zone within CLUSTER pt on the same side
    (the 2026-10-21 trade: Jun 10 high 29,854.00 and Jul 8 high 29,848.75)."""
    side = [(k, z, 1 if z[1] < p0 else -1) for k, z, kind in Z if not (z[0] <= p0 <= z[1])
            and ((z[1] < p0 and kind == "up") or (z[0] > p0 and kind == "dn"))]   # long: upper wicks below, short: lower wicks above
    edge = lambda z, d: z[1] if d == 1 else z[0]
    if pick == "cluster":                                            # sorted by near edge: only neighbours within 10 pt
        keep = []
        for dd in (1, -1):
            x = sorted(((edge(z, d), k, z, d) for k, z, d in side if d == dd), key=lambda r: r[0])
            for q, (e0, k, z, d) in enumerate(x):
                ok = False
                for r in range(q - 1, -1, -1):
                    if e0 - x[r][0] > CLUSTER: break
                    if x[r][1] != k: ok = True; break
                if not ok:
                    for r in range(q + 1, len(x)):
                        if x[r][0] - e0 > CLUSTER: break
                        if x[r][1] != k: ok = True; break
                if ok: keep.append((k, z, d))
        side = keep
    if not side: return None
    k, z, _ = min(side, key=lambda x: abs(p0 - edge(x[1], x[2])))
    return k, z


def plan(S, i, lb, wd, start="18:00", entry="avp", use_avp=True, pick="near"):
    """-> dict with the setup of day i, or None. Everything is known at the start minute."""
    s = S[i]; m = matching(S, i, lb, wd)
    if not m: return None
    Z = [(k, z, kind) for k in m for z, kind in zip(zones_of(S, k, i), ("up", "dn"))]
    j0 = START_MIN[start]; p0 = float(s["o"][0]) if j0 == 0 else float(s["c"][j0 - 1])
    kz = pick_zone(Z, p0, pick)
    if kz is None: return None
    k0, z0 = kz
    d = 1 if z0[1] < p0 else -1
    near = z0[1] if d == 1 else z0[0]; far = z0[0] if d == 1 else z0[1]
    n, avp_far, e = None, None, near
    if use_avp:
        ov = [(nm, max(a, z0[0]), min(b, z0[1]), a, b) for nm, a, b in avp_zones(s) if a <= z0[1] and b >= z0[0]]
        if not ov: return None
        nm, lo, hi, a, b = max(ov, key=lambda x: x[2]) if d == 1 else min(ov, key=lambda x: x[1])
        n, avp_far = nm, (a if d == 1 else b)
        if entry == "avp": e = hi if d == 1 else lo
    nxt = (sorted(z[0] for _, z, kind in Z if kind == "dn" and z[0] > near) if d == 1     # long target: next LOWER wick above
           else sorted((z[1] for _, z, kind in Z if kind == "up" and z[1] < near), reverse=True))
    return dict(d=d, e=e, far=far, avp=n, avp_far=avp_far, src=k0, zone=z0, p0=p0, j0=j0, levels=nxt, nxt=nxt[0] if nxt else None)


def trade(s, P, stop, tgt):
    """-> (R after cost, risk pts, fill minute) or None if no fill. The limit rests from the start minute."""
    d, e = P["d"], P["e"]
    base = P["far"] if stop == "candle" or P["avp_far"] is None else P["avp_far"]
    st = base - d * 2 * TICK
    if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
    risk = abs(e - st)
    h, l, j0 = s["h"], s["l"], P["j0"]
    hit = np.flatnonzero(l[j0:EOD] <= e - 2 * TICK) if d == 1 else np.flatnonzero(h[j0:EOD] >= e + 2 * TICK)
    if not len(hit): return None
    j = j0 + int(hit[0])
    if tgt == "next": tp = P["nxt"]
    elif tgt == "next1R": tp = next((x for x in P["levels"] if d * (x - e) >= risk), None)
    elif tgt == "15:45": tp = None
    else: tp = e + d * float(tgt[:-1]) * risk
    if tp is not None and d * (tp - e) <= 0: tp = None
    pts, _ = K.exit_trade(s, j, d, e, st, tp, EOD)
    return (pts - COST) / risk, risk, j


def collect(S, idx, lb, start, entry, mode, pick="near"):
    """day -> list of plans (one for real / noavp, four for other)."""
    out = {}
    for i in idx:
        wd = S[i]["d"].weekday()
        wds = [wd] if mode != "other" else [w for w in range(5) if w != wd]
        out[i] = [P for w in wds for P in [plan(S, i, lb, w, start, entry, use_avp=(mode != "noavp"), pick=pick)] if P]
    return out


def run(S, plans, stop, tgt):
    rows = []
    for i, Ps in plans.items():
        rs = [r[0] for P in Ps for r in [trade(S[i], P, stop, tgt)] if r]
        if rs: rows.append((S[i]["d"], float(np.mean(rs))))
    return rows


def st(rows, a, b):
    x = [(d, r) for d, r in rows if a <= d.year <= b]
    if len(x) < 20: return len(x), np.nan, np.nan, np.nan
    r = np.array([v for _, v in x]); df = pd.Series(r).groupby([d for d, _ in x]).sum()
    return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


def hm(j): return f"{(18 * 60 + j) // 60 % 24:02d}:{(18 * 60 + j) % 60:02d}"


def day_trace(S, date):
    i = next((k for k, s in enumerate(S) if str(s["d"].date()) == date), None)
    if i is None: raise SystemExit(f"{date} not in the data")
    s = S[i]; wd = s["d"].weekday()
    print(f"{date} ({s['d'].day_name()}): open 18:00 = {s['o'][0]:.2f}, price 09:30 = {s['c'][929]:.2f}   (raw NQ data; MNQ1! can differ by the roll)")
    print("AVP zones: " + "  ".join(f"{n} {a:.2f}-{b:.2f}" for n, a, b in avp_zones(s)))
    rl = [f"{S[k]['d'].date()} {S[k]['roll']:+.2f}" for k in range(i + 1) if S[k].get("roll") is not None][-4:]
    print("last rolls (gap added to older candles): " + "  ".join(rl))
    if "--show" in sys.argv:
        for ds in sys.argv[sys.argv.index("--show") + 1:]:
            k = next((k for k, x in enumerate(S) if str(x["d"].date()) == ds), None)
            if k is None or k >= i: print(f"  --show {ds}: not an earlier session in the data"); continue
            (u0, u1), (d0, d1) = zones_of(S, k, i)
            print(f"  {ds} ({S[k]['d'].day_name()}) as the chart shows it on {date}: upper {u0:.2f}-{u1:.2f}   lower {d0:.2f}-{d1:.2f}")
    for lb, start in itertools.product(LBS, STARTS):
        m = matching(S, i, lb, wd); j0 = START_MIN[start]; p0 = float(s["o"][0]) if j0 == 0 else float(s["c"][j0 - 1])
        dz = lambda z: 0.0 if z[0] <= p0 <= z[1] else min(abs(p0 - z[0]), abs(p0 - z[1]))
        Z = sorted(((dz(z), k, z) for k in m for z in zones_of(S, k, i)), key=lambda x: x[0])[:8]
        print(f"\nlookback {lb}, start {start}: {len(m)} matching candles. 8 closest zones to {p0:.2f} (0 = price inside it):")
        for dd, k, z in Z: print(f"   {S[k]['d'].date()}  {z[0]:.2f}-{z[1]:.2f}  ({dd:.1f} pt away)")
        for pick, entry in itertools.product(PICKS, ENTRIES):
            P = plan(S, i, lb, wd, start, entry, pick=pick)
            if not P: print(f"   pick {pick}, entry {entry}: no setup (no zone outside price, or no AVP zone overlaps it)"); continue
            print(f"   pick {pick}, entry {entry}: zone {P['zone'][0]:.2f}-{P['zone'][1]:.2f} ({S[P['src']]['d'].date()}), {'LONG' if P['d'] == 1 else 'SHORT'}, "
                  f"AVP {P['avp']}, limit {P['e']:.2f}, next time-based level {P['nxt']}")
            for sp, tg in itertools.product(STOPS, TGTS):
                r = trade(s, P, sp, tg)
                print(f"      stop {sp:6} target {tg:5}: " + ("no fill" if r is None else f"filled {hm(r[2])}, {r[0]:+.2f}R (risk {r[1]:.1f} pt)"))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); prep(S)
    if "--day" in sys.argv: day_trace(S, sys.argv[sys.argv.index("--day") + 1]); raise SystemExit
    idx = [k for k, s in enumerate(S) if s["d"].year >= 2020 and S[k]["d"] - S[0]["d"] > pd.Timedelta(weeks=200)]
    print("                                              |      REAL 2020-23       |      REAL 2024-26       | OTHER DAYS 24-26 | NO AVP 24-26")
    print(" pick    lookback start entry stop   target   |   n  win%   avgR    t   |   n  win%   avgR    t   |   avgR    t      |   avgR    t")
    best = None
    for pick, lb, start, entry in itertools.product(PICKS, LBS, STARTS, ENTRIES):
        PR, PO, PN = (collect(S, idx, lb, start, entry, m, pick) for m in ("real", "other", "noavp"))
        for sp, tg in itertools.product(STOPS, TGTS):
            R, O, N = run(S, PR, sp, tg), run(S, PO, sp, tg), run(S, PN, sp, tg)
            a, b, o, n = st(R, 2020, 2023), st(R, 2024, 2026), st(O, 2024, 2026), st(N, 2024, 2026)
            print(f" {pick:7} {lb:8} {start:5} {entry:5} {sp:6} {tg:7}  | {a[0]:4d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:4d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} |"
                  f" {o[2]:+.3f} {o[3]:5.2f}    | {n[2]:+.3f} {n[3]:5.2f}", flush=True)
            if a[0] >= 100 and not np.isnan(a[3]) and (best is None or a[3] > best[0][3]): best = (a, b, o, n, (pick, lb, start, entry, sp, tg))
    if best is None: raise SystemExit("\nno setting has 100 trades in 2020-23")
    a, b, o, n, key = best
    alive = b[3] >= 3.0 and b[2] > o[2] and b[2] > n[2]
    print(f"\nCHOSEN on 2020-23: pick {key[0]}, lookback {key[1]}, start {key[2]}, entry {key[3]}, stop {key[4]}, target {key[5]} (t {a[3]:.2f})")
    print(f"JUDGED on 2024-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | other weekdays {o[2]:+.3f}R | no AVP {n[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - next step ES/YM with the same rules" if alive else "DEAD"))
