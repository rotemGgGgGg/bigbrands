"""THE ALGO v6 - every combination of OLD + the 7 extra legs (128 books). Choice 2012-22, judge 2023-26.
Pre-registration: prop/RESULTS.md round 72. Legs, weights and costs as algo5.py (71b).
    python prop\\algo6.py     (~20-40 min) -> prop\\algo6_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5
from algo4 import dd, boot
A3 = A5.A3
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
EXTRA = ["NB-NQ", "ASIA-VXN", "R31", "R40", "R44", "R54", "R58"]


def rank(x): return pd.Series(x).rank().values


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = A5.NI.prep(S)
    F1 = A3.frame(A5.legs(S, D, 1.0)); F2 = A3.frame(A5.legs(S, D, 2.0))
    o1, o2 = A5.combine(F1, A5.OLD), A5.combine(F2, A5.OLD)
    ref = dict(ch=A3.shp(o1, 2012, 2022), jd=A3.shp(o1, 2023, 2026), dd=dd(o1), x2=A3.shp(o2, 2012, 2026))
    say(f"THE ALGO v6 - 128 books | OLD: 2012-22 {ref['ch']:+.2f} | 2023-26 {ref['jd']:+.2f} | max DD {100 * ref['dd']:.1f}% | costs x2 {ref['x2']:+.2f}\n")
    rows = []
    for k in range(len(EXTRA) + 1):
        for sub in itertools.combinations(EXTRA, k):
            r = A5.combine(F1, A5.OLD + list(sub))
            rows.append(dict(sub=sub, ch=A3.shp(r, 2012, 2022), jd=A3.shp(r, 2023, 2026), all=A3.shp(r, 2012, 2026), dd=dd(r), r=r))
    rows.sort(key=lambda x: -x["ch"])
    say("TOP 15 BY 2012-22 (the choice period) -> what they did in 2023-26")
    for x in rows[:15]:
        say(f"  {'OLD + ' + ' + '.join(x['sub']) if x['sub'] else 'OLD':52} 2012-22 {x['ch']:+.2f} | 2023-26 {x['jd']:+.2f} | 2012-26 {x['all']:+.2f} | DD {100 * x['dd']:6.1f}%")
    rc = float(np.corrcoef(rank([x["ch"] for x in rows]), rank([x["jd"] for x in rows]))[0, 1])
    top = sum(x["jd"] > ref["jd"] for x in rows[:10]); allb = sum(x["jd"] > ref["jd"] for x in rows)
    say(f"\nDOES THE CHOICE CARRY FORWARD? rank correlation 2012-22 vs 2023-26 over 128 books: {rc:+.2f} | top 10 beating OLD in 2023-26: {top}/10 | all books: {allb}/128")
    best = max(rows, key=lambda x: x["jd"]); say(f"(for reference only, NOT a choice: best book in 2023-26 = {' + '.join(best['sub']) or 'OLD'} {best['jd']:+.2f})")
    c = rows[0]; r2 = A5.combine(F2, A5.OLD + list(c["sub"]))
    j1 = c["jd"] > ref["jd"]; j2 = c["dd"] >= ref["dd"]; x2 = A3.shp(r2, 2012, 2026); j3 = x2 > ref["x2"]
    a, b = c["r"], o1; m = (a.index.year >= 2023) & (a.index.year <= 2026); pb = boot(a[m], b[(b.index.year >= 2023) & (b.index.year <= 2026)]); j4 = pb >= 0.90
    ok = lambda z: "PASS" if z else "fail"
    say(f"\nCHOSEN on 2012-22: OLD + {' + '.join(c['sub']) or '(nothing)'}")
    say(f"  J1 2023-26 Sharpe {c['jd']:+.2f} vs {ref['jd']:+.2f} {ok(j1)} | J2 DD {100 * c['dd']:.1f}% vs {100 * ref['dd']:.1f}% {ok(j2)} | "
        f"J3 costs x2 {x2:+.2f} vs {ref['x2']:+.2f} {ok(j3)} | J4 bootstrap 2023-26 {100 * pb:.0f}% {ok(j4)}")
    say("VERDICT round 72: " + ("REPLACES OLD" if all((j1, j2, j3, j4)) and c["sub"] else "The Algo stays OLD"))
    open(os.path.join(H, "algo6_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
