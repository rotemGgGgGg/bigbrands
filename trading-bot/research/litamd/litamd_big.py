"""LIT AMD - the big honest test (23 Dec 2026). Run on the PC that has the Databento data:
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research\\litamd
    python litamd_big.py
Data: $EDGE_DATA/databento/NQ.npz (1-min NQ, t = epoch minutes, o h l c [v]); falls back to the 2-month botnq CSVs.
What it does (nothing is chosen on the data it is judged on):
  1. signals of the indicator (exact port in litamd_bt.run) on 1m and 5m charts, all years
  2. every trade of every combo (exits x filters) computed once
  3. WALK-FORWARD: every 3 months, pick the combo with the best $ over the previous 12 months (>= 30 trades), trade it
     blind for the next 3 months; only those blind months count
  4. FIXED SPLIT: first 60 % of the history picks one combo, last 40 % judges it once
  5. year by year + up months vs down months for the baseline (all signals, fixed 2R) and the WF picks
  6. placebo on the out-of-sample part: random entry times, same sides and stop sizes, same exit (300 runs)
Costs: $15 per NQ-equivalent round trip (1 tick slippage each side + commission). Results in big_report.md."""
import os, sys, random, itertools, time
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from litamd_bt import run, resample, load as load_csv

PV, COST = 20.0, 15.0
FADE = "fade" in sys.argv
mins = lambda t: t.hour * 60 + t.minute

def load():
    p = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento", "NQ.npz")
    if not os.path.exists(p):
        print("!! NQ.npz not found at", p, "- using the 2-month CSVs (demo only)"); return load_csv()
    import numpy as np, pandas as pd
    z = np.load(p); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    o, h, l, c = (z[k].astype(float) for k in "ohlc")
    ok = np.isfinite(o) & np.isfinite(c) & (h >= l)
    ts = list(t[ok].to_pydatetime()); bars = list(zip(o[ok], h[ok], l[ok], c[ok]))
    print(f"NQ.npz: {ts[0]} -> {ts[-1]}, {len(ts):,} 1-min bars"); return ts, bars

def sim_all(ts, O, H, L, C, sigs, X, F):
    """one trade at a time; walks only from each signal to its exit"""
    out = []; nxt = -1; n = len(C)
    for i, d, k, z in sigs:
        if i <= nxt or i >= n - 1: continue
        if not (F["t0"] <= mins(ts[i]) < F["t1"]) or k not in F["kinds"] or (F["side"] and d != F["side"]): continue
        st = ((z if z is not None else L[i]) - 1) if d == 1 else ((z if z is not None else H[i]) + 1)
        if not (F["rmin"] <= (C[i] - st) * d <= F["rmax"]): continue
        e = O[i + 1]; rk = (e - st) * d
        if rk <= 0: continue
        q, pnl, stop, t1d, best, j, bars = 1.0, 0.0, st, False, e, i + 1, 0
        T1 = e + d * X["t1"] * rk; T2 = e + d * X["t2"] * rk if X["t2"] else None; day = ts[i].date()
        while j < n:
            if not (570 <= mins(ts[j]) < 955) or ts[j].date() != day: pnl += q * (O[j] - e) * d; q = 0; break
            o, h, l = O[j], H[j], L[j]
            if (l <= stop) if d == 1 else (h >= stop): pnl += q * (((stop if stop <= o else o) if d == 1 else (stop if stop >= o else o)) - e) * d; q = 0; break
            ns = stop
            if not t1d and ((h >= T1) if d == 1 else (l <= T1)):
                t1d = True; pnl += X["p1"] * (T1 - e) * d; q -= X["p1"]
                if X["be"]: ns = e + d * X["be_off"] * rk
            if q > 1e-9 and T2 is not None and ((h >= T2) if d == 1 else (l <= T2)): pnl += q * (T2 - e) * d; q = 0; break
            if q <= 1e-9: break
            best = max(best, h) if d == 1 else min(best, l)
            if X["trail"] and t1d: tt = best - d * X["trail"] * rk; ns = max(ns, tt) if d == 1 else min(ns, tt)
            bars += 1
            if X["tstop"] and bars >= X["tstop"] and not t1d and (C[j] - e) * d < 0.5 * rk: pnl += q * (C[j] - e) * d; q = 0; break
            stop = ns; j += 1
        if q > 1e-9: pnl += q * (C[min(j, n - 1)] - e) * d
        usd = pnl * PV - COST; out.append((ts[i], d, usd, usd / (rk * PV))); nxt = j
    return out

