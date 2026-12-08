"""THE RDM STANDARD - the checks that made RDM a LIVE strategy, as one reusable battery for every loop idea.
RDM through this battery (loop/r0_calibration.py, NQ 2012-26, 1 pt cost): live rule with the 1 % stop t 3.07, 12/15 years
up, shuffle p 0.001, 2020-26 t 1.80, AGREE days -0.2 bp, ES +3.2 bp (t 2.0); without the stop t 3.65, 15/15 years,
2020-26 t 1.85 (= the 't 3.7, 15/15' of lab/build.py 'rdm'). CALIBRATION FIX (round 0): T3 asked t >= 2 in 2020-26, a bar
RDM itself never cleared (1.80 / 1.85) -> T3 is now t >= 1.75. Nothing else was changed.

Usage inside a loop script:
    import battery as B
    def make(data="main", cost_mult=1.0, late=0, control=False):
        -> list of (date, gross_return, cost)   # gross_return = side * (exit - entry) / entry ; cost = round trip / entry
    B.run("gold trend", make, sister=True)      # prints the table and returns 'DEAD' / 'LEAD' / 'CANDIDATE'

The tests (PASS needs every one):
  T1 SIGNIFICANT   t >= 3 over all years AND sign-shuffle p < 0.01 (1,000 random sides on the same trades)
  T2 EVERY YEAR    >= 70 % of the years positive
  T3 OUT OF SAMPLE positive in 2012-19 AND in 2020-26 (t >= 1.75 there; RDM 1.80)
  T4 CONTROL       the same trade when the signal says NO (control=True) earns < half of the real average
  T5 SISTER        the sister market, same rule and settings: same sign, t >= 1.5
  T6 EXECUTION     costs x2 still > 0 AND every fill 1 minute late (late=1) still > 0
  T7 LUCK          block bootstrap (20 trades, 2,000 x) 5th pct of the average > 0 AND > 0 without the best year
Verdict: DEAD = T1 or T3 fails | LEAD = T1 and T3 pass, something else fails | CANDIDATE = all pass.
"""
import numpy as np


def _arr(rows):
    if not rows: return np.array([]), np.array([]), np.array([])
    d = np.array([r[0] for r in rows]); g = np.array([r[1] for r in rows], float); c = np.array([r[2] for r in rows], float)
    return d, g, c


def _t(x): return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def run(name, make, sister=False, seed=1, say=print):
    d, g, c = _arr(make()); n = len(g)
    if n < 30: say(f"{name}: only {n} trades -> DEAD"); return "DEAD"
    net = g - c; yr = np.array([x.year for x in d]); t_all = _t(net); res = {}
    rng = np.random.default_rng(seed); perm = np.array([(g * rng.choice((-1, 1), n) - c).mean() for _ in range(1000)])
    p = (np.sum(perm >= net.mean()) + 1) / 1001; res["T1"] = t_all >= 3 and p < 0.01
    ys = sorted(set(yr)); ym = {y: net[yr == y].sum() for y in ys}; share = np.mean([v > 0 for v in ym.values()]); res["T2"] = share >= 0.7
    a, b = net[yr <= 2019], net[yr >= 2020]; res["T3"] = len(a) > 10 and len(b) > 10 and a.mean() > 0 and b.mean() > 0 and _t(b) >= 1.75
    _, gc, cc = _arr(make(control=True)); ctl = (gc - cc).mean() if len(gc) else 0.0; res["T4"] = ctl < 0.5 * net.mean()
    if sister:
        _, gs, cs = _arr(make(data="sister")); s = gs - cs; ts = _t(s) if len(s) else 0.0; res["T5"] = len(s) > 30 and np.sign(s.mean()) == np.sign(net.mean()) and ts >= 1.5
    else: s = np.array([]); ts = 0.0; res["T5"] = False
    _, g2, c2 = _arr(make(cost_mult=2.0)); _, gl, cl = _arr(make(late=1)); res["T6"] = (g2 - c2).mean() > 0 and len(gl) > 0 and (gl - cl).mean() > 0
    rb = np.random.default_rng(seed + 1); k = int(np.ceil(n / 20)); bs = []
    for _ in range(2000):
        idx = np.concatenate([np.arange(s0, s0 + 20) % n for s0 in rb.integers(0, n, k)])[:n]; bs.append(net[idx].mean())
    best = max(ym, key=ym.get); wob = net[yr != best]; res["T7"] = np.percentile(bs, 5) > 0 and wob.mean() > 0
    v = "CANDIDATE" if all(res.values()) else "LEAD" if res["T1"] and res["T3"] else "DEAD"
    bp = lambda x: f"{1e4 * x:+.1f} bp"
    say(f"{name}: {n} trades ({n / max(len(ys), 1):.0f}/yr) | avg {bp(net.mean())} | win {100 * np.mean(net > 0):.0f}% | t {t_all:+.2f}")
    say(f"  T1 significant   t {t_all:+.2f}, shuffle p {p:.3f}                         {'PASS' if res['T1'] else 'fail'}")
    say(f"  T2 every year    {sum(v_ > 0 for v_ in ym.values())}/{len(ys)} years up                              {'PASS' if res['T2'] else 'fail'}")
    say(f"  T3 out of sample 2012-19 {bp(a.mean()) if len(a) else '-'} | 2020-26 {bp(b.mean()) if len(b) else '-'} (t {_t(b):+.2f})    {'PASS' if res['T3'] else 'fail'}")
    say(f"  T4 control       signal-NO days {bp(ctl)} vs real {bp(net.mean())}                {'PASS' if res['T4'] else 'fail'}")
    say(f"  T5 sister        {(bp(s.mean()) + f' (t {ts:+.2f})') if len(s) else 'not run'}                          {'PASS' if res['T5'] else 'fail'}")
    say(f"  T6 execution     costs x2 {bp((g2 - c2).mean())} | 1 min late {bp((gl - cl).mean()) if len(gl) else '-'}            {'PASS' if res['T6'] else 'fail'}")
    say(f"  T7 luck          bootstrap 5th {bp(np.percentile(bs, 5))} | without {best} {bp(wob.mean())}      {'PASS' if res['T7'] else 'fail'}")
    say(f"  -> {v}")
    return v
