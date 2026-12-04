"""Validate the Asia-fib lead (asia_fib.py), FROZEN rule, no tuning:
  Asia 18:00-00:00 NY, R = high - low. At 03:00 NY: SHORT limit at low + 0.665 R, LONG limit at low + 0.335 R, only if an
  AVP zone (previous 5 sessions, allo/avp_port zones) sits within 5 pts of that level. First touch 03:00-12:00, both sides.
  Exit +20 / -60 (one loss = 3.1 wins).
Tests: 1 original NQ 2023-26 | 2 NQ 2020-22 (never seen) | 3 ES (points scaled) | 4 neighbours (levels 0.62/0.70,
target 15/25, stop 40/80/100, AVP within 3/10 pts, Asia from 20:00) | 5 placebo: AVP zones moved 20-60 pts at random (30 runs)
| 6 the same rule WITHOUT the AVP filter (does AVP carry it?).  Plus longest win / losing streak.
    python prop\\af_validate.py    (~10-20 min; loads NQ and ES)  -> prop\\af_validate_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from avp_touch import zones, bars5
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
BASE = dict(asia=(18, 0), up=0.665, dn=0.335, near=5, tp=20, sl=60, avp=True)


def events(S, y0, y1, P, sc=1.0, shift=None):
    ev = []
    for i in range(6, len(S)):
        s = S[i]
        if not y0 <= s["d"].year <= y1: continue
        h, l, c = s["h"], s["l"], s["c"]; a0 = J(*P["asia"]); ah, al = h[a0:J(0, 0)].max(), l[a0:J(0, 0)].min(); R = ah - al
        if R < 10 * sc: continue
        Z = None
        if P["avp"]:
            B = [bars5(S[j]) for j in range(i - 5, i)]
            Z = zones(np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]), np.concatenate([b[2] for b in B]))
            if shift is not None: Z = [(lo + m, hi + m) for (lo, hi), m in zip(Z, shift.choice([-1, 1], len(Z)) * shift.uniform(20, 60, len(Z)) * sc)]
        for side, e in ((-1, al + P["up"] * R), (1, al + P["dn"] * R)):
            if Z is not None and not any(z[0] - P["near"] * sc <= e <= z[1] + P["near"] * sc for z in Z): continue
            k0, k1 = J(3, 0), J(12, 0)
            if (side == -1 and c[k0 - 1] >= e) or (side == 1 and c[k0 - 1] <= e): continue
            hit = np.nonzero((h[k0:k1] >= e) if side == -1 else (l[k0:k1] <= e))[0]
            if len(hit): ev.append((i, k0 + hit[0], side, float(e), True))
    return ev


def score(S, ev, P, sc=1.0):
    if len(ev) < 15: return dict(n=len(ev))
    Pt = paths(S, ev); r = [trade(p[0], P["tp"] * sc, P["sl"] * sc)[0] / sc for p in Pt if p[0] is not None]
    o = [trade(p[1], P["tp"] * sc, P["sl"] * sc)[0] / sc for p in Pt if p[1] is not None]; r, o = np.array(r), np.array(o)
    w = r > 0; best = {True: 0, False: 0}; cur, prev = 0, None
    for x in w: cur = cur + 1 if x == prev else 1; prev = x; best[x] = max(best[x], cur)
    return dict(n=len(r), win=w.mean(), avg=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), rnd=(r.mean() + o.mean()) / 2, ws=best[True], ls=best[False])


def line(name, R, P):
    if "win" not in R: return f"{name:40} only {R['n']} trades"
    return (f"{name:40} n {R['n']:4d} | win {R['win']:5.1%} | 1 loss = {(P['sl'] + COST) / (P['tp'] - COST):4.1f} wins | avg {R['avg']:+6.2f} pts t {R['t']:+5.2f} | "
            f"random side {R['rnd']:+6.2f} | streaks W{R['ws']} L{R['ls']}")


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); dfr_zones.SYMBOL = "NQ"
    rr = lambda X: np.median([s["h"][J(9, 30):J(16, 0)].max() - s["l"][J(9, 30):J(16, 0)].min() for s in X if s["d"].year >= 2023]); sc = rr(SE) / rr(S)
    L_ = ["Asia fib + AVP - validation of the frozen rule (Asia 18:00, 0.665 short / 0.335 long, AVP within 5 pts, +20 / -60)", ""]
    L_.append(line("1. NQ 2023-26 (original)", score(S, events(S, 2023, 2026, BASE), BASE), BASE))
    for y0, y1 in ((2023, 2024), (2025, 2026), (2020, 2022), (2020, 2020), (2021, 2021), (2022, 2022)):
        L_.append(line(f"{'2. ' if y0 == 2020 and y1 == 2022 else '   '}NQ {y0}-{y1}", score(S, events(S, y0, y1, BASE), BASE), BASE))
    for y0, y1 in ((2023, 2026), (2020, 2022)): L_.append(line(f"3. ES {y0}-{y1} (pts x {sc:.2f})", score(SE, events(SE, y0, y1, BASE, sc), BASE, sc), BASE))
    L_ += ["", "4. Neighbours (NQ 2023-26):"]
    for lab, ch in (("levels 0.62 / 0.38", dict(up=0.62, dn=0.38)), ("levels 0.70 / 0.30", dict(up=0.70, dn=0.30)), ("target 15", dict(tp=15)), ("target 25", dict(tp=25)),
                    ("stop 40", dict(sl=40)), ("stop 80", dict(sl=80)), ("stop 100", dict(sl=100)), ("AVP within 3", dict(near=3)), ("AVP within 10", dict(near=10)),
                    ("Asia from 20:00", dict(asia=(20, 0)))):
        P = dict(BASE, **ch); L_.append(line("   " + lab, score(S, events(S, 2023, 2026, P), P), P))
    real = score(S, events(S, 2023, 2026, BASE), BASE).get("avg", np.nan)
    pl = [score(S, events(S, 2023, 2026, BASE, shift=np.random.default_rng(q)), BASE).get("avg", np.nan) for q in range(30)]
    pl = np.array([x for x in pl if np.isfinite(x)]) if any(np.isfinite(pl)) else np.array([np.nan])
    L_ += ["", f"5. Placebo AVP zones (moved 20-60 pts, 30 runs): mean {np.nanmean(pl):+.2f}, 10%-90% {np.nanpercentile(pl, 10):+.2f} .. {np.nanpercentile(pl, 90):+.2f} | "
           f"real {real:+.2f} | placebo >= real in {np.mean(pl >= real):.0%} of runs"]
    P = dict(BASE, avp=False); L_.append(line("6. Same rule WITHOUT the AVP filter", score(S, events(S, 2023, 2026, P), P), P))
    L_ += ["", "Pass = positive on NQ 2020-22 and on ES, neighbours mostly positive, placebo >= real in < 10%, beats the no-AVP rule."]
    open(os.path.join(H, "af_validate_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
