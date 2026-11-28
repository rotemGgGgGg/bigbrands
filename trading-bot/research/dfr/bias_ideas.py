"""16 variations of the 369-Bias x AVP-zones idea ("it catches spikes"), each judged against its OWN controls.

Every idea changes one thing (add / remove / tighten). For each idea:
  entries are found three ways on the same days: REAL (lunch 12:00-12:45 bias), FAKE bias (14:00-14:45), MOVED zones
  (every zone shifted 150-600 pt at random per day). Exits: the same 16 cells, stop {5, 8, 12, 20} pt x R:R {2, 3, 5, 8} (fill minute checked for the stop),
  flat 15:55, 1 pt cost. Each entry is its own trade (t is computed on DAILY sums, so same-day trades cannot inflate it).
  Choose the cell on 2020-23 (REAL, >= 150 trades), judge on 2024-26.
ALIVE = chosen cell 2024-26 daily t >= 3.0 AND real > both controls in that cell AND real beats both controls in both
periods in at least 8 of the 16 cells. With 16 ideas, about 1 idea can look good by chance - an ALIVE idea still has to
pass ES / YM before anyone trades it.

    python dfr/bias_ideas.py        (~10-20 minutes)
"""
import itertools, numpy as np
from dfr_zones import load
from bias_zones import bias_levels, zones_dated, first, NEAR, TICK

COST, T_END = 1.0, 1315
STOPS, RRS = (5.0, 8.0, 12.0, 20.0), (2, 3, 5, 8)
BASE = dict(near=NEAR, zones="all", N="weekday", conf=1, inside=False, w0=930, w1=1305, trig="zone", first=False, ambig=False)
IDEAS = {
    "A01 base (touch the zone)": {},
    "A02 limit on the bias line": dict(trig="line"),
    "A03 tight match <= 5 pt": dict(near=5.0),
    "A04 bias line INSIDE the zone": dict(inside=True),
    "A05 today's zones only": dict(zones="today"),
    "A06 blue zones only": dict(zones="blue"),
    "A07 ladder zones only": dict(zones="ladder"),
    "A08 >= 2 zones on the same bias line": dict(conf=2),
    "A09 yesterday's lunch only (N=1)": dict(N=1),
    "A10 fixed N = 3": dict(N=3),
    "A11 only 09:30-11:00": dict(w1=1020),
    "A12 first trade of the day only": dict(first=True),
    "A13 rejection: 1m close back out of the zone": dict(trig="reject"),
    "A14 rejection + >= 2 zones": dict(trig="reject", conf=2),
    "A15 keep ambiguous zones": dict(ambig=True),
    "A16 also overnight 00:00-09:30": dict(w0=360),
}


def entries(S, i, P, fake=False, off=0.0):
    s = S[i]; N = s["d"].weekday() + 2 if P["N"] == "weekday" else P["N"]
    lo_b, hi_b = bias_levels(S, i, N, *((1200, 1245) if fake else (1080, 1125)))
    Z = zones_dated(S, i, max(N, 1))
    if P["zones"] == "today": Z = [z for z in Z if z["day"] == str(s["d"].date())]
    elif P["zones"] == "blue": Z = [z for z in Z if z["col"] == "blue"]
    elif P["zones"] == "ladder": Z = [z for z in Z if z["col"] != "blue"]
    if off: Z = [dict(z, lo=z["lo"] + off, hi=z["hi"] + off) for z in Z]
    def hit(b, z): return (z["lo"] <= b <= z["hi"]) if P["inside"] else (z["lo"] - P["near"] <= b <= z["hi"] + P["near"])
    cand = []
    for d, B in ((1, lo_b), (-1, hi_b)):
        for b in set(B):
            zs = [z for z in Z if hit(b, z)]
            if len(zs) >= P["conf"]: cand.append((d, b, zs))
    if not P["ambig"]:
        side = {}
        for d, b, zs in cand:
            for z in zs: side.setdefault((z["day"], z["lab"]), set()).add(d)
        cand = [(d, b, [z for z in zs if len(side[(z["day"], z["lab"])]) == 1]) for d, b, zs in cand]
        cand = [(d, b, zs) for d, b, zs in cand if len(zs) >= P["conf"]]
    h, l, c = s["h"], s["l"], s["c"]; w0, w1 = P["w0"], P["w1"]; p0 = c[w0 - 1]; out = []
    for d, b, zs in cand:
        lvl = b if P["trig"] == "line" else (max(z["hi"] for z in zs) if d == 1 else min(z["lo"] for z in zs))
        if (d == 1 and p0 <= lvl) or (d == -1 and p0 >= lvl): continue          # limit must be on the right side of price
        k = first(l[w0:w1] <= lvl) if d == 1 else first(h[w0:w1] >= lvl)
        if k is None: continue
        m = w0 + k
        if P["trig"] == "reject":                                                # wait for a 1m close back out (10 min max)
            far = lvl
            kk = first(c[m:m + 10] > far) if d == 1 else first(c[m:m + 10] < far)
            if kk is None: continue
            m = m + kk; e = float(c[m])
        else: e = float(lvl)
        out.append((m, d, e))
    out.sort()
    return out[:1] if P["first"] else out


