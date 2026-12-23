"""+4 / 60 with a LIMIT order at the range edge instead of a stop order. Two readings, because a buy limit at the range high cannot rest
there while price is below it (it would fill at once):
  follow  his direction: the touch arms a limit at the edge, it fills when price comes back to the edge (until the window ends)
  fade    a limit that really rests at the edge from the end of the range: sell at the high, buy at the low (the opposite of his trades)
Fill rule b = 0 / 1 / 2 ticks: price must trade at the edge, or that many ticks beyond it on the far side of the limit. Fill price = the edge.
  ticks  a follow order can fill only at a later timestamp than the touch; target needs a trade at +4.25; the stop fills at the actual tick
  bars   a 1-minute bar hides the order of events around the entry, so both ends are computed: worst (the target counts in the entry bar only
         if the bar closes beyond it, a follow fill in the touch bar needs its close) and best (the entry bar's extremes count for us).
         After the entry bar the stop is first.
  mix    each bar trade takes its best or its worst version, with the share that makes the bars equal the ticks on the tick year
    python limit_fill.py bars ; ticks ; mix    -> BT_TMP/pay_lim_<worst|best|worstY|bestY|ticks|mix>_<follow|fade>_<b>.bin/.json (Y = tick year)"""
import os, sys, glob, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); T = os.environ["BT_TMP"]
from gap_dates import NFP, CPI, FOMC
WIN = {1: (0, 360, 600), 2: (540, 605, 780)}; TP, TT, SL, END = 4.0, 4.25, 60.0, 960
COLS = "di m0 m1 p mf ma bl win bot".split(); FIRST, YEAR, LAST = (pd.Timestamp(x) for x in ("2023-10-23", "2025-12-16", "2026-12-11"))


def blocked(d, m0, m1):
    ev = 510 if d in NFP or d in CPI else 840 if d in FOMC else None
    return int(ev is not None and m0 <= ev + 2 and m1 >= ev - 2)


def path(name, mode, b, ext): return os.path.join(T, f"pay_lim_{name}_{mode}_{b}.{ext}")


def save(rows, name, days):                                                              # row: mode, b, date, m0, m1, p, mf, ma, bl, win, bot, side
    D = pd.DataFrame([r[:11] for r in rows], columns=["mode", "b", "date"] + COLS[1:]); ix = {str(d.date()): i for i, d in enumerate(days)}
    D["di"] = [ix[str(d.date())] for d in D.date]
    for (mode, b), g in D.groupby(["mode", "b"]):
        g = g.sort_values(["di", "m0"]); g[COLS].astype(np.float32).values.tofile(path(name, mode, b, "bin")); n = g.p - .67
        json.dump(dict(days=list(ix), sets=[dict(kind="bot", seed=0, tp=4, sl=60, tx=0, a=0, b=len(g))]), open(path(name, mode, b, "json"), "w"))
        print(f"{name:6s} {mode:6s} {b} ticks | trades {len(g):5d} | win {g.win.mean():.1%} | after commission {n.mean():+.2f} pts = ${2 * n.mean():+.2f} | t {n.mean() / n.std() * len(g) ** .5:+.1f}")


def first(x): return int(x.argmax()) if x.any() else 10**9


def bars():
    import big_base as B
    from big_base import Z, DAYS
    R = dict(worst=[], best=[])
    for bot, (a, b0, u) in WIN.items():
        for di, s, m, lv, _ in B.signals(a, b0, u, 0):
            di, m, s, lv = int(di), int(m), int(s), float(lv); d = DAYS[di]
            if not FIRST <= d <= LAST: continue
            h, l, c = (Z[k][di, 360:360 + END] for k in "hlc")
            for mode, side in (("follow", s), ("fade", -s)):
                up, dn = (h - lv, lv - l) if side > 0 else (lv - l, h - lv); cl = (c - lv) * side          # best, worst, close, from the edge
                for case, out in R.items():
                    for b in (0, 1, 2):
                        q = np.nan_to_num(dn[m:u], nan=-1e9) >= b * .25
                        if mode == "follow" and case == "worst": q[0] = -cl[m] >= b * .25                   # after the touch only the close is certain
                        if not q.any(): continue
                        k = m + int(q.argmax()); U, W = (np.nan_to_num(x[k:], nan=-1e9) for x in (up, dn)); c0 = float(cl[k])
                        if case == "worst": U[0] = c0
                        if case == "best" or (mode == "follow" and k == m): W[0] = -c0
                        ia, ib = first(U >= TT), first(W >= SL); g = min(ia, ib, len(U) - 1); win = ia < ib; lose = not win and ib < 10**9
                        v = TP if win else -SL if lose else float(cl[k + np.flatnonzero(np.isfinite(cl[k:k + g + 1]))[-1]])
                        out.append((mode, b, d, k, k + g, v, TP if win else min(max(float(U[:g + 1].max()), 0), TP), SL if lose else max(float(W[:g + 1].max()), 0), blocked(d, k, k + g), int(win), bot, s))
    ds = [d for d in DAYS if FIRST <= d <= LAST]; json.dump([str(d.date()) for d in ds], open(os.path.join(T, "lim_days.json"), "w"))
    for case, r in R.items():
        save(r, case, ds); save([x for x in r if x[2] >= YEAR], case + "Y", [d for d in ds if d >= YEAR]); pd.to_pickle(r, os.path.join(T, f"lim_{case}.pkl"))


