"""Two checks that do not depend on trusting the backtest code.

1. PLANTED EDGE: on a random half of the days, after the first touch of the blue zone, the price is pushed away from
   the zone (about 4 zone half-heights over the next hour). Blue-touch ideas MUST turn clearly positive on these data,
   and the same push on random days unrelated to the zone must NOT help them. If not, the engine is broken.
2. TRADE SAMPLE: 12 random real trades (NY time, entry, stop, target, result) to check by eye on a chart.

    python allo/theories_check.py
"""
import numpy as np
import theories as T

IDEAS = ["T01", "T02", "T19", "T20", "T25", "T27", "T30", "T33"]


def rebar(s):
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]
    s.update(o5=o[::5], h5=h.reshape(78, 5).max(1), l5=l.reshape(78, 5).min(1), c5=c[4::5])


def plant(S, rng, linked=True):
    out = []
    for s in S:
        s = dict(s); X = T.ctx(s)
        i, d = T.touch(s, X)
        if rng.random() < 0.5:
            if linked and i is not None: m0 = 5 * i + 5
            elif not linked: m0, d = int(rng.integers(30, 300)), int(rng.choice([-1, 1]))
            else: m0 = None
            if m0 is not None and m0 < 390:
                ramp = np.zeros(390); ramp[m0:] = np.minimum(1, (np.arange(390 - m0) + 1) / 60) * d * 8 * T.HP * s["C"]
                for k in "ohlc": s[k] = s[k] + ramp
                rebar(s)
        out.append(s)
    return out


def summary(S, name):
    res, tgs = T.run_idea(S, name); r = np.array([x for _, x in res[0]])
    return len(r), (r.mean() if len(r) else np.nan), (r.mean() / r.std(ddof=1) * np.sqrt(len(r)) if len(r) > 2 else np.nan)


if __name__ == "__main__":
    S = T.load()
    for k in range(1, len(S)): S[k]["pc"] = S[k - 1]["c"][-1]
    S = S[20:]; rng = np.random.default_rng(1)
    A, B = plant(S, rng, True), plant(S, rng, False)
    print("1. PLANTED EDGE (first target variant, all years)   real data       |  edge planted at the touch  |  same push on random days")
    for n in IDEAS:
        a, b, c = summary(S, n), summary(A, n), summary(B, n)
        print(f"   {n}   n {a[0]:5d} {a[1]:+.3f}R t {a[2]:6.2f} | n {b[0]:5d} {b[1]:+.3f}R t {b[2]:6.2f} | n {c[0]:5d} {c[1]:+.3f}R t {c[2]:6.2f}", flush=True)
    print("   -> T20 and T30 enter at market right after the touch: the middle column MUST be clearly positive (t > 5) for them.")
    print("      Limit / retest ideas (T02, T19, T25) often never fill when price runs straight away - fewer trades there is expected.")
    print("      The right column (push unrelated to the zone) must NOT be clearly positive.\n")
    print("2. TRADE SAMPLE - check on a 1m/5m NQ chart (NY time)")
    print("   idea  date        entry   dir    entry      stop    target  exit   result")
    picks = 0
    while picks < 12:
        n = IDEAS[rng.integers(len(IDEAS))]; s = S[rng.integers(len(S))]; X = T.ctx(s)
        orders, tgs = T.IDEAS[n](s, X)
        for o in orders:
            info = {}; r = T.execute(s, X, o, tgs[0], info)
            if r is None or "fill" not in info: continue
            hm = lambda m: f"{(570 + m) // 60:02d}:{(570 + m) % 60:02d}"
            tp = "15:45" if info.get("tp") is None else f"{info['tp']:.2f}"
            print(f"   {n}   {s['d'].date()}  {hm(info['fill'])}  {'long ' if o['d'] == 1 else 'short'}  {o['e']:9.2f} {o['st']:9.2f} {tp:>9}  {hm(info['exit'])}  {r:+.2f}R"
                  f"   (blue {X['BL']:.2f}-{X['BH']:.2f})")
            picks += 1; break
