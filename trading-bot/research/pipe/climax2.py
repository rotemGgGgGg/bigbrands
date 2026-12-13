"""CLIMAX 2 - what climax.py really showed. Fading HIGH-volume new day extremes lost in both periods on NQ and ES, but
the NULL - a RANDOM new extreme of the same day, any volume - faded with t +3 to +8 on 2018-21. So fading new day highs
/ lows works in general and volume marks the ones that KEEP GOING (volume = participation). The lead: fade the QUIET
new extremes (no participation). Written before the run, one family of 18 books:
  QUIET  fade the first new extreme of the day-side (10:00-15:00) whose volume ratio <= Q (0.5 / 0.8 / 1.2)
  ANY    fade a new extreme whatever its volume: the first one after T (10:00 / 11:00 / 13:00)  [the baseline]
  stop = the extreme + 0.05 / 0.10 ADR, out after 30 min or 15:55; one trade per side per day.
Chosen on 2018-21 by t; judged once on 2022-26. NULL: the same trades with random sides (family max over all 18).
ALIVE = chosen book t above the family bar, net > 0 on 2022-26 with t >= 2, AND (for QUIET) better than ANY.
    python pipe\\climax2.py [NQ|ES]     -> pipe\\out\\climax2_<mk>.md
    python pipe\\climax2.py NQ --slow   -> climax3: fade the first new extreme reached SLOWLY (last 5 min move <= 0.02 / 0.03 /
                                         0.05 ADR), same family test - reversal_vol's speed signature as a real-time rule
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import MK, hm
import climax as C
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def main(mk):
    m_ = MK[mk]; S, E = C.events(mk); E = E.sort_values(["d", "m"]); rng = np.random.default_rng(12)
    ch, ju = (lambda d: d.year <= 2021), (lambda d: d.year >= 2022)
    def run(Q, Sk):
        Q = Q.groupby(["d", "side"]).head(1)
        u, g = [], []
        for e in Q.itertuples():
            x = C.trade(S, e, Sk, 30, m_); u.append(x); g.append(x + m_["slip"] * m_["pv"] + m_["comm"])   # gross: side-free move
        return Q, np.array(u), np.array(g)
    def st(Q, u, sel):
        k = np.asarray(sel(pd.DatetimeIndex(Q.d))); x = u[k]
        return len(x), float(x.sum()), (float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else 0.0)
    if "--slow" in sys.argv:      # climax3: reversal_vol's second signature - the real day high is reached SLOWLY (z -4 / -5 NQ)
        books = [(f"SLOW move5 <= {q} ADR", E[E.speed <= q]) for q in (0.02, 0.03, 0.05)] + [(f"ANY after {t}", E[E.m >= hm(t)]) for t in ("10:00", "11:00", "13:00")]
    else:
        books = [(f"QUIET ratio <= {q}", E[E.ratio <= q]) for q in (0.5, 0.8, 1.2)] + [(f"ANY after {t}", E[E.m >= hm(t)]) for t in ("10:00", "11:00", "13:00")]
    say(f"CLIMAX 2 {mk} | {len(E):,} new day extremes 10:00-15:00 | fade, 30 minutes")
    rows, nulls = [], []
    for (lab, Q0), Sk in itertools.product(books, (0.05, 0.10)):
        Q, u, g = run(Q0, Sk); a, b = st(Q, u, ch), st(Q, u, ju)
        k = np.asarray(ch(pd.DatetimeIndex(Q.d))); gg = g[k]; cost = m_["slip"] * m_["pv"] + m_["comm"]
        nt = []
        for _ in range(300):
            x = gg * rng.choice([-1, 1], len(gg)) - cost; nt.append(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))
        nulls.append(np.array(nt)); rows.append((lab, Sk, a, b))
        say(f"   {lab:18s} stop {Sk:.2f} ADR: 2018-21 n {a[0]:4d} ${a[1]:>8,.0f} t {a[2]:+5.2f} | 2022-26 n {b[0]:4d} ${b[1]:>8,.0f} t {b[2]:+5.2f}")
    fam = float(np.percentile(np.max(np.stack(nulls), 0), 95))
    best = max(rows, key=lambda r: r[2][2]); lab, Sk, a, b = best
    anyb = max((r for r in rows if r[0].startswith("ANY")), key=lambda r: r[2][2])
    ok = a[2] > fam and b[1] > 0 and b[2] >= 2 and (lab.startswith("ANY") or b[2] > anyb[3][2])
    say(f"\n## VERDICT: chosen on 2018-21 = {lab}, stop {Sk}: t {a[2]:+.2f} vs family bar (random sides) {fam:+.2f} -> 2022-26 n {b[0]}, ${b[1]:+,.0f}, t {b[2]:+.2f}"
        f" | best ANY on 2022-26 t {anyb[3][2]:+.2f} -> {'ALIVE - build it further' if ok else 'DEAD'}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"climax{'3' if '--slow' in sys.argv else '2'}_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
