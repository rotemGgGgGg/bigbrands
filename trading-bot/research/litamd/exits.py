"""LIT AMD: exit models (partials, runners, trailing, BE, time stop) + entry filters. 1 NQ-equivalent (10 MNQ), costs $15 RT.
Conservative inside a bar: stop first, then targets; a stop moved this bar is used from the next bar on."""
import sys, random, itertools
sys.path.insert(0, "."); from litamd_bt import load, resample, run
from datetime import datetime
PV, COST = 20.0, 15.0
mins = lambda t: t.hour * 60 + t.minute

def sim(ts, O, H, L, C, sigs, X, F):
    S = {i: s for i, *s in [(s[0], s[1], s[2], s[3]) for s in sigs]}; out = []; i = 0; n = len(C)
    while i < n - 1:
        s = S.get(i)
        if s and F["t0"] <= mins(ts[i]) < F["t1"] and s[1] in F["kinds"] and (F["side"] == 0 or s[0] == F["side"]):
            d, k, z = s; st = ((z if z is not None else L[i]) - 1) if d == 1 else ((z if z is not None else H[i]) + 1); rk = (C[i] - st) * d
            if F["rmin"] <= rk <= F["rmax"]:
                e = O[i + 1]; rk = (e - st) * d
                if rk <= 0: i += 1; continue
                q = 1.0; pnl = 0.0; stop = st; t1done = False; best = e; j = i + 1; x = None; bars = 0
                T1 = e + d * X["t1"] * rk; T2 = e + d * X["t2"] * rk if X["t2"] else None
                while j < n:
                    if not (570 <= mins(ts[j]) < 955) or ts[j].date() != ts[i].date(): pnl += q * (O[j] - e) * d; q = 0; break
                    o, h, l = O[j], H[j], L[j]
                    hitS = (l <= stop) if d == 1 else (h >= stop)
                    if hitS: px = stop if ((stop <= o) if d == 1 else (stop >= o)) else o; pnl += q * (px - e) * d; q = 0; break
                    nstop = stop
                    if not t1done and ((h >= T1) if d == 1 else (l <= T1)):
                        t1done = True; pnl += X["p1"] * (T1 - e) * d; q -= X["p1"]
                        if X["be"]: nstop = e + d * X["be_off"] * rk
                    if q > 1e-9 and T2 is not None and ((h >= T2) if d == 1 else (l <= T2)): pnl += q * (T2 - e) * d; q = 0; break
                    if q <= 1e-9: break
                    best = max(best, h) if d == 1 else min(best, l)
                    if X["trail"] and t1done:   # trail the runner X["trail"] R behind the best price
                        ts_ = best - d * X["trail"] * rk; nstop = max(nstop, ts_) if d == 1 else min(nstop, ts_)
                    if X["barTrail"] and t1done: nstop = max(nstop, l) if d == 1 else min(nstop, h)
                    bars += 1
                    if X["tstop"] and bars >= X["tstop"] and not t1done and ((C[j] - e) * d < 0.5 * rk): pnl += q * (C[j] - e) * d; q = 0; break
                    stop = nstop; j += 1
                if q > 1e-9: pnl += q * (C[min(j, n - 1)] - e) * d
                usd = pnl * PV - COST; out.append((ts[i], usd, usd / (rk * PV))); i = j; continue
        i += 1
    return out

def stats(tr, cut=datetime(2026, 11, 18)):
    if not tr: return None
    tot = sum(t[1] for t in tr); w = sum(1 for t in tr if t[1] > 0); g = sum(t[1] for t in tr if t[1] > 0); ls = -sum(t[1] for t in tr if t[1] <= 0)
    eq = pk = dd = 0
    for t in tr: eq += t[1]; pk = max(pk, eq); dd = max(dd, pk - eq)
    a = sum(t[1] for t in tr if t[0] < cut); b = sum(t[1] for t in tr if t[0] >= cut)
    return dict(n=len(tr), win=100 * w / len(tr), avg=tot / len(tr), pf=g / ls if ls else 99, tot=tot, dd=dd, a=a, b=b)

