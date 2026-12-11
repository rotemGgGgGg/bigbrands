"""Pound and gold, pre-registered in PLAN.md (F1, G1, G2). Reads $EDGE_DATA/duka/<SYM>.npz from multi/duka.py.
Usage: python trading-bot/research/fxgold/fxgold.py    -> prints and writes fxgold/fxgold_results.txt"""
import os, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "duka")
LON, NY, UTC = ZoneInfo("Europe/London"), ZoneInfo("America/New_York"), dt.timezone.utc
COST = {"GBPUSD": 0.00015, "XAUUSD": 0.40, "XAGUSD": 0.03}
SPLIT = 2020
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def load(sym):
    f = os.path.join(DATA, sym + ".npz")
    if not os.path.exists(f): sys.exit(f"missing {f}: run python trading-bot/research/multi/duka.py {sym}")
    z = np.load(f); t = z["t"].astype(np.int64); o = np.argsort(t)
    return t[o], z["c"].astype(float)[o]

def at(T, C, when, tol=5):
    """close of the last minute at or before `when` (aware datetime), within tol minutes; None if none."""
    m = int(when.astimezone(UTC).timestamp() // 60); i = np.searchsorted(T, m, side="right") - 1
    return C[i] if i >= 0 and m - T[i] <= tol else None

def days(T):
    d = np.unique((T // 1440).astype(np.int64))
    out = [dt.date(1970, 1, 1) + dt.timedelta(int(x)) for x in d]
    return [x for x in out if x.weekday() < 5 and x.year >= 2012]                 # the plan starts in 2012 (some files go back further)

def local(d, hh, mm, tz): return dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)

def stats(r, yrs):
    r = np.asarray(r, float)
    if len(r) < 5: return dict(n=len(r), mean=np.nan, t=np.nan, win=np.nan, yup=np.nan)
    by = {}
    for x, y in zip(r, yrs): by.setdefault(y, []).append(x)
    yup = np.mean([np.sum(v) > 0 for v in by.values()])
    return dict(n=len(r), mean=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if r.std() > 0 else np.nan, win=(r > 0).mean(), yup=yup)

def fmt(s, unit): return f"n {s['n']:4d}  mean {s['mean']*unit:+8.3f}  t {s['t']:+5.2f}  win {s['win']*100:4.1f}%  years+ {s['yup']*100:3.0f}%"

def trade(T, C, d0, d1, side, cost):
    a, b = at(T, C, d0), at(T, C, d1)
    if a is None or b is None: return None
    return side * (b - a) / a - cost / a

def placebo_time(T, C, dlist, length_min, side_fn, cost, real_mean, draws=1000, tz=LON, seed=1):
    rng = np.random.default_rng(seed); means = []
    for _ in range(draws):
        start = rng.integers(7 * 60, 20 * 60 - length_min); r = []
        for d in dlist:
            s = local(d, 0, 0, tz) + dt.timedelta(minutes=int(start)); x = trade(T, C, s, s + dt.timedelta(minutes=length_min), side_fn(d), cost)
            if x is not None: r.append(x)
        if r: means.append(np.mean(r))
    return float(np.mean(np.array(means) >= real_mean)) if means else np.nan

def placebo_side(oos, draws=2000, seed=2):
    """oos: rows (date, ret at 1x cost, ret at 2x cost). A random side per trade on the raw move, cost still paid:
    share of draws whose mean is >= the real mean."""
    rng = np.random.default_rng(seed); x1 = np.array([x[1] for x in oos]); c = x1 - np.array([x[2] for x in oos]); raw = x1 + c
    real = x1.mean()
    return float(np.mean([(raw * rng.choice([-1, 1], len(raw)) - c).mean() >= real for _ in range(draws)]))

def judge(name, rows, unit, unitname, extra=None):
    """rows: list of (date, return, return_at_2x_costs)."""
    for lab, keep in (("2012-19", lambda y: y < SPLIT), (f"{SPLIT}-end", lambda y: y >= SPLIT)):
        rr = [x for x in rows if keep(x[0].year)]
        say(f"  {name:34s} {lab:9s} {fmt(stats([x[1] for x in rr], [x[0].year for x in rr]), unit)} {unitname}")

# ------------------------------------------------------------------ F1 GBPUSD month-end fix
def f1():
    say("\nF1 GBPUSD month-end 16:00 London fix, sign = S&P 500 month to date")
    T, C = load("GBPUSD"); TS, CS = load("USA500IDXUSD")
    ds = days(T); me = []
    for i, d in enumerate(ds):
        if i + 1 == len(ds) or ds[i + 1].month != d.month: me.append(d)
    me = me[:-1] if me and me[-1] == ds[-1] else me                             # the last day in the file may not be month-end
    prev_close = {}
    for i, d in enumerate(me):
        if i: prev_close[d] = me[i - 1]
    def sign(d, hh):
        if d not in prev_close: return 0
        a = at(TS, CS, local(prev_close[d], 16, 0, NY), tol=60); b = at(TS, CS, local(d, hh, 0, LON), tol=30)
        return 0 if a is None or b is None else (1 if b > a else -1)
    best = None
    for hh in (10, 13, 15):
        rows = []
        for d in me:
            s = sign(d, hh)
            if not s: continue
            x = trade(T, C, local(d, hh, 0, LON), local(d, 16, 0, LON), s, COST["GBPUSD"]); x2 = trade(T, C, local(d, hh, 0, LON), local(d, 16, 0, LON), s, 2 * COST["GBPUSD"])
            if x is not None: rows.append((d, x, x2))
        judge(f"entry {hh}:00 London", rows, 1e4, "bp")
        isr = [x[1] for x in rows if x[0].year < SPLIT]; tis = stats(isr, [0] * len(isr))["t"]
        if best is None or (tis == tis and tis > best[0]): best = (tis, hh, rows)
    _, hh, rows = best; say(f"  chosen on 2012-19: entry {hh}:00")
    oos = [x for x in rows if x[0].year >= SPLIT]; r = [x[1] for x in oos]
    s = stats(r, [x[0].year for x in oos]); s2 = stats([x[2] for x in oos], [x[0].year for x in oos])
    # control: same rule on the 10 business days before month-end
    ctl = []
    for d in me:
        i = ds.index(d)
        for k in range(1, 11):
            if i - k < 0: break
            c = ds[i - k]; sg = 0
            if d in prev_close:
                a = at(TS, CS, local(prev_close[d], 16, 0, NY), tol=60); b = at(TS, CS, local(c, hh, 0, LON), tol=30)
                sg = 0 if a is None or b is None else (1 if b > a else -1)
            if sg and c.year >= SPLIT:
                x = trade(T, C, local(c, hh, 0, LON), local(c, 16, 0, LON), sg, COST["GBPUSD"])
                if x is not None: ctl.append((c, x))
    say(f"  control, 10 days before month-end  {fmt(stats([x[1] for x in ctl], [x[0].year for x in ctl]), 1e4)} bp")
    signs = {d: sign(d, hh) for d in [x[0] for x in oos]}
    pt = placebo_time(T, C, [x[0] for x in oos], (16 - hh) * 60, lambda d: signs[d], COST["GBPUSD"], s["mean"])
    ps = placebo_side(oos)
    verdict(f"F1 (entry {hh}:00)", s, s2, pt, ps, 1e4, "bp")

# ------------------------------------------------------------------ G1 gold fix drift, G2 gold night
def window_rows(T, C, ds, mk, side, cost):
    rows = []
    for d in ds:
        a, b = mk(d)
        x = trade(T, C, a, b, side, cost); x2 = trade(T, C, a, b, side, 2 * cost)
        if x is not None: rows.append((d, x, x2))
    return rows

def pick_side_and_judge(name, T, C, ds, mk, cost):
    raw = window_rows(T, C, ds, mk, 1, 0.0)
    m = np.mean([x[1] for x in raw if x[0].year < SPLIT]); side = 1 if m > 0 else -1
    rows = window_rows(T, C, ds, mk, side, cost)
    judge(f"{name} ({'long' if side > 0 else 'short'})", rows, 1e4, "bp")
    isr = [x[1] for x in rows if x[0].year < SPLIT]
    return stats(isr, [0] * len(isr))["t"], side, rows

def g():
    T, C = load("XAUUSD"); ds = days(T); cost = COST["XAUUSD"]
    say("\nG1 gold, the window before the London fix (side chosen on 2012-19)")
    am = lambda d: (local(d, 9, 30, LON), local(d, 10, 30, LON)); pm = lambda d: (local(d, 14, 0, LON), local(d, 15, 0, LON))
    res = []
    for name, mk in (("AM 09:30-10:30", am), ("PM 14:00-15:00", pm)):
        res.append((name, mk) + pick_side_and_judge(name, T, C, ds, mk, cost))
    # both = the AM and PM trades of the same day, each with its own side
    both = sorted([x for r in res for x in r[4]], key=lambda x: x[0])
    judge("both", both, 1e4, "bp")
    isb = [x[1] for x in both if x[0].year < SPLIT]; tb = stats(isb, [0] * len(isb))["t"]
    cands = [(r[2], r[0], r) for r in res] + [(tb, "both", None)]
    tbest, nm, r = max(cands, key=lambda x: -9 if x[0] != x[0] else x[0]); say(f"  chosen on 2012-19: {nm}")
    if r is None:
        rows = both; length = 60; side_fn = lambda d, s_=res[0][3]: s_          # time placebo for "both": the AM leg's side
    else:
        rows = r[4]; length = 60; side = r[3]; side_fn = lambda d, s=side: s
    oos = [x for x in rows if x[0].year >= SPLIT]
    s = stats([x[1] for x in oos], [x[0].year for x in oos]); s2 = stats([x[2] for x in oos], [x[0].year for x in oos])
    pt = placebo_time(T, C, sorted({x[0] for x in oos}), length, side_fn, cost, s["mean"])
    verdict(f"G1 ({nm})", s, s2, pt, placebo_side(oos), 1e4, "bp")

    say("\nG2 gold night, 18:00 New York -> next day London (side chosen on 2012-19)")
    def night(hh):
        def mk(d):
            nxt = d + dt.timedelta(days=3 if d.weekday() == 4 else 1)
            return local(d, 18, 0, NY), local(nxt, hh, 0, LON)
        return mk
    res = [(f"to {hh:02d}:00 London", ) + pick_side_and_judge(f"to {hh:02d}:00 London", T, C, ds, night(hh), cost) for hh in (3, 8)]
    us = window_rows(T, C, ds, lambda d: (local(d, 9, 30, NY), local(d, 16, 0, NY)), 1, cost)
    judge("control: US hours 09:30-16:00 NY, long", us, 1e4, "bp")
    tbest, sd, rows = max(((r[1], r[2], r[3]) for r in res), key=lambda x: -9 if x[0] != x[0] else x[0])
    nm = [r[0] for r in res if r[3] is rows][0]; say(f"  chosen on 2012-19: {nm}")
    oos = [x for x in rows if x[0].year >= SPLIT]
    s = stats([x[1] for x in oos], [x[0].year for x in oos]); s2 = stats([x[2] for x in oos], [x[0].year for x in oos])
    a0, b0 = night(3 if "03" in nm else 8)(dt.date(2021, 3, 1)); length = int((b0 - a0).total_seconds() // 60)
    pt = placebo_time(T, C, [x[0] for x in oos], min(length, 13 * 60 - 1), lambda d, s_=sd: s_, cost, s["mean"], draws=300)
    verdict(f"G2 ({nm})", s, s2, pt, placebo_side(oos), 1e4, "bp")

def g4(sym="XAGUSD"):
    say(f"\nG4 {sym}: long 18:00 New York -> 08:00 London, and short 09:30 -> 16:00 New York (fixed, judged on all years)")
    T, C = load(sym); ds = days(T); cost = COST[sym]
    def night(d):
        nxt = d + dt.timedelta(days=3 if d.weekday() == 4 else 1); return local(d, 18, 0, NY), local(nxt, 8, 0, LON)
    nl = {x[0]: x for x in window_rows(T, C, ds, night, 1, cost)}
    ds_ = {x[0]: x for x in window_rows(T, C, ds, lambda d: (local(d, 9, 30, NY), local(d, 16, 0, NY)), -1, cost)}
    both = [(d, nl[d][1] + ds_[d][1], nl[d][2] + ds_[d][2]) for d in sorted(set(nl) & set(ds_))]
    for nm, rows in (("night long", list(nl.values())), ("day short", list(ds_.values())), ("both legs", both)):
        rows = sorted(rows, key=lambda x: x[0])
        say(f"  {nm:12s} 2012-end  {fmt(stats([x[1] for x in rows], [x[0].year for x in rows]), 1e4)} bp")
    s = stats([x[1] for x in both], [x[0].year for x in both]); s2 = stats([x[2] for x in both], [x[0].year for x in both])
    # time placebo: both legs moved to random start hours, same lengths, same days
    rng = np.random.default_rng(4); means = []; dl = [x[0] for x in both]
    for _ in range(200):
        a1, a2 = rng.integers(0, 24 * 60, 2); r = []
        for d in dl:
            s1 = local(d, 0, 0, NY) + dt.timedelta(minutes=int(a1)); s2_ = local(d, 0, 0, NY) + dt.timedelta(minutes=int(a2))
            x1 = trade(T, C, s1, s1 + dt.timedelta(hours=9), 1, cost); x2 = trade(T, C, s2_, s2_ + dt.timedelta(minutes=390), -1, cost)
            if x1 is not None and x2 is not None: r.append(x1 + x2)
        if r: means.append(np.mean(r))
    pt = float(np.mean(np.array(means) >= s["mean"])) if means else np.nan
    gates = [("t >= 2.0", s["t"] >= 2.0), ("> 0 at 2x costs", s2["mean"] > 0), ("years+ >= 60%", s["yup"] >= 0.6), ("time placebo p < 0.05", pt < 0.05)]
    say(f"  JUDGED 2012-end: {fmt(s, 1e4)} bp | 2x costs {s2['mean']*1e4:+.3f} bp | time placebo p {pt:.3f}")
    say(f"  G4 {sym}: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")

def verdict(name, s, s2, pt, ps, unit, un):
    gates = [("t >= 2.0", s["t"] >= 2.0), ("> 0 at 2x costs", s2["mean"] > 0), ("years+ >= 60%", s["yup"] >= 0.6), ("time placebo p < 0.05", pt < 0.05), ("side placebo p < 0.05", ps < 0.05)]
    say(f"  JUDGED {SPLIT}-end: {fmt(s, unit)} {un} | 2x costs {s2['mean']*unit:+.3f} {un} | time placebo p {pt:.3f} | side placebo p {ps:.3f}")
    say(f"  {name}: " + ", ".join(f"{g} {'OK' if ok else 'FAIL'}" for g, ok in gates) + f"  ->  {'PASS' if all(ok for _, ok in gates) else 'DEAD'}")

if __name__ == "__main__":
    say(f"Pound and gold, pre-registered (fxgold/PLAN.md). Data {DATA}. Choice 2012-19, judged {SPLIT}-end. Returns after costs.")
    for fn in ((g4,) if "--g4" in sys.argv else (f1, g)):
        try: fn()
        except SystemExit as e: say(f"  skipped: {e}")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g4_results.txt" if "--g4" in sys.argv else "fxgold_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
