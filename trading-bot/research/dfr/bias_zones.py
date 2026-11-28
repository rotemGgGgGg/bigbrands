"""369 Bias x AVP zones - the user's theory (described 2026-11-28, example trade 2026-01-02).

Setup (rules as described):
  N        = sessions back by weekday: Monday 2, Tuesday 3, Wednesday 4, Thursday 5, Friday 6 (same N on both indicators)
  bias     = 369 lunch levels of the last N sessions: 12:00-12:45 LOW = "bias longs", HIGH = "bias shorts"
             (assumption, as in research/dininri - if the user's 369 indicator draws something else, change bias_levels())
  zones    = AVP zones of the last N sessions (today included): blue (prev 17:00 close +/- 0.15%) + ladder +/-1,2,3 S
  match    = a bias level inside a zone or within 15 pt of it. Long match = bias-long level, short match = bias-short level.
  09:25    = (5 minutes before the open) long limit at the TOP of the nearest long-match zone below price,
             short limit at the BOTTOM of the nearest short-match zone above price.
  trade    = whichever fills first. Exit at the next opposite match (and FLIP into it, as on 2026-01-02).
             If there is no opposite match beyond the entry, the trade rides to a fallback exit.
Variants (the user asked to try several): stop 4 x limit life 3 x fallback exit 5 = 60.
  stop     : zone far edge + 2 ticks / 10 pt / 20 pt / target-based (1/3 of the distance to the planned exit)
  life     : until 10:30 / 12:00 / 15:55
  fallback : 15:55 close / next AVP zone of any colour / the 2nd next zone / 3R / 5R
Max 3 legs a day, one position at a time, flat 15:55, 1 pt cost per leg. Only 2020-2026: choose on 2020-23, judge 2024-26.
Controls for the chosen variant: FAKE BIAS (14:00-14:45 instead of the lunch) and zones moved 150-600 pt at random.

    python dfr/bias_zones.py        (~5-10 minutes)
"""
import itertools, numpy as np
from dfr_zones import load, zones as day_zones

COST, TICK, NEAR, T_ON, T_END, MAXLEG = 1.0, 0.25, 15.0, 925, 1315, 3
LIFE = {"10:30": 990, "12:00": 1080, "15:55": T_END}
STOPS = ("zone", "10pt", "20pt", "target/3")
FALLS = ("15:55", "zone1", "zone2", "3R", "5R")


def bias_levels(S, i, N, w0=1080, w1=1125):
    """bias longs / shorts from the lunch window (12:00-12:45 NY = session minutes 1080-1125) of the last N sessions."""
    P = S[max(0, i - N):i]
    return [float(p["l"][w0:w1].min()) for p in P], [float(p["h"][w0:w1].max()) for p in P]


def zone_list(S, i, N, off=0.0):
    out = []
    for p in S[max(0, i - N + 1):i + 1]:
        Z = day_zones(p, off)
        for name, lst in Z.items():
            col = "blue" if name == "blue" else None
            for lo, hi in lst:
                c = col or ("red" if (lo + hi) / 2 > p["M"] + off else "green")
                out.append((lo, hi, c))
    return out


def matches(levels, Z):
    out = []
    for b in levels:
        for lo, hi, c in Z:
            if lo - NEAR <= b <= hi + NEAR: out.append((lo, hi, c, b))
    return out


def first(mask):
    k = np.flatnonzero(mask)
    return int(k[0]) if len(k) else None