def exits(s, m, d, e, limit=True):
    """R for every (stop, R:R) cell; stop first inside a minute; flat 15:55.
    limit=True: the fill minute itself is checked for the stop (a limit filled in a minute that also ran through the stop
    is a loss) - without this, tight stops looked far better than they are."""
    h, l, c = s["h"], s["l"], s["c"]; seg_h, seg_l = h[m + 1:T_END], l[m + 1:T_END]; res = {}
    for st in STOPS:
        sp = e - d * st
        if limit and ((d == 1 and l[m] <= sp) or (d == -1 and h[m] >= sp)):
            for rr in RRS: res[(st, rr)] = -1.0 - COST / st
            continue
        ks = first(seg_l <= sp) if d == 1 else first(seg_h >= sp)
        for rr in RRS:
            tp = e + d * rr * st; kt = first(seg_h >= tp) if d == 1 else first(seg_l <= tp)
            if ks is not None and (kt is None or ks <= kt): r = -1.0
            elif kt is not None: r = float(rr)
            else: r = (c[T_END - 1] - e) * d / st
            res[(st, rr)] = r - COST / st
    return res


def run(S, idx, P, fake=False, shift=None):
    rows = []
    for i in idx:
        s = S[i]
        for m, d, e in entries(S, i, P, fake, shift[i] if shift else 0.0):
            rows.append((s["d"], exits(s, m, d, e, limit=P["trig"] != "reject")))
    return rows


def cell(rows, a, b, key):
    x = [(d, r[key]) for d, r in rows if a <= d.year <= b]
    if len(x) < 3: return len(x), np.nan, np.nan
    v = np.array([r for _, r in x]); daily = {}
    for d, r in x: daily[d] = daily.get(d, 0.0) + r
    dv = np.array(list(daily.values()))
    return len(x), v.mean(), dv.mean() / dv.std(ddof=1) * np.sqrt(len(dv))


if __name__ == "__main__":
    S = load(); idx = [i for i, s in enumerate(S) if s["d"].year >= 2020 and i >= 8]
    rng = np.random.default_rng(31); shift = {i: rng.choice([-1, 1]) * rng.uniform(150, 600) for i in idx}
    print(f"{len(idx)} sessions {S[idx[0]]['d'].date()} .. {S[idx[-1]]['d'].date()}. R per trade after cost; t on daily sums.\n")
    print(" idea                                       cell     | 2020-23 n   real  |  2024-26 n   real  fake  moved  t(d) | cells won | verdict")
    alive = []
    for name, ch in IDEAS.items():
        P = dict(BASE, **ch)
        R, F, M = run(S, idx, P), run(S, idx, P, fake=True), run(S, idx, P, shift=shift)
        keys = list(itertools.product(STOPS, RRS))
        ok = [k for k in keys if cell(R, 2020, 2023, k)[0] >= 150]
        if not ok: print(f" {name:42} too few trades"); continue
        best = max(ok, key=lambda k: cell(R, 2020, 2023, k)[1])
        a, b, fb, mb = cell(R, 2020, 2023, best), cell(R, 2024, 2026, best), cell(F, 2024, 2026, best), cell(M, 2024, 2026, best)
        won = sum(1 for k in keys if cell(R, 2020, 2023, k)[1] > max(cell(F, 2020, 2023, k)[1], cell(M, 2020, 2023, k)[1])
                  and cell(R, 2024, 2026, k)[1] > max(cell(F, 2024, 2026, k)[1], cell(M, 2024, 2026, k)[1]))
        ok_ = b[2] >= 3.0 and b[1] > max(fb[1], mb[1]) and won >= 8
        if ok_: alive.append(name)
        print(f" {name:42} {int(best[0]):2d}pt 1:{best[1]} | {a[0]:6d} {a[1]:+.3f} | {b[0]:6d} {b[1]:+.3f} {fb[1]:+.3f} {mb[1]:+.3f} {b[2]:5.2f} |   {won:2d}/16   | {'ALIVE' if ok_ else 'no'}", flush=True)
    print(f"\nALIVE: {alive or 'none'}   (by chance alone ~1 of 16 could pass; any ALIVE idea goes to ES / YM next)")