def ticks():
    days = [pd.Timestamp(x) for x in json.load(open(os.path.join(T, "pay_ticks.json")))["days"]]; best = {}
    for fn in sorted(glob.glob(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks", "MNQ *.Last.npz"))):
        z = np.load(fn); t, p = z["t"], z["p"].astype(np.float32)
        def at(d, m): return int(np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value))
        for d in days:
            e = at(d, END); vol = e - at(d, 0); base = d.tz_localize("America/New_York").tz_convert("UTC").value
            if vol < 20000 or vol <= best.get(d, (0,))[0]: continue
            R = []
            for bot, (a, b0, u) in WIN.items():
                i, j, k = at(d, a), at(d, b0), at(d, u)
                if j - i < 100 or k - j < 100: continue
                hi, lo = float(p[i:j].max()), float(p[i:j].min())
                for s, lv in ((1, hi), (-1, lo)):
                    hit = (p[j:k] - lv) * s >= 0
                    if not hit.any(): continue
                    n0 = j + int(hit.argmax()); later = int(np.searchsorted(t, t[n0], "right"))
                    for mode, side, f in (("follow", s, later), ("fade", -s, n0)):
                        for b in (0, 1, 2):
                            q = (lv - p[f:k]) * side >= b * .25
                            if not q.any(): continue
                            n = f + int(q.argmax()); x = (p[n:e] - lv) * side; ia, ib = first(x >= TT), first(x <= -SL); g = min(ia, ib, len(x) - 1); win = ia < ib
                            m0, m1 = (t[n] - base) / 6e10, (t[n + g] - base) / 6e10
                            R.append((mode, b, d, m0, m1, TP if win else float(x[g]), TP if win else min(max(float(x[:g + 1].max()), 0), TP), max(float(-x[:g + 1].min()), 0), blocked(d, m0, m1), int(win), bot, s))
            best[d] = (vol, R)
    save([r for v in best.values() for r in v[1]], "ticks", days)


def mix():
    def mean(name, mode, b): return float(np.fromfile(path(name, mode, b, "bin"), np.float32).reshape(-1, 9)[:, 3].mean())
    ds = json.load(open(os.path.join(T, "lim_days.json"))); ix = {d: i for i, d in enumerate(ds)}
    W, Q = ({(r[0], r[1], r[2], r[10], r[11]): r for r in pd.read_pickle(os.path.join(T, f"lim_{c}.pkl"))} for c in ("worst", "best"))
    for mode in ("follow", "fade"):
        for b in (0, 1, 2):
            lo, hi, tk = (mean(n, mode, b) for n in ("worstY", "bestY", "ticks")); w = min(max((tk - lo) / (hi - lo), 0), 1)
            keys = sorted(k for k in set(W) | set(Q) if k[:2] == (mode, b)); blocks, sets, ms, off = [], [], [], 0
            for sd in range(12):
                u = np.random.default_rng(sd).random(len(keys)) < w; rows = [r for r in (Q.get(k) if x else W.get(k) for k, x in zip(keys, u)) if r is not None]
                g = pd.DataFrame([(ix[str(r[2].date())],) + tuple(r[3:11]) for r in rows], columns=COLS).sort_values(["di", "m0"])
                sets.append(dict(kind="random", seed=sd, tp=4, sl=60, tx=0, a=off, b=off + len(g))); off += len(g); blocks.append(g.values.astype(np.float32)); ms.append(g.p.mean() - .67)
            np.concatenate(blocks).tofile(path("mix", mode, b, "bin")); json.dump(dict(days=ds, sets=sets), open(path("mix", mode, b, "json"), "w"))
            print(f"mix    {mode:6s} {b} ticks | tick year: worst {lo - .67:+.2f}, ticks {tk - .67:+.2f}, best {hi - .67:+.2f} -> share of best {w:.0%} | 38-month estimate {np.mean(ms):+.2f} pts = ${2 * np.mean(ms):+.2f}")


dict(bars=bars, ticks=ticks, mix=mix)[sys.argv[1]]()