def run_day(s, L, Sh, Z, stop, life, fall):
    """returns list of (R, colour, exit kind)"""
    h, l, c = s["h"].astype(float), s["l"].astype(float), s["c"].astype(float)
    p0 = c[T_ON - 1]
    lng = sorted({(hi, lo, col) for lo, hi, col, b in L if hi < p0}, reverse=True)    # entry = zone top, nearest first
    sht = sorted({(lo, hi, col) for lo, hi, col, b in Sh if lo > p0})                 # entry = zone bottom, nearest first
    edges = sorted({e for lo, hi, _ in Z for e in (lo, hi)})
    if not lng and not sht: return []
    m_end = LIFE[life]
    fl = first(l[T_ON:m_end] <= lng[0][0]) if lng else None
    fs = first(h[T_ON:m_end] >= sht[0][0]) if sht else None
    if fl is None and fs is None: return []
    if fs is None or (fl is not None and fl < fs): d, (e, far, col), m = 1, lng[0], T_ON + fl
    elif fl is None or fs < fl: d, (e, far, col), m = -1, sht[0], T_ON + fs
    else: return []                                                     # both in the same minute: unknown order, skip
    out = []
    for _ in range(MAXLEG):
        opp = [x[0] for x in (sht if d == 1 else lng) if (x[0] - e) * d > 0]
        tgt = (min(opp) if d == 1 else max(opp)) if opp else None
        kind = "opposite match" if tgt is not None else fall
        if tgt is None and fall in ("zone1", "zone2"):
            ed = [x for x in edges if (x - e) * d > NEAR]; ed = sorted(ed) if d == 1 else sorted(ed, reverse=True)
            k = 0 if fall == "zone1" else 1
            tgt = ed[k] if len(ed) > k else None
        if stop == "zone": st = far - d * 2 * TICK
        elif stop == "10pt": st = e - d * 10
        elif stop == "20pt": st = e - d * 20
        else:
            dist = abs(tgt - e) if tgt is not None else 60.0
            st = e - d * max(dist / 3, 4.0)
        R = abs(e - st)
        if R <= 0: return out
        if tgt is None and fall in ("3R", "5R"): tgt = e + d * (3 if fall == "3R" else 5) * R
        seg_h, seg_l = h[m + 1:T_END], l[m + 1:T_END]
        ks = first(seg_l <= st) if d == 1 else first(seg_h >= st)
        kt = None if tgt is None else (first(seg_h >= tgt) if d == 1 else first(seg_l <= tgt))
        if ks is not None and (kt is None or ks <= kt):
            out.append((-1.0 - COST / R, col, kind)); return out
        if kt is None:
            out.append(((c[T_END - 1] - e) * d / R - COST / R, col, kind)); return out
        out.append(((tgt - e) * d / R - COST / R, col, kind))
        if kind != "opposite match": return out
        # flip into the opposite match (it is the next limit, filled at the same price)
        m = m + 1 + kt; d = -d
        nxt = [x for x in (lng if d == 1 else sht) if abs(x[0] - tgt) < 1e-9]
        if not nxt: return out
        e, far, col = nxt[0]
    return out


def run(S, idx, stop, life, fall, fake=False, offs=None):
    rows = []
    for i in idx:
        s = S[i]; N = s["d"].weekday() + 2
        lo_b, hi_b = bias_levels(S, i, N, *((1200, 1245) if fake else (1080, 1125)))
        Z = zone_list(S, i, N, offs() if offs else 0.0)
        for r, col, kind in run_day(s, matches(lo_b, Z), matches(hi_b, Z), Z, stop, life, fall):
            rows.append((s["d"], r, col, kind))
    return rows


def stat(rows, a, b):
    x = [(d, r) for d, r, *_ in rows if a <= d.year <= b]
    r = np.array([v for _, v in x])
    if len(r) < 3: return len(r), np.nan, np.nan, np.nan, np.nan
    daily = {}
    for d, v in x: daily[d] = daily.get(d, 0) + v
    dv = np.array(list(daily.values()))
    return len(r), 100 * (r > 0).mean(), r.mean(), dv.mean() / dv.std(ddof=1) * np.sqrt(len(dv)), r.sum()


