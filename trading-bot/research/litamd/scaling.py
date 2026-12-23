"""LIT AMD signals as a scale-in / scale-out position (23 Dec 2026). Run on the PC:  python scaling.py
Rules (1 MNQ per signal, filled at the next bar's open):
  flat -> a signal opens 1 contract its way
  signal WITH the position  -> add 1 (up to the cap)
  signal AGAINST the position -> take 1 off; the Nth against-signal in a row -> close everything and open 1 the new way
  RTH mode: signals 09:30-15:30 NY only, flat at 15:55.  24h mode: every signal, positions held overnight.
Costs: $1.50 per MNQ per side (commission + 1 tick). Equity marked to market at every session close (17:00 NY).
Placebo: same signal times, directions shuffled at random (does the DIRECTION carry information?)."""
import os, sys, random, itertools, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from litamd_bt import run, resample
from litamd_big import load
PV, SIDE = 2.0, 1.5
FADE = "fade" in sys.argv
mins = lambda t: t.hour * 60 + t.minute

def engine(ts, O, C, sigs, N, cap, rth):
    S = {}
    for i, d, *_ in sigs:
        if not rth or 570 <= mins(ts[i]) < 930: S[i] = d
    n = len(C); p = 0; cash = 0.0; cost = 0.0; con = 0; pend = None; eq = []; maxp = 0; inmk = 0; traded = 0; yr = {}
    for j in range(n):
        t = ts[j]
        if pend is not None:                                  # fill at this bar's open
            delta = pend - p; cash -= delta * O[j] * PV; cost += abs(delta) * SIDE; traded += abs(delta); p = pend; pend = None
        if rth and p and mins(t) >= 955 and mins(t) < 1020: pend = 0; con = 0   # flat 15:55 (filled next bar)
        d = S.get(j)
        if d is not None and pend is None:
            if p == 0: tgt = d; con = 0
            elif (p > 0) == (d > 0): tgt = p + d if abs(p) < cap else p; con = 0
            else:
                con += 1; tgt = d if con >= N else p + d
                if con >= N: con = 0
            if tgt != p: pend = tgt
        maxp = max(maxp, abs(p)); inmk += p != 0
        if j + 1 == n or (mins(ts[j + 1]) >= 1020 and mins(t) < 1020) or ts[j + 1].date() != t.date() and mins(t) < 1020:
            v = cash + p * C[j] * PV - cost; eq.append((t, v)); yr[t.year] = v
    pk = dd = 0.0
    for _, v in eq: pk = max(pk, v); dd = max(dd, pk - v)
    ys = sorted(yr); py = {}; prev = 0.0
    for y in ys: py[y] = yr[y] - prev; prev = yr[y]
    return dict(tot=eq[-1][1] if eq else 0, dd=dd, maxp=maxp, inmk=100 * inmk / n, traded=traded, years=py, cost=cost)

def main():
    T0 = time.time(); ts1, b1 = load(); out = []
    P = lambda s="": (print(s), out.append(s))
    P(f"# LIT AMD scale-in / scale-out test{' - FADED (opposite of every signal)' if FADE else ''}\n\nData {ts1[0]} -> {ts1[-1]}, 1 MNQ per signal, $1.50/side costs.\n")
    P(f"{'chart':5s} {'mode':4s} {'N':>2s} {'cap':>4s} {'total $':>10s} {'maxDD $':>9s} {'max pos':>7s} {'in mkt':>7s} {'contracts':>9s} {'costs $':>8s}  years +/-")
    best = None
    for m in (1, 5):
        ts, bars = resample(ts1, b1, m); O, H, L, C, sigs = run(ts, bars, {"piv": 3, "sweep": True})
        if FADE: sigs = [(i, -d) + tuple(r) for i, d, *r in sigs]   # do the OPPOSITE of every signal
        for rth, N, cap in itertools.product((True, False), (2, 3, 4, 5), (5, 10, 999)):
            r = engine(ts, O, C, sigs, N, cap, rth); pos = sum(v > 0 for v in r["years"].values())
            P(f"{m}m    {'RTH' if rth else '24h':4s} {N:2d} {cap if cap < 999 else 'inf':>4} {r['tot']:10.0f} {r['dd']:9.0f} {r['maxp']:7d} {r['inmk']:6.0f}% {r['traded']:9d} {r['cost']:8.0f}  {pos}/{len(r['years'])}")
            if m == 1 and rth and N == 4 and cap == 10: best = (ts, O, C, sigs, r)
        print(f"  ({time.time()-T0:.0f}s)")
    ts, O, C, sigs, r = best
    P("\n## Your rules exactly (1m chart, RTH, 4 in a row, cap 10) - by year\n")
    for y, v in r["years"].items(): P(f"{y}: ${v:9.0f}")
    P("\n## Placebo: same signal times, random directions (200 runs)\n")
    random.seed(9); res = []
    for _ in range(200):
        fake = [(i, random.choice((1, -1))) for i, *_ in sigs]; res.append(engine(ts, O, C, fake, 4, 10, True)["tot"])
    res.sort(); P(f"real ${r['tot']:.0f} vs random-direction median ${res[100]:.0f}, 95th ${res[190]:.0f} -> random beats real {sum(x >= r['tot'] for x in res)/2:.0f}% of the time")
    P(f"\n({time.time()-T0:.0f}s)")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scaling_fade_report.md" if FADE else "scaling_report.md"), "w").write("\n".join(out) + "\n")

if __name__ == "__main__": main()