if __name__ == "__main__":
    ts1, b1 = load(); ts, bars = resample(ts1, b1, 1); O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
    sg = [(i, d, k, z) for i, d, k, z in sigs]
    sigs2 = [(i, (d, k, z)) for i, d, k, z in sg]
    SIG = [(i, d, k, z) for i, d, k, z in sg]
    # map for sim: index -> (d, kind, zone)
    S_list = [(i, d, k, z) for i, d, k, z in SIG]
    def S(X, F): return sim(ts, O, H, L, C, [(i, d, k, z) for i, d, k, z in S_list], X, F)
    EX = {
      "fixed 2R":                  dict(t1=2, p1=1.0, t2=None, be=False, be_off=0, trail=0, barTrail=False, tstop=0),
      "fixed 3R":                  dict(t1=3, p1=1.0, t2=None, be=False, be_off=0, trail=0, barTrail=False, tstop=0),
      "fixed 4R":                  dict(t1=4, p1=1.0, t2=None, be=False, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @1R, BE, rest 3R":      dict(t1=1, p1=0.5, t2=3, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @1R, BE, rest 5R":      dict(t1=1, p1=0.5, t2=5, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @1R, BE, runner EOD":   dict(t1=1, p1=0.5, t2=None, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @2R, BE, runner EOD":   dict(t1=2, p1=0.5, t2=None, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "33% @1R, BE, runner EOD":   dict(t1=1, p1=0.33, t2=None, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "75% @1R, BE, runner EOD":   dict(t1=1, p1=0.75, t2=None, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "50% @1R, runner trail 1R":  dict(t1=1, p1=0.5, t2=None, be=True, be_off=0, trail=1.0, barTrail=False, tstop=0),
      "50% @1R, runner trail 2R":  dict(t1=1, p1=0.5, t2=None, be=True, be_off=0, trail=2.0, barTrail=False, tstop=0),
      "50% @2R, runner trail 1R":  dict(t1=2, p1=0.5, t2=None, be=True, be_off=0, trail=1.0, barTrail=False, tstop=0),
      "50% @1R, bar-low trail":    dict(t1=1, p1=0.5, t2=None, be=True, be_off=0, trail=0, barTrail=True, tstop=0),
      "0% @1R (BE only), EOD":     dict(t1=1, p1=0.0, t2=None, be=True, be_off=0, trail=0, barTrail=False, tstop=0),
      "BE+0.2R @1R, trail 1.5R":   dict(t1=1, p1=0.0, t2=None, be=True, be_off=0.2, trail=1.5, barTrail=False, tstop=0),
      "2R + time stop 30 bars":    dict(t1=2, p1=1.0, t2=None, be=False, be_off=0, trail=0, barTrail=False, tstop=30),
      "50% @1R, BE, 5R, tstop 30": dict(t1=1, p1=0.5, t2=5, be=True, be_off=0, trail=0, barTrail=False, tstop=30),
    }
    FL = {
      "all, RTH":            dict(t0=570, t1=930, kinds=("poi", "chain", "smt"), side=0, rmin=0, rmax=999),
      "all, 09:30-11:30":    dict(t0=570, t1=690, kinds=("poi", "chain", "smt"), side=0, rmin=0, rmax=999),
      "all, risk 4-30 pts":  dict(t0=570, t1=930, kinds=("poi", "chain", "smt"), side=0, rmin=4, rmax=30),
      "all, longs only":     dict(t0=570, t1=930, kinds=("poi", "chain", "smt"), side=1, rmin=0, rmax=999),
      "all, shorts only":    dict(t0=570, t1=930, kinds=("poi", "chain", "smt"), side=-1, rmin=0, rmax=999),
      "chain+smt only":      dict(t0=570, t1=930, kinds=("chain", "smt"), side=0, rmin=0, rmax=999),
      "smt only":            dict(t0=570, t1=930, kinds=("smt",), side=0, rmin=0, rmax=999),
      "chain only":          dict(t0=570, t1=930, kinds=("chain",), side=0, rmin=0, rmax=999),
    }
    rows = []
    for (fn, F), (xn, X) in itertools.product(FL.items(), EX.items()):
        s = stats(S(X, F))
        if s: rows.append((fn, xn, s))
    print(f"{len(rows)} combos tested (Oct19-Dec17 2026, 1m chart, 1 NQ-equiv, costs in). A = Oct19-Nov17, B = Nov18-Dec17")
    print(f"{'filter':20s} {'exit':28s} {'n':>4s} {'win':>5s} {'avg$':>7s} {'PF':>5s} {'total$':>8s} {'maxDD':>7s} {'A$':>7s} {'B$':>7s}")
    for fn, xn, s in sorted(rows, key=lambda r: -r[2]["tot"])[:25]:
        print(f"{fn:20s} {xn:28s} {s['n']:4d} {s['win']:4.0f}% {s['avg']:7.0f} {s['pf']:5.2f} {s['tot']:8.0f} {s['dd']:7.0f} {s['a']:7.0f} {s['b']:7.0f}")
    both = [r for r in rows if r[2]["a"] > 0 and r[2]["b"] > 0]
    print(f"\npositive in BOTH halves: {len(both)} of {len(rows)}")
    # placebo for the top 3 by total that are positive in both halves: random times/sides, same stop sizes, same exit
    rth = [i for i in range(len(C) - 1) if 570 <= mins(ts[i]) < 930]
    risks = []
    for i, d, k, z in S_list:
        st = ((z if z is not None else L[i]) - 1) if d == 1 else ((z if z is not None else H[i]) + 1); rk = (C[i] - st) * d
        if rk > 0: risks.append(rk)
    for fn, xn, s in sorted(both, key=lambda r: -r[2]["tot"])[:3]:
        F, X = FL[fn], EX[xn]; random.seed(3); res = []
        for _ in range(200):
            fake = [(i, random.choice((1, -1)), "poi", None) for i in random.sample(rth, len(S_list))]
            fake = [(i, d, k, C[i] - d * (random.choice(risks) - 1)) for i, d, k, z in fake]
            FF = dict(F, kinds=("poi",)); res.append(sum(t[1] for t in sim(ts, O, H, L, C, fake, X, FF)))
        res.sort(); print(f"placebo {fn} / {xn}: real ${s['tot']:.0f} vs random median ${res[100]:.0f}, 95th ${res[190]:.0f}, random>=real {sum(r >= s['tot'] for r in res)/200:.0%}  (note: {len(rows)} combos tried -> expect ~{len(rows)*0.05:.0f} lucky ones at 5%)")
