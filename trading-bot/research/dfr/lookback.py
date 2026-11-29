"""Lookback cycles x AVP zones (the user's 'look back' time theory).

You set a time T (09:30). The indicator marks the 5-minute candle at T and the candles of the connected cycles BEFORE it:
T - n x cycle, cycle in 90m / 3h / 6h / 12h / 24h (24h = the strongest: the same clock time on earlier days), as far back
as the lookback limit (24h, 3 days, 7 days). Times are clock times (a mark that falls in the 17:00-18:00 break or on a
weekend does not exist).
Levels = the user's wick rule: a candle BELOW price gives its UPPER wick (we come down onto it -> long), a candle ABOVE
price its LOWER wick (-> short); a wick under 2 pt -> the body. Earlier contracts are back-adjusted like B-ADJ.
Proximity: the closest / 2nd / 3rd closest such zone to price at T.

Roles (all tested, the user asked for 'entry' and 'all'):
  entry      - limit at the near edge of the lookback zone, stop 2 ticks beyond its far edge
  entry+avp  - the same, only if an AVP zone overlaps it; limit at the near edge of the overlap
  stop       - limit at the nearest AVP zone (blue = prev close +/-0.15%, ladders VWAP +/- k*S), stop 2 ticks beyond the
               nearest lookback zone BEHIND the entry ('where we get stopped')
  target     - limit at the nearest AVP zone, stop beyond the AVP zone, target = the chosen lookback zone ahead
Targets (entry roles): 2R / 3R / 'next' (next opposite-wick lookback zone ahead) / 15:45; stop role: 2R / 3R.
Engine: tb_pda.trade -> ote_core.exit_trade (fill needs 2 ticks through, stop checked in the fill minute, no target in
the fill minute, stop before target, flat 15:45, cost 1 pt, stop never closer than 8 pt). One trade per day.
CONTROL 'shifted': every mark moved by a random 25-65 minutes (same number of marks) - if that is as good, the cycles
add nothing. CONTROL 'no AVP' for entry+avp. Choose on 2020-23, judge 2024-26 once.
ALIVE = 2024-26 daily t >= 3.0 AND better than the shifted control (and than no-AVP for entry+avp).

    python dfr\\lookback.py                         (~5-15 minutes)
    python dfr\\lookback.py --day 2026-10-21        (marks and zones of one day, to compare with the indicator)
"""
import sys, itertools, numpy as np, pandas as pd
import tb_pda as TB

TICK, ANCHOR = 0.25, 930                                   # session minute of 09:30
CYCLES = {"24h": (1440,), "12h": (720,), "all": (90, 180, 360, 720, 1440)}
LOOKS = {"24h": 1440, "3d": 4320, "7d": 10080}
PROX = (1, 2, 3)


