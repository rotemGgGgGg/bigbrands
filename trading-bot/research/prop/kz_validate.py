"""Validate the one lead (killzone.py): the FROZEN rule, then every test that could kill it. Nothing here is tuned.
Rule: levels = high / low / middle of the NY-lunch kill zone (12:00-12:45 NY) on the same weekday in each of the last
4 weeks. At 12:00 take the level nearest to price (5-80 pts away). First touch until 16:00 -> fade it, +20 / -100.
Tests:
  1. the original sample        NQ 2023-26 (should reproduce killzone.py)
  2. older years, never seen     NQ 2020-22
  3. another market              ES 2023-26, points scaled by ES's typical RTH range vs NQ's
  4. neighbours                  target 15 / 25, stop 80 / 120, box 11:45-12:45 and 12:00-13:00, check 12:15, 3 / 5 weeks
     (a real effect stays roughly the same; luck collapses)
  5. placebo levels              the same 12 levels each moved by a random 20-60 pts: is it the LEVELS or just
                                 'fade anything at noon with a wide stop'? 30 runs.
    python prop\\kz_validate.py     (~10-15 min; loads NQ and ES)  -> prop\\kz_validate_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
BASE = dict(kz=(J(12, 0), J(12, 45)), check=J(12, 0), weeks=4, tp=20, sl=100, dmin=5, dmax=80)


def events(S, y0, y1, P, scale=1.0, shift=None):
    wd = [s["d"].weekday() for s in S]; ev = []
    for i in range(30, len(S)):
        s = S[i]
        if not y0 <= s["d"].year <= y1: continue
        src = [j for j in range(i - 1, i - 30, -1) if wd[j] == wd[i]][:P["weeks"]]
        if len(src) < P["weeks"]: continue
        L = []
        for j in src:
            a, b = P["kz"]; hh, ll = S[j]["h"][a:b].max(), S[j]["l"][a:b].min(); L += [hh, ll, (hh + ll) / 2]
        if shift is not None: L = [x + shift.choice([-1, 1]) * shift.uniform(20, 60) * scale for x in L]
        h, l, c = s["h"], s["l"], s["c"]; k0 = P["check"]; px = c[k0 - 1]
        lv = min(L, key=lambda x: abs(x - px)); d = abs(lv - px)
        if not P["dmin"] * scale <= d <= P["dmax"] * scale: continue
        sd = int(np.sign(lv - px)); hit = np.nonzero((h[k0:J(16, 0)] >= lv) if sd == 1 else (l[k0:J(16, 0)] <= lv))[0]
        if len(hit): ev.append((i, k0 + hit[0], -sd, float(lv), True))
    return ev


def score(S, ev, P, scale=1.0):
    if len(ev) < 15: return dict(n=len(ev))
    Pt = paths(S, ev); tp, sl = P["tp"] * scale, P["sl"] * scale; r, o = [], []
    for p in Pt:
        if p[0] is None: continue
        r.append(trade(p[0], tp, sl)[0] / scale); o.append(trade(p[1], tp, sl)[0] / scale)
    r, o = np.array(r), np.array(o)
    return dict(n=len(r), win=np.mean(r > 0), avg=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), rnd=(r.mean() + o.mean()) / 2)


def line(name, R, P):
    if "win" not in R: return f"{name:44} only {R['n']} trades"
    return (f"{name:44} n {R['n']:4d} | win {R['win']:5.1%} | 1 loss = {(P['sl'] + COST) / (P['tp'] - COST):4.1f} wins | avg {R['avg']:+6.2f} pts (NQ-equiv) "
            f"t {R['t']:+5.2f} | random side {R['rnd']:+6.2f}")


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); dfr_zones.SYMBOL = "NQ"
    rr = lambda X: np.median([s["h"][J(9, 30):J(16, 0)].max() - s["l"][J(9, 30):J(16, 0)].min() for s in X if s["d"].year >= 2023])
    sc = rr(SE) / rr(S)
    L_ = ["Kill-zone wall - validation of the frozen rule (12:00, nearest same-weekday lunch level, fade first touch, +20 / -100)", ""]
    L_.append(line("1. NQ 2023-26 (original)", score(S, events(S, 2023, 2026, BASE), BASE), BASE))
    for y0, y1 in ((2023, 2024), (2025, 2026)): L_.append(line(f"   NQ {y0}-{str(y1)[2:]}", score(S, events(S, y0, y1, BASE), BASE), BASE))
    L_.append(line("2. NQ 2020-22 (never seen)", score(S, events(S, 2020, 2022, BASE), BASE), BASE))
    for y in (2020, 2021, 2022): L_.append(line(f"   NQ {y}", score(S, events(S, y, y, BASE), BASE), BASE))
    L_.append(line(f"3. ES 2023-26 (points x {sc:.2f})", score(SE, events(SE, 2023, 2026, BASE, sc), BASE, sc), BASE))
    L_.append(line(f"   ES 2020-22 (points x {sc:.2f})", score(SE, events(SE, 2020, 2022, BASE, sc), BASE, sc), BASE))
    L_ += ["", "4. Neighbours (NQ 2023-26):"]
    for lab, ch in (("target 15", dict(tp=15)), ("target 25", dict(tp=25)), ("stop 80", dict(sl=80)), ("stop 120", dict(sl=120)),
                    ("box 11:45-12:45", dict(kz=(J(11, 45), J(12, 45)))), ("box 12:00-13:00", dict(kz=(J(12, 0), J(13, 0)))),
                    ("check at 12:15", dict(check=J(12, 15))), ("3 weeks", dict(weeks=3)), ("5 weeks", dict(weeks=5))):
        P = dict(BASE, **ch); L_.append(line("   " + lab, score(S, events(S, 2023, 2026, P), P), P))
    real = score(S, events(S, 2023, 2026, BASE), BASE).get("avg", np.nan); pl = []
    for sd in range(30):
        R = score(S, events(S, 2023, 2026, BASE, shift=np.random.default_rng(sd)), BASE)
        if "avg" in R: pl.append(R["avg"])
    pl = np.array(pl) if pl else np.array([np.nan])
    L_ += ["", f"5. Placebo levels (each level moved 20-60 pts at random, 30 runs, NQ 2023-26): mean {pl.mean():+.2f} pts, "
           f"10%-90% {np.percentile(pl, 10):+.2f} .. {np.percentile(pl, 90):+.2f} | real {real:+.2f} | placebo >= real in {np.mean(pl >= real):.0%} of runs",
           "", "Pass = positive on 2020-22 AND on ES, neighbours mostly positive, placebo >= real in < 10% of runs."]
    open(os.path.join(H, "kz_validate_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