if __name__ == "__main__":
    S = load(); idx = [i for i, s in enumerate(S) if s["d"].year >= 2020 and i >= 6]
    print(f"{len(idx)} sessions {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}\n", flush=True)
    print(" stop      life   fallback | 2020-23 (choose): n  win%   avgR    t   sumR | 2024-26 (judge): n  win%   avgR    t   sumR")
    res = []
    for stop, life, fall in itertools.product(STOPS, LIFE, FALLS):
        rows = run(S, idx, stop, life, fall); a, b = stat(rows, 2020, 2023), stat(rows, 2024, 2026)
        res.append(((stop, life, fall), a, b, rows))
        print(f" {stop:9} {life:5}  {fall:8} |       {a[0]:5d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} {a[4]:+6.0f} |      {b[0]:5d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} {b[4]:+6.0f}", flush=True)
    ok = [x for x in res if x[1][0] >= 100 and np.isfinite(x[1][2])]
    print(f"\n60 variants. Positive in 2024-26 with t >= 2: {sum(1 for x in res if x[2][0] >= 30 and x[2][3] >= 2)} (chance alone ~1.5)")
    if not ok: raise SystemExit("no variant with >= 100 trades in 2020-23")
    (stop, life, fall), a, b, rows = max(ok, key=lambda x: x[1][2])
    print(f"CHOSEN ON 2020-23: stop {stop}, life {life}, fallback {fall}: 2020-23 {a[2]:+.3f}R t {a[3]:.2f} -> 2024-26 {b[2]:+.3f}R t {b[3]:.2f} (n {b[0]})")
    print("  by zone colour (2020-26): " + "  ".join(f"{c}: n {len(v)} {np.mean(v):+.3f}R" for c in ("blue", "red", "green") if (v := [r for d, r, col, k in rows if col == c])))
    print("  by exit (2020-26): " + "  ".join(f"{k}: n {len(v)} {np.mean(v):+.3f}R" for k in sorted({k for *_, k in rows}) if (v := [r for d, r, col, kk in rows if kk == k])))
    print("  by year, sum R: " + "  ".join(f"{y}:{sum(r for d, r, *_ in rows if d.year == y):+.0f}" for y in range(2020, 2027)))
    fk = run(S, idx, stop, life, fall, fake=True); fb = stat(fk, 2024, 2026)
    print(f"CONTROL fake bias (14:00-14:45 instead of the lunch), same variant: 2024-26 {fb[2]:+.3f}R t {fb[3]:.2f} (n {fb[0]})")
    rng = np.random.default_rng(9); pl = []
    oos = [i for i in idx if S[i]["d"].year >= 2024]
    for _ in range(20):
        pr = run(S, oos, stop, life, fall, offs=lambda: rng.choice([-1, 1]) * rng.uniform(150, 600)); pl.append(stat(pr, 2024, 2026)[2])
    pl = np.array(pl); p = (np.sum(pl >= b[2]) + 1) / (np.sum(np.isfinite(pl)) + 1)
    print(f"CONTROL zones moved at random (20 runs): mean {np.nanmean(pl):+.3f}R, p = {p:.3f}")
    print(f"VERDICT: {'PASS' if b[0] >= 100 and b[2] > 0 and b[3] >= 3.0 and p < 0.05 else 'fail'}  (needs 2024-26 t >= 3.0, >= 100 trades, placebo p < 0.05)")
    for i in idx:
        if str(S[i]["d"].date()) == "2026-01-02":
            s = S[i]; N = s["d"].weekday() + 2; lo_b, hi_b = bias_levels(S, i, N); Z = zone_list(S, i, N)
            print(f"\n2026-01-02 (N={N}): price 09:25 {s['c'][T_ON - 1]:.2f}")
            print("  bias longs : " + ", ".join(f"{x:.2f}" for x in lo_b) + "\n  bias shorts: " + ", ".join(f"{x:.2f}" for x in hi_b))
            print("  long matches : " + ", ".join(f"{col} {lo:.2f}-{hi:.2f} (bias {b:.2f})" for lo, hi, col, b in matches(lo_b, Z)))
            print("  short matches: " + ", ".join(f"{col} {lo:.2f}-{hi:.2f} (bias {b:.2f})" for lo, hi, col, b in matches(hi_b, Z)))
            print("  trades (chosen variant): " + ", ".join(f"{r:+.2f}R {col} [{k}]" for r, col, k in run_day(s, matches(lo_b, Z), matches(hi_b, Z), Z, stop, life, fall)))