EX = {
  "2R": dict(t1=2, p1=1, t2=None, be=False, be_off=0, trail=0, tstop=0), "3R": dict(t1=3, p1=1, t2=None, be=False, be_off=0, trail=0, tstop=0),
  "1R": dict(t1=1, p1=1, t2=None, be=False, be_off=0, trail=0, tstop=0), "1.5R": dict(t1=1.5, p1=1, t2=None, be=False, be_off=0, trail=0, tstop=0),
  "50%@1R BE ->3R": dict(t1=1, p1=.5, t2=3, be=True, be_off=0, trail=0, tstop=0), "50%@1R BE runnerEOD": dict(t1=1, p1=.5, t2=None, be=True, be_off=0, trail=0, tstop=0),
  "50%@2R runner trail1R": dict(t1=2, p1=.5, t2=None, be=True, be_off=0, trail=1, tstop=0), "50%@1R runner trail1R": dict(t1=1, p1=.5, t2=None, be=True, be_off=0, trail=1, tstop=0),
  "BE+.2R@1R trail1.5R": dict(t1=1, p1=0, t2=None, be=True, be_off=.2, trail=1.5, tstop=0), "2R tstop30": dict(t1=2, p1=1, t2=None, be=False, be_off=0, trail=0, tstop=30),
}
ALL = ("poi", "chain", "smt")
FL = {"all RTH": dict(t0=570, t1=930, kinds=ALL, side=0, rmin=0, rmax=1e9), "all AM": dict(t0=570, t1=690, kinds=ALL, side=0, rmin=0, rmax=1e9),
      "longs": dict(t0=570, t1=930, kinds=ALL, side=1, rmin=0, rmax=1e9), "shorts": dict(t0=570, t1=930, kinds=ALL, side=-1, rmin=0, rmax=1e9),
      "risk 4-40": dict(t0=570, t1=930, kinds=ALL, side=0, rmin=4, rmax=40), "poi only": dict(t0=570, t1=930, kinds=("poi",), side=0, rmin=0, rmax=1e9),
      "chain+smt": dict(t0=570, t1=930, kinds=("chain", "smt"), side=0, rmin=0, rmax=1e9)}

def st(tr):
    if not tr: return dict(n=0, win=0, avg=0, R=0, pf=0, tot=0, dd=0)
    tot = sum(t[2] for t in tr); g = sum(t[2] for t in tr if t[2] > 0); ls = -sum(t[2] for t in tr if t[2] <= 0); eq = pk = dd = 0
    for t in tr: eq += t[2]; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(n=len(tr), win=100 * sum(t[2] > 0 for t in tr) / len(tr), avg=tot / len(tr), R=sum(t[3] for t in tr) / len(tr), pf=g / ls if ls else 99, tot=tot, dd=dd)
fmt = lambda s: f"n={s['n']:5d} win {s['win']:4.0f}% avg ${s['avg']:7.1f} ({s['R']:+.2f}R) PF {s['pf']:4.2f} total ${s['tot']:9.0f} maxDD ${s['dd']:7.0f}"