def offsets(cyc, look):
    """minutes back from T of the marked candles."""
    return sorted({n * c for c in CYCLES[cyc] for n in range(1, look // c + 1)})


def index_bars(S):
    """{absolute clock minute of a 5-minute bar start: (session, bar)}; session k starts 18:00 the day before its date."""
    ix = {}
    for k, s in enumerate(S):
        t0 = int((s["d"] - pd.Timedelta(hours=6)).value // 60_000_000_000)
        s["t0"] = t0
        for b in range(276): ix[t0 + 5 * b] = (k, b)
    return ix


def bar5(s, b):
    m = 5 * b
    return float(s["o"][m]), float(s["h"][m:m + 5].max()), float(s["l"][m:m + 5].min()), float(s["c"][m + 4])


def marks(S, ix, i, offs, shift=None):
    """-> [(k, b)] of the marked candles before T on day i (shift: random minutes added per mark, for the control)."""
    t = S[i]["t0"] + ANCHOR
    out = []
    for q, m in enumerate(offs):
        key = t - m + (0 if shift is None else int(shift[q]))
        key -= key % 5
        if key in ix and ix[key][0] <= i: out.append(ix[key])
    return out


def zones(S, i, mk):
    """user's wick rule, back-adjusted to day i: [(upper zone, 'up'), (lower zone, 'dn')] per marked candle."""
    out = []
    for k, b in mk:
        a = S[i]["G"] - S[k]["G"]
        for z, kind in zip(TB.candle_zones(*bar5(S[k], b)), ("up", "dn")):
            out.append(((z[0] + a, z[1] + a), kind))
    return out


def ranked(Z, p0):
    """zones a trade can come from, closest first: upper wicks fully below price (long), lower wicks fully above (short)."""
    c = [(p0 - z[1], z, 1) for z, kd in Z if kd == "up" and z[1] < p0] + [(z[0] - p0, z, -1) for z, kd in Z if kd == "dn" and z[0] > p0]
    return sorted(c, key=lambda x: x[0])


def plan(S, ix, i, role, cyc, look, prox, shift=None, use_avp=True):
    s = S[i]; p0 = float(s["c"][ANCHOR - 1])
    Z = zones(S, i, marks(S, ix, i, offsets(cyc, LOOKS[look]), shift))
    R = ranked(Z, p0)
    base = dict(j0=ANCHOR, avp_far=None, avp=None)
    if role in ("entry", "entry+avp"):
        if len(R) < prox: return None
        _, z, d = R[prox - 1]
        near, far = (z[1], z[0]) if d == 1 else (z[0], z[1])
        e, avp = near, None
        if role == "entry+avp" and use_avp:
            ov = [(n, max(a, z[0]), min(b, z[1])) for n, a, b in TB.avp_zones(s) if a <= z[1] and b >= z[0]]
            if not ov: return None
            n, lo, hi = max(ov, key=lambda x: x[2]) if d == 1 else min(ov, key=lambda x: x[1])
            e, avp = (hi if d == 1 else lo), n
        lv = sorted(zz[0] for zz, kd in Z if kd == "dn" and zz[0] > e) if d == 1 else sorted((zz[1] for zz, kd in Z if kd == "up" and zz[1] < e), reverse=True)
        return dict(base, d=d, e=e, far=far, zone=z, avp=avp, levels=lv, nxt=lv[0] if lv else None)
    # AVP entry: the nearest AVP zone fully below (long, limit at its top) or above (short, limit at its bottom)
    A = [(p0 - b, a, b, 1, n) for n, a, b in TB.avp_zones(s) if b < p0] + [(a - p0, a, b, -1, n) for n, a, b in TB.avp_zones(s) if a > p0]
    if not A: return None
    _, a, b, d, n = min(A)
    e = b if d == 1 else a
    if role == "stop":                                     # stop beyond the nearest lookback zone behind the entry
        beh = [z for z, kd in Z if (z[0] < e if d == 1 else z[1] > e)]     # includes a zone the entry sits inside
        if not beh: return None
        z = max(beh, key=lambda z: z[1]) if d == 1 else min(beh, key=lambda z: z[0])
        return dict(base, d=d, e=e, far=z[0] if d == 1 else z[1], zone=z, avp=n, levels=[], nxt=None)
    # target: the prox-th lookback zone ahead of the entry (the opposite wick: a long runs into LOWER wicks above it)
    ahead = [(z[0] - e, z) for z, kd in Z if kd == "dn" and z[0] > e] if d == 1 else [(e - z[1], z) for z, kd in Z if kd == "up" and z[1] < e]
    ahead.sort(key=lambda x: x[0])
    if len(ahead) < prox: return None
    z = ahead[prox - 1][1]
    return dict(base, d=d, e=e, far=a if d == 1 else b, zone=z, avp=n, levels=[], nxt=z[0] if d == 1 else z[1])


TGT = {"entry": ("2R", "3R", "next", "15:45"), "entry+avp": ("2R", "3R", "next", "15:45"), "stop": ("2R", "3R"), "target": ("next",)}


def run(S, ix, idx, role, cyc, look, prox, mode="real"):
    """-> {target: [(day, R)]}"""
    out = {t: [] for t in TGT[role]}
    for i in idx:
        sh = None
        if mode == "shifted":
            r = np.random.default_rng(i); n = len(offsets(cyc, LOOKS[look]))
            sh = r.choice([-1, 1], n) * r.uniform(25, 65, n)
        P = plan(S, ix, i, role, cyc, look, prox, sh, use_avp=(mode != "noavp"))
        if P is None: continue
        for t in TGT[role]:
            x = TB.trade(S[i], P, "candle", t)
            if x: out[t].append((S[i]["d"], x[0]))
    return out


def day_trace(S, ix, date):
    i = next((k for k, s in enumerate(S) if str(s["d"].date()) == date), None)
    if i is None: raise SystemExit(f"{date} not in the data")
    s = S[i]; p0 = float(s["c"][ANCHOR - 1]); hm = lambda k, b: (S[k]["d"] - pd.Timedelta(hours=6) + pd.Timedelta(minutes=5 * b)).strftime("%a %m-%d %H:%M")
    print(f"{date}: price at 09:30 = {p0:.2f}")
    print("AVP zones: " + "  ".join(f"{n} {a:.2f}-{b:.2f}" for n, a, b in TB.avp_zones(s)))
    for cyc, look in (("all", "24h"), ("24h", "7d")):
        mk = marks(S, ix, i, offsets(cyc, LOOKS[look]))
        print(f"\ncycles {cyc}, lookback {look}: {len(mk)} marked candles")
        for k, b in mk:
            o, h, l, c = bar5(S[k], b); a = S[i]["G"] - S[k]["G"]
            print(f"   {hm(k, b)}  O {o + a:.2f} H {h + a:.2f} L {l + a:.2f} C {c + a:.2f}")
        for dist, z, d in ranked(zones(S, i, mk), p0)[:3]:
            print(f"   -> {'LONG ' if d == 1 else 'SHORT'} zone {z[0]:.2f}-{z[1]:.2f} ({dist:.1f} pt away)")


def st(rows, a, b):
    x = [(d, r) for d, r in rows if a <= d.year <= b]
    if len(x) < 20: return len(x), np.nan, np.nan, np.nan
    r = np.array([v for _, v in x]); df = pd.Series(r).groupby([d for d, _ in x]).sum()
    return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); TB.prep(S); ix = index_bars(S)
    if "--day" in sys.argv: day_trace(S, ix, sys.argv[sys.argv.index("--day") + 1]); raise SystemExit
    idx = [k for k, s in enumerate(S) if s["d"].year >= 2020]
    print("                                    |      REAL 2020-23       |      REAL 2024-26       | SHIFTED 24-26 | NO AVP 24-26")
    print(" role      cycles look prox target   |   n  win%   avgR    t   |   n  win%   avgR    t   |  avgR    t    |  avgR    t")
    best = None
    for role, cyc, look, prox in itertools.product(TGT, CYCLES, LOOKS, PROX):
        if role == "stop" and prox > 1: continue           # 'stop' always uses the nearest zone behind the entry
        R, Sh = run(S, ix, idx, role, cyc, look, prox), run(S, ix, idx, role, cyc, look, prox, "shifted")
        N = run(S, ix, idx, role, cyc, look, prox, "noavp") if role == "entry+avp" else None
        for t in TGT[role]:
            a, b, sh = st(R[t], 2020, 2023), st(R[t], 2024, 2026), st(Sh[t], 2024, 2026)
            n = st(N[t], 2024, 2026) if N else (0, np.nan, np.nan, np.nan)
            print(f" {role:9} {cyc:4} {look:4}  {prox}   {t:6}   | {a[0]:4d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:4d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} |"
                  f" {sh[2]:+.3f} {sh[3]:5.2f} | {n[2]:+.3f} {n[3]:5.2f}", flush=True)
            if a[0] >= 100 and not np.isnan(a[3]) and (best is None or a[3] > best[0][3]): best = (a, b, sh, n, (role, cyc, look, prox, t))
    if best is None: raise SystemExit("\nno setting has 100 trades in 2020-23")
    a, b, sh, n, key = best
    alive = b[3] >= 3.0 and b[2] > sh[2] and (np.isnan(n[2]) or b[2] > n[2])
    print(f"\nCHOSEN on 2020-23: role {key[0]}, cycles {key[1]}, lookback {key[2]}, proximity {key[3]}, target {key[4]} (t {a[3]:.2f})")
    print(f"JUDGED on 2024-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | shifted times {sh[2]:+.3f}R | no AVP {n[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - next step ES/YM with the same rules" if alive else "DEAD"))
