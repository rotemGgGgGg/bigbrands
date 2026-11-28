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
Variants (the user asked to try several): entry 2 (on the bias line / on the zone edge) x stop 4 x limit life 3 x fallback 5 = 120.
  stop     : zone far edge + 2 ticks / 10 pt / 20 pt / target-based (1/3 of the distance to the planned exit)
  life     : until 10:30 / 12:00 / 15:55
  fallback : 15:55 close / next AVP zone of any colour / the 2nd next zone / 3R / 5R
Max 3 legs a day, one position at a time, flat 15:55, 1 pt cost per leg, stops never closer than 8 pt. Only 2020-2026: choose on 2020-23, judge 2024-26.
Controls for the chosen variant: FAKE BIAS (14:00-14:45 instead of the lunch) and zones moved 150-600 pt at random.

    python dfr/bias_zones.py                    (~5-10 minutes, all variants)
    python dfr/bias_zones.py --day 2026-01-02   (seconds: the chain of trades on one day, to check against the chart)
    python dfr/bias_zones.py --chain            (the user's chain rules on 2020-2026, 8 variants + controls, ~5 min)
    python dfr/bias_zones.py --spike            (stop x R:R grid, real entries vs fake-bias and moved-zone controls, ~15 min)
"""
import itertools, numpy as np
from dfr_zones import load, zones as day_zones, HP

COST, TICK, NEAR, T_ON, T_END, MAXLEG = 1.0, 0.25, 15.0, 925, 1315, 3
MIN_STOP = 8.0                                   # a stop is never closer than 8 pt (a 0.5 pt stop turned 100 pt into +200R)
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


def orders(L, Sh, p0, entry):
    """limit orders: entry='zone' -> on the matched zone's edge; entry='bias' -> on the bias line itself.
    Each order is (price, far edge for the zone stop, colour); nearest to price first."""
    if entry == "zone":
        lng = sorted({(hi, lo, col) for lo, hi, col, b in L if hi < p0}, reverse=True)
        sht = sorted({(lo, hi, col) for lo, hi, col, b in Sh if lo > p0})
    else:
        lb, sb = {}, {}
        for lo, hi, col, b in L:
            if b < p0: lb[b] = (min(lb[b][0], lo), lb[b][1] if lb[b][1] == "blue" else col) if b in lb else (lo, col)
        for lo, hi, col, b in Sh:
            if b > p0: sb[b] = (max(sb[b][0], hi), sb[b][1] if sb[b][1] == "blue" else col) if b in sb else (hi, col)
        lng = sorted(((b, min(v[0], b), v[1]) for b, v in lb.items()), reverse=True)
        sht = sorted((b, max(v[0], b), v[1]) for b, v in sb.items())
    return lng, sht


def run_day(s, L, Sh, Z, stop, life, fall, entry="bias", trace=None):
    """returns list of (R, colour, exit kind)"""
    h, l, c = s["h"].astype(float), s["l"].astype(float), s["c"].astype(float)
    p0 = c[T_ON - 1]
    lng, sht = orders(L, Sh, p0, entry)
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
        if abs(e - st) < MIN_STOP: st = e - d * MIN_STOP
        R = abs(e - st)
        if tgt is None and fall in ("3R", "5R"): tgt = e + d * (3 if fall == "3R" else 5) * R
        seg_h, seg_l = h[m + 1:T_END], l[m + 1:T_END]
        ks = first(seg_l <= st) if d == 1 else first(seg_h >= st)
        kt = None if tgt is None else (first(seg_h >= tgt) if d == 1 else first(seg_l <= tgt))
        hm = lambda j: f"{(18 * 60 + j) // 60 % 24:02d}:{(18 * 60 + j) % 60:02d}"
        if trace is not None: trace.append(f"{hm(m)} {'LONG ' if d == 1 else 'SHORT'} at {e:.2f} ({col}) stop {st:.2f} target {'-' if tgt is None else f'{tgt:.2f}'}")
        if ks is not None and (kt is None or ks <= kt):
            out.append((-1.0 - COST / R, col, kind, -R - COST))
            if trace is not None: trace.append(f"{hm(m + 1 + ks)} stopped at {st:.2f} -> {-1 - COST / R:+.2f}R")
            return out
        if kt is None:
            out.append(((c[T_END - 1] - e) * d / R - COST / R, col, kind, (c[T_END - 1] - e) * d - COST))
            if trace is not None: trace.append(f"15:55 closed at {c[T_END - 1]:.2f} -> {out[-1][0]:+.2f}R")
            return out
        out.append(((tgt - e) * d / R - COST / R, col, kind, (tgt - e) * d - COST))
        if trace is not None: trace.append(f"{hm(m + 1 + kt)} target {tgt:.2f} -> {out[-1][0]:+.2f}R")
        if kind != "opposite match": return out
        # flip into the opposite match (it is the next limit, filled at the same price)
        m = m + 1 + kt; d = -d
        nxt = [x for x in (lng if d == 1 else sht) if abs(x[0] - tgt) < 1e-9]
        if not nxt: return out
        e, far, col = nxt[0]
    return out


def run(S, idx, stop, life, fall, fake=False, offs=None, entry="bias"):
    rows = []
    for i in idx:
        s = S[i]; N = s["d"].weekday() + 2
        lo_b, hi_b = bias_levels(S, i, N, *((1200, 1245) if fake else (1080, 1125)))
        Z = zone_list(S, i, N, offs() if offs else 0.0)
        for r, col, kind, pts in run_day(s, matches(lo_b, Z), matches(hi_b, Z), Z, stop, life, fall, entry):
            rows.append((s["d"], r, col, kind, pts))
    return rows


def stat(rows, a, b):
    x = [(d, r, p) for d, r, c, k, p in rows if a <= d.year <= b]
    r = np.array([v for _, v, _ in x]); pt = np.array([p for *_, p in x])
    if len(r) < 3: return len(r), np.nan, np.nan, np.nan, np.nan
    daily = {}
    for d, v, _ in x: daily[d] = daily.get(d, 0) + v
    dv = np.array(list(daily.values()))
    return len(r), 100 * (r > 0).mean(), r.mean(), dv.mean() / dv.std(ddof=1) * np.sqrt(len(dv)), pt.mean()


def _main():
    S = load(); idx = [i for i, s in enumerate(S) if s["d"].year >= 2020 and i >= 6]
    print(f"{len(idx)} sessions {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}\n", flush=True)
    print(" entry stop      life   fallback | 2020-23 (choose): n  win%   avgR    t  pts/tr | 2024-26 (judge): n  win%   avgR    t  pts/tr")
    res = []
    for entry, stop, life, fall in itertools.product(("bias", "zone"), STOPS, LIFE, FALLS):
        rows = run(S, idx, stop, life, fall, entry=entry); a, b = stat(rows, 2020, 2023), stat(rows, 2024, 2026)
        res.append(((entry, stop, life, fall), a, b, rows))
        print(f" {entry:5} {stop:9} {life:5}  {fall:8} |       {a[0]:5d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} {a[4]:+6.1f} |      {b[0]:5d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} {b[4]:+6.1f}", flush=True)
    ok = [x for x in res if x[1][0] >= 100 and np.isfinite(x[1][2])]
    print(f"\n120 variants. Positive in 2024-26 with t >= 2: {sum(1 for x in res if x[2][0] >= 30 and x[2][3] >= 2)} (chance alone ~3)")
    if not ok: raise SystemExit("no variant with >= 100 trades in 2020-23")
    (entry, stop, life, fall), a, b, rows = max(ok, key=lambda x: x[1][2])
    print(f"CHOSEN ON 2020-23: entry {entry}, stop {stop}, life {life}, fallback {fall}: 2020-23 {a[2]:+.3f}R t {a[3]:.2f} -> 2024-26 {b[2]:+.3f}R t {b[3]:.2f} (n {b[0]})")
    print("  by zone colour (2020-26): " + "  ".join(f"{c}: n {len(v)} {np.mean(v):+.3f}R" for c in ("blue", "red", "green") if (v := [r for d, r, col, k, p in rows if col == c])))
    print("  by exit (2020-26): " + "  ".join(f"{k}: n {len(v)} {np.mean(v):+.3f}R" for k in sorted({x[3] for x in rows}) if (v := [r for d, r, col, kk, p in rows if kk == k])))
    print("  by year, sum R: " + "  ".join(f"{y}:{sum(r for d, r, *_ in rows if d.year == y):+.0f}" for y in range(2020, 2027)))
    fk = run(S, idx, stop, life, fall, fake=True, entry=entry); fb = stat(fk, 2024, 2026)
    print(f"CONTROL fake bias (14:00-14:45 instead of the lunch), same variant: 2024-26 {fb[2]:+.3f}R t {fb[3]:.2f} (n {fb[0]})")
    rng = np.random.default_rng(9); pl = []
    oos = [i for i in idx if S[i]["d"].year >= 2024]
    for _ in range(20):
        pr = run(S, oos, stop, life, fall, offs=lambda: rng.choice([-1, 1]) * rng.uniform(150, 600), entry=entry); pl.append(stat(pr, 2024, 2026)[2])
    pl = np.array(pl); p = (np.sum(pl >= b[2]) + 1) / (np.sum(np.isfinite(pl)) + 1)
    print(f"CONTROL zones moved at random (20 runs): mean {np.nanmean(pl):+.3f}R, p = {p:.3f}")
    print(f"VERDICT: {'PASS' if b[0] >= 100 and b[2] > 0 and b[3] >= 3.0 and p < 0.05 else 'fail'}  (needs 2024-26 t >= 3.0, >= 100 trades, placebo p < 0.05)")
    for i in idx:
        if str(S[i]["d"].date()) == "2026-01-02":
            s = S[i]; N = s["d"].weekday() + 2; lo_b, hi_b = bias_levels(S, i, N); Z = zone_list(S, i, N)
            print(f"\n2026-01-02 (N={N}): price 09:25 {s['c'][T_ON - 1]:.2f}")
            print(f"  TODAY's AVP (compare with the TradingView dashboard): blue {s['C']:.2f}  ladder S {s['Sx']:.2f}  "
                  + "  ".join(f"{k:+d}s {s['M'] + k * s['Sx']:.2f}" for k in (3, 2, 1, -1, -2, -3))
                  + f"   | offset-free checks: +1s minus blue = {s['M'] + s['Sx'] - s['C']:.2f}")
            print("  bias longs : " + ", ".join(f"{x:.2f}" for x in lo_b) + "\n  bias shorts: " + ", ".join(f"{x:.2f}" for x in hi_b))
            print("  long matches : " + ", ".join(f"{col} {lo:.2f}-{hi:.2f} (bias {b:.2f})" for lo, hi, col, b in matches(lo_b, Z)))
            print("  short matches: " + ", ".join(f"{col} {lo:.2f}-{hi:.2f} (bias {b:.2f})" for lo, hi, col, b in matches(hi_b, Z)))
            L, Sh = matches(lo_b, Z), matches(hi_b, Z)
            for en in ("bias", "zone"):
                lg, sh = orders(L, Sh, s["c"][T_ON - 1], en)
                print(f"  [{en}] long limits (nearest first): " + ", ".join(f"{x[0]:.2f}" for x in lg[:4]) + "  | short limits: " + ", ".join(f"{x[0]:.2f}" for x in sh[:4]))
                for st_ in ("zone", "20pt"):
                    tr = []; run_day(s, L, Sh, Z, st_, "15:55", "15:55", en, tr)
                    print(f"    entry {en}, stop {st_}, life 15:55, fallback 15:55: " + " | ".join(tr))
            hi_, lo_ = s["h"][930:1315], s["l"][930:1315]
            print(f"  the day 09:30-15:55: high {hi_.max():.2f} at {(18 * 60 + 930 + int(hi_.argmax())) // 60 % 24:02d}:{(18 * 60 + 930 + int(hi_.argmax())) % 60:02d},"
                  f" low {lo_.min():.2f} at {(18 * 60 + 930 + int(lo_.argmin())) // 60 % 24:02d}:{(18 * 60 + 930 + int(lo_.argmin())) % 60:02d}, close {s['c'][1314]:.2f}")


# ---------------------------------------------------------------------------------------------------------------------
# ONE-DAY CHAIN CHECK (user's rules as explained 2026-11-28, no stops yet):
#   match = bias line inside a zone or within 15 pt; entry when price TOUCHES the matched zone (limit on its near edge);
#   exit + flip at the next opposite match whose zone has not been used today; every zone is used once a day.
#     python dfr/bias_zones.py --day 2026-01-02
def zones_dated(S, i, N):
    """zones exactly as the AVP indicator shows them with 'Sessions to show' = N: weekdays are counted (holidays too),
    so on Friday 2026-01-02 the 6 slots are Jan 2, Jan 1 (holiday, empty), Dec 31, 30, 29, 26 - Dec 24 is NOT shown."""
    import numpy as _np
    out = []
    cut = _np.busday_offset(_np.datetime64(S[i]["d"].date()), -(N - 1), roll="backward")
    for p in S[max(0, i - N - 3):i + 1]:
        if _np.datetime64(p["d"].date()) < cut: continue
        Z = day_zones(p, 0.0); tag = str(p["d"].date())
        for name, lst in Z.items():
            for k, (lo, hi) in enumerate(lst):
                if name == "blue": lab, col = "blue", "blue"
                else:
                    sgn = "+" if (lo + hi) / 2 > p["M"] else "-"; lab, col = f"{sgn}{name[1]}s", ("red" if sgn == "+" else "green")
                out.append(dict(lo=lo, hi=hi, col=col, lab=lab, day=tag))
    return out


def chain(S, i, stop="none", fall="15:55", fake=False, off=0.0, verbose=False, tgtR=None):
    """The user's day: zones used once, bias lines used once, flip at the next unused opposite match.
    stop: none / zone (far edge of the entry zone) / bias (next bias line beyond the entry) / 20pt
    fall: what a trade does when no unused opposite match is left: 15:55 close / blue (today's blue zone, if beyond)
    returns [(points, R or None, kind)]"""
    s = S[i]; N = s["d"].weekday() + 2
    lo_b, hi_b = bias_levels(S, i, N, *((1200, 1245) if fake else (1080, 1125)))
    Z = zones_dated(S, i, N)
    if off: Z = [dict(z, lo=z["lo"] + off, hi=z["hi"] + off) for z in Z]
    def near(b, z): return z["lo"] - NEAR <= b <= z["hi"] + NEAR
    L = [dict(z, b=b, d=1) for z in Z for b in lo_b if near(b, z)]
    Sh = [dict(z, b=b, d=-1) for z in Z for b in hi_b if near(b, z)]
    both = {(z["day"], z["lab"]) for z in L} & {(z["day"], z["lab"]) for z in Sh}
    L = [z for z in L if (z["day"], z["lab"]) not in both]; Sh = [z for z in Sh if (z["day"], z["lab"]) not in both]
    allb = sorted(lo_b + hi_b)
    h, l, c = s["h"].astype(float), s["l"].astype(float), s["c"].astype(float)
    hm = lambda j: f"{(18 * 60 + j) // 60 % 24:02d}:{(18 * 60 + j) % 60:02d}"
    zkey = lambda z: (z["day"], z["lab"]); used_z, used_b = set(), set()
    ok = lambda z: zkey(z) not in used_z and z["b"] not in used_b
    blue = (s["C"] + off - HP * s["C"], s["C"] + off + HP * s["C"])
    if verbose:
        print(f"{s['d'].date()} N={N}  price 09:25 {c[T_ON - 1]:.2f}   stop {stop}, no-match exit {fall}")
        print(f"  today's AVP: blue {s['C']:.2f}  S {s['Sx']:.2f}  " + "  ".join(f"{k:+d}s {s['M'] + k * s['Sx']:.2f}" for k in (3, 2, 1, -1, -2, -3)))
        if both: print("  ambiguous zones (near a bias long AND a bias short) - ignored: " + ", ".join(f"{lab} {d}" for d, lab in sorted(both)))
        for nm, M in (("LONG matches ", L), ("SHORT matches", Sh)):
            print(f"  {nm}: " + "; ".join(f"bias {m['b']:.2f} ~ {m['col']} {m['lab']} {m['day']} [{m['lo']:.2f}-{m['hi']:.2f}]" for m in sorted(M, key=lambda m: -m["b"])))
    out, pos, m0 = [], None, T_ON
    def stop_px(z, d, e):
        if stop == "none": return None
        if stop.endswith("pt"): return e - d * float(stop[:-2])
        if stop == "zone": return (z["lo"] if d == 1 else z["hi"]) - d * 2 * TICK
        beyond = [x for x in allb if (e - x) * d > 2]                       # next bias line on the losing side
        return ((max(beyond) if d == 1 else min(beyond)) - d * 2 * TICK) if beyond else (z["lo"] if d == 1 else z["hi"]) - d * 2 * TICK
    def close(d, e, st, px, j, why):
        pts = (px - e) * d - COST; R = abs(e - st) if st is not None else None
        out.append((pts, (pts / R) if R else None, why))
        if verbose: print(f"  {hm(j)}  {why}: exit {px:.2f}  ({pts:+.2f} pt{'' if not R else f', {pts / R:+.2f}R'})")
    for _ in range(12):
        if pos is None:
            px = c[m0 - 1]
            cl = [z for z in L if ok(z) and z["hi"] < px]; cs = [z for z in Sh if ok(z) and z["lo"] > px]
            ol = max(cl, key=lambda z: z["hi"]) if cl else None; os_ = min(cs, key=lambda z: z["lo"]) if cs else None
            fl = first(l[m0:T_END] <= ol["hi"]) if ol else None; fs = first(h[m0:T_END] >= os_["lo"]) if os_ else None
            if fl is None and fs is None: break
            if fs is None or (fl is not None and fl < fs): z, e, m = ol, ol["hi"], m0 + fl
            elif fl is None or fs < fl: z, e, m = os_, os_["lo"], m0 + fs
            else: break
            used_z.add(zkey(z)); used_b.add(z["b"]); pos = dict(d=z["d"], e=e, m=m, z=z, st=stop_px(z, z["d"], e))
            if verbose: print(f"  {hm(m)}  {'LONG ' if z['d'] == 1 else 'SHORT'} {e:.2f}  zone {z['col']} {z['lab']} of {z['day']} (bias {z['b']:.2f})"
                              + (f"  stop {pos['st']:.2f}" if pos["st"] is not None else ""))
        d, e, m, st = pos["d"], pos["e"], pos["m"], pos["st"]
        opp = [z for z in (Sh if d == 1 else L) if ok(z) and ((z["lo"] - e) if d == 1 else (e - z["hi"])) > 0]
        nz = (min(opp, key=lambda z: z["lo"]) if d == 1 else max(opp, key=lambda z: z["hi"])) if opp else None
        t = (nz["lo"] if d == 1 else nz["hi"]) if nz else None
        if tgtR is not None: nz, t = None, e + d * tgtR * abs(e - st)                  # fixed R:R, no flip
        if t is None and fall == "blue" and ((blue[0] - e) * d > 0 if d == 1 else (e - blue[1]) > 0): t = blue[0] if d == 1 else blue[1]
        seg_h, seg_l = h[m + 1:T_END], l[m + 1:T_END]
        ks = None if st is None else (first(seg_l <= st) if d == 1 else first(seg_h >= st))
        kt = None if t is None else (first(seg_h >= t) if d == 1 else first(seg_l <= t))
        if ks is not None and (kt is None or ks <= kt):
            close(d, e, st, st, m + 1 + ks, "stop"); pos = None; m0 = m + 2 + ks
            if m0 >= T_END - 1: break
            continue
        if kt is None:
            close(d, e, st, c[T_END - 1], T_END - 1, "15:55"); break
        m2 = m + 1 + kt
        if tgtR is not None:
            close(d, e, st, t, m2, "target"); pos = None; m0 = m2 + 1
            if m0 >= T_END - 1: break
            continue
        if nz is None:
            close(d, e, st, t, m2, "blue"); break
        close(d, e, st, t, m2, "opposite match")
        used_z.add(zkey(nz)); used_b.add(nz["b"])
        pos = dict(d=-d, e=t, m=m2, z=nz, st=stop_px(nz, -d, t))
        if verbose: print(f"  {hm(m2)}  FLIP {'SHORT' if d == 1 else 'LONG '} {t:.2f}  zone {nz['col']} {nz['lab']} of {nz['day']} (bias {nz['b']:.2f})"
                          + (f"  stop {pos['st']:.2f}" if pos["st"] is not None else ""))
    if verbose:
        hi_, lo_ = h[930:T_END], l[930:T_END]
        print(f"  total {sum(x[0] for x in out):+.2f} pt   | day 09:30-15:55 high {hi_.max():.2f} at {hm(930 + int(hi_.argmax()))}, low {lo_.min():.2f} at {hm(930 + int(lo_.argmin()))}")
    return out


def chain_all(S, idx, stop, fall, fake=False, offs=None):
    return [(S[i]["d"], *t) for i in idx for t in chain(S, i, stop, fall, fake, offs() if offs else 0.0)]


def cstat(rows, a, b):
    x = [r for r in rows if a <= r[0].year <= b]
    if len(x) < 3: return len(x), np.nan, np.nan, np.nan, np.nan
    pts = np.array([r[1] for r in x]); daily = {}
    for r in x: daily[r[0]] = daily.get(r[0], 0) + r[1]
    dv = np.array(list(daily.values())); Rs = [r[2] for r in x if r[2] is not None]
    return len(x), 100 * (pts > 0).mean(), pts.mean(), dv.mean() / dv.std(ddof=1) * np.sqrt(len(dv)), (np.mean(Rs) if Rs else np.nan)


def spike_main():
    """The user's claim: the matches catch spikes, so the right stop and R:R make it pay. Test it against controls:
    the SAME stop x R:R grid on (a) real entries, (b) fake bias 14:00-14:45, (c) zones moved 150-600 pt at random.
    Entries = touches of unused matches (zones and bias lines once a day), fixed stop and target, no flip, flat 15:55."""
    S = load(); idx = [i for i, s in enumerate(S) if s["d"].year >= 2020 and i >= 8]
    STOPS_ = ("5pt", "8pt", "12pt", "16pt", "25pt", "40pt"); RRS = (2, 3, 5, 8, 12)
    rng = np.random.default_rng(21); shift = {i: rng.choice([-1, 1]) * rng.uniform(150, 600) for i in idx}
    print(f"SPIKE TEST on {len(idx)} sessions: R per trade after 1 pt cost (daily t).  real | fake bias | moved zones\n")
    print(" stop  R:R |   2020-23 real  fake  moved |   2024-26 real  fake  moved | win% real 24-26 | real beats both controls?")
    grid = []
    for st_, rr in itertools.product(STOPS_, RRS):
        real = [(S[i]["d"], *t) for i in idx for t in chain(S, i, st_, tgtR=rr)]
        fake = [(S[i]["d"], *t) for i in idx for t in chain(S, i, st_, tgtR=rr, fake=True)]
        mov = [(S[i]["d"], *t) for i in idx for t in chain(S, i, st_, tgtR=rr, off=shift[i])]
        R = lambda rows, a, b: (lambda x: (np.mean(x) if len(x) else np.nan, len(x)))([r[2] for r in rows if a <= r[0].year <= b])
        ra, fa, ma = R(real, 2020, 2023), R(fake, 2020, 2023), R(mov, 2020, 2023)
        rb, fb, mb = R(real, 2024, 2026), R(fake, 2024, 2026), R(mov, 2024, 2026)
        win = 100 * np.mean([r[1] > 0 for r in real if r[0].year >= 2024]) if rb[1] else np.nan
        beats = ra[0] > max(fa[0], ma[0]) and rb[0] > max(fb[0], mb[0])
        grid.append((st_, rr, ra, rb, beats, cstat(real, 2024, 2026)[3]))
        print(f" {st_:5} 1:{rr:<2} |   {ra[0]:+.3f} {fa[0]:+.3f} {ma[0]:+.3f} |   {rb[0]:+.3f} {fb[0]:+.3f} {mb[0]:+.3f} |   {win:5.1f}% n {rb[1]:4d} | {'YES' if beats else 'no'}", flush=True)
    nb = sum(g[4] for g in grid)
    print(f"\nReal entries beat BOTH controls in both periods in {nb} of {len(grid)} cells (by chance alone about {len(grid) / 9:.0f}).")
    st_, rr, ra, rb, _, tb = max(grid, key=lambda g: g[2][0] if np.isfinite(g[2][0]) else -9)
    print(f"CHOSEN ON 2020-23: stop {st_}, 1:{rr}: 2020-23 {ra[0]:+.3f}R -> 2024-26 {rb[0]:+.3f}R, daily t {tb:.2f}")
    print(f"VERDICT: {'ALIVE' if rb[0] > 0 and tb >= 3.0 and nb >= len(grid) // 2 else 'no spike edge'}  (needs the chosen cell positive with daily t >= 3 on 2024-26 AND real > controls in at least half the cells)")


def chain_main():
    S = load(); idx = [i for i, s in enumerate(S) if s["d"].year >= 2020 and i >= 8]
    print(f"USER'S CHAIN RULES on {len(idx)} sessions {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}  (points per trade after 1 pt cost)\n")
    print(" stop  no-match | 2020-23 (choose): n  win%  pts/tr  t(d)  R/tr | 2024-26 (judge): n  win%  pts/tr  t(d)  R/tr")
    res = []
    for stop, fall in itertools.product(("none", "zone", "bias", "20pt"), ("15:55", "blue")):
        rows = chain_all(S, idx, stop, fall); a, b = cstat(rows, 2020, 2023), cstat(rows, 2024, 2026); res.append(((stop, fall), a, b, rows))
        f = lambda x: f"{x[0]:5d} {x[1]:5.1f} {x[2]:+7.2f} {x[3]:5.2f} {x[4]:+5.2f}"
        print(f" {stop:5} {fall:6}  |       {f(a)} |      {f(b)}", flush=True)
    (stop, fall), a, b, rows = max(res, key=lambda x: x[1][3] if np.isfinite(x[1][3]) else -9)
    print(f"\nCHOSEN ON 2020-23 (best daily t): stop {stop}, no-match exit {fall}: 2020-23 t {a[3]:.2f} -> 2024-26 {b[2]:+.2f} pt/trade, t {b[3]:.2f}")
    print("  by year, total points: " + "  ".join(f"{y}:{sum(r[1] for r in rows if r[0].year == y):+.0f}" for y in range(2020, 2027)))
    print("  by exit (2020-26): " + "  ".join(f"{k}: n {len(v)} {np.mean(v):+.1f} pt" for k in ("opposite match", "15:55", "blue", "stop") if (v := [r[1] for r in rows if r[3] == k])))
    fk = cstat(chain_all(S, idx, stop, fall, fake=True), 2024, 2026)
    print(f"CONTROL fake bias (14:00-14:45 instead of 12:00-12:45): 2024-26 {fk[2]:+.2f} pt/trade, t {fk[3]:.2f} (n {fk[0]})")
    rng = np.random.default_rng(12); oos = [i for i in idx if S[i]["d"].year >= 2024]; pl = []
    for _ in range(20):
        pl.append(cstat(chain_all(S, oos, stop, fall, offs=lambda: rng.choice([-1, 1]) * rng.uniform(150, 600)), 2024, 2026)[3])
    pl = np.array(pl); p = (np.sum(pl >= b[3]) + 1) / (np.sum(np.isfinite(pl)) + 1)
    print(f"CONTROL zones moved 150-600 pt (20 runs): mean daily t {np.nanmean(pl):+.2f}, p = {p:.3f}")
    print(f"VERDICT: {'PASS' if b[0] >= 100 and b[2] > 0 and b[3] >= 3.0 and p < 0.05 else 'fail'}  (needs 2024-26 daily t >= 3.0, >= 100 trades, placebo p < 0.05)")


if __name__ == "__main__":
    import sys
    if "--day" in sys.argv:
        day = sys.argv[sys.argv.index("--day") + 1]; S = load()
        hits = [i for i, x in enumerate(S) if str(x["d"].date()) == day]
        if not hits: sys.exit(f"{day} not in the data")
        st_ = sys.argv[sys.argv.index("--stop") + 1] if "--stop" in sys.argv else "none"
        chain(S, hits[0], stop=st_, verbose=True)
    elif "--chain" in sys.argv:
        chain_main()
    elif "--spike" in sys.argv:
        spike_main()
    else:
        _main()