def main():
    T0 = time.time(); ts1, b1 = load(); lines = []
    P = lambda s="": (print(s), lines.append(s))
    P(f"# LIT AMD big test{' - FADED' if FADE else ''} - {datetime.now():%Y-%m-%d %H:%M}\n\nData {ts1[0]} -> {ts1[-1]} ({len(ts1):,} 1m bars). 1 NQ-equivalent, ${COST:.0f} costs per trade.\n")
    TR = {}
    for m in (1, 5):
        ts, bars = resample(ts1, b1, m); O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
        if FADE: sigs = [(i, -d, k, 2 * C[i] - (z if z is not None else (L[i] if d == 1 else H[i])) + (2 if d == 1 else -2)) for i, d, k, z in sigs]   # opposite side, same risk
        P(f"{m}m chart: {len(sigs):,} raw signals ({time.time()-T0:.0f}s)")
        for (fn, F), (xn, X) in itertools.product(FL.items(), EX.items()): TR[(m, fn, xn)] = sim_all(ts, O, H, L, C, sigs, X, F)
        if m == 1: base = (ts, O, H, L, C, sigs)
    keys = list(TR); start, end = ts1[0], ts1[-1]
    # ---- walk-forward 12m pick -> 3m blind
    wf = []; picks = []; cur = start + timedelta(days=365)
    while cur < end:
        nx = cur + timedelta(days=91); best = None
        for k in keys:
            IS = [t for t in TR[k] if cur - timedelta(days=365) <= t[0] < cur]
            if len(IS) >= 30:
                v = sum(t[2] for t in IS)
                if best is None or v > best[0]: best = (v, k)
        if best: wf += [t for t in TR[best[1]] if cur <= t[0] < nx]; picks.append((cur.date(), best[1]))
        cur = nx
    P("\n## 1. Walk-forward (pick on 12 months, trade the next 3 blind) - THE honest number\n")
    P(fmt(st(wf)) if wf else "not enough history (needs > 15 months)")
    for d, k in picks[-8:]: P(f"  from {d}: picked {k}")
    # ---- fixed split
    cut = start + (end - start) * 0.6; best = max(keys, key=lambda k: sum(t[2] for t in TR[k] if t[0] < cut) if sum(t[0] < cut for t in TR[k]) >= 30 else -1e18)
    P(f"\n## 2. Fixed split - choose on {start:%Y-%m-%d}..{cut:%Y-%m-%d}, judge {cut:%Y-%m-%d}..{end:%Y-%m-%d} once\n")
    P(f"picked {best}\n  in-sample : {fmt(st([t for t in TR[best] if t[0] < cut]))}\n  OUT-sample: {fmt(st([t for t in TR[best] if t[0] >= cut]))}")
    bk = (1, "all RTH", "2R"); P(f"baseline {bk} out-sample: {fmt(st([t for t in TR[bk] if t[0] >= cut]))}")
    # ---- by year
    P("\n## 3. By year (baseline 1m / all signals / fixed 2R  |  walk-forward)\n")
    for y in sorted({t[0].year for t in TR[bk]}):
        a = st([t for t in TR[bk] if t[0].year == y]); b = st([t for t in wf if t[0].year == y])
        P(f"{y}: base n={a['n']:4d} ${a['tot']:8.0f} PF {a['pf']:4.2f}  |  WF n={b['n']:4d} ${b['tot']:8.0f}")
    ts, O, H, L, C, sigs = base
    mo = {}
    for i in range(1, len(C)):
        if ts[i].month != ts[i - 1].month: mo[(ts[i - 1].year, ts[i - 1].month)] = C[i - 1]
    up = lambda t: mo.get((t.year, t.month), 0) >= mo.get(((t.year if t.month > 1 else t.year - 1), (t.month - 1 or 12)), 1e18)
    P(f"\nbaseline in UP months  : {fmt(st([t for t in TR[bk] if up(t[0])]))}\nbaseline in DOWN months: {fmt(st([t for t in TR[bk] if not up(t[0])]))}")
    for s, nm in ((1, "longs"), (-1, "shorts")): P(f"baseline {nm:6s}: {fmt(st([t for t in TR[bk] if t[1] == s]))}")
    # ---- placebo on out-of-sample, baseline exit
    P("\n## 4. Placebo (out-of-sample part): random times, same sides + stop sizes, fixed 2R, 300 runs\n")
    oos = [s for s in sigs if ts[s[0]] >= cut]; rth = [i for i in range(len(C) - 1) if ts[i] >= cut and 570 <= mins(ts[i]) < 930]
    rks = [((s[3] if s[3] is not None else (L[s[0]] if s[1] == 1 else H[s[0]])) - (1 if s[1] == 1 else -1) - C[s[0]]) * -s[1] for s in oos]; rks = [r for r in rks if r > 0] or [5.0]
    real = sum(t[2] for t in TR[bk] if t[0] >= cut); random.seed(7); res = []
    for _ in range(300):
        fake = sorted((i, s[1], "poi", C[i] - s[1] * (random.choice(rks) - 1)) for i, s in zip(random.sample(rth, min(len(oos), len(rth))), oos))
        res.append(sum(t[2] for t in sim_all(ts, O, H, L, C, fake, EX["2R"], dict(FL["all RTH"], kinds=("poi",)))))
    res.sort(); P(f"real ${real:.0f} vs random median ${res[150]:.0f}, 95th ${res[285]:.0f} -> random beats real {sum(r >= real for r in res)/3:.0f}% of the time")
    P(f"\nTested {len(keys)} combos. Rule: trade it only if the walk-forward total AND the out-of-sample total are clearly > 0 AND the placebo is beaten in >= 95 % of runs.\n({time.time()-T0:.0f}s)")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "big_fade_report.md" if FADE else "big_report.md"), "w").write("\n".join(lines) + "\n")

if __name__ == "__main__": main()
