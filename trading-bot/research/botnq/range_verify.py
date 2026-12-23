"""VERIFY the two range bots.  BOT 1: 00:00-06:00 range, first break of each side until 10:00.  BOT 2: 09:00-10:05 range, first break until 13:00.
 A  control: the same grids on fake lists (his days, sides and sessions, moved to other fresh 30-min breaks)
 B  target: every exit is inside his entry bar -> the target cannot be larger than the run from the level to that bar's extreme
 C  unseen days (3-16 Dec, 2-11 Nov): signals, and losers for each target / stop; known: no loser 12 Nov - 15 Dec, a losing day on 16 Dec
    (his 16 Dec: ~06:10 short, ~07:25 long, ~10:45 long that lost ~80 pts)
    python botnq/range_verify.py -> botnq/range_verify.md"""
import os, sys, numpy as np, pandas as pd, io, contextlib
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
with contextlib.redirect_stdout(io.StringIO()): import h4_break as B
X, T, hm = B.X, B.T, B.hm; OUT = []; D = {}
def say(s=""): print(s, flush=True); OUT.append(s)
for d in [str(x.date()) for x in pd.bdate_range("2026-11-02", "2026-12-16") if str(x.date()) not in ("2026-11-26", "2026-11-27")]:
    z = X[(X.index >= pd.Timestamp(d) - pd.Timedelta("6h")) & (X.index < pd.Timestamp(d) + pd.Timedelta("16h"))]
    if len(z) > 900: D[d] = (((z.index - pd.Timestamp(d)).total_seconds() // 60).astype(int).values, *(z[k].values for k in "ohlc"))
def sig(d, a, b, e):
    m, o, h, l, c = D[d]; r = (m >= a) & (m < b); z = np.flatnonzero((m >= b) & (m < e)); out = []
    if not r.any(): return out
    for s, hit, lv in ((1, h[z] > h[r].max(), h[r].max()), (-1, l[z] < l[r].min(), l[r].min())):
        if hit.any(): out.append((int(z[hit.argmax()]), s, float(lv)))
    return sorted(out)
days = list(T.date.unique()); B1, B2 = (0, 360, 600), (540, 605, 780)
say("## A - the same grid on 300 fake lists: score = hits - 0.5 x extra signals"); rng = np.random.default_rng(3)
for nm, tt, grid in (("BOT 1", T[T.a < 600], [(a, b, 600) for a in range(-120, 181, 15) for b in range(330, 391, 5)]), ("BOT 2", T[T.a >= 600], [(a, b, 780) for a in range(360, 601, 10) for b in range(570, 616, 5) if a < b])):
    SG = [[[(int(D[d][0][k]), s) for k, s, _ in sig(d, *g)] for d in days] for g in grid]
    def score(L): return max(sum(sum(1.5 * any(s == q and a <= k <= b for a, b, q in L[i]) - .5 for k, s in S) for i, S in enumerate(G)) for G in SG)
    real = [[(t.a, t.b, t.s) for t in tt[tt.date == d].itertuples()] for d in days]; f = []
    P = {}
    for d in days:
        m, o, h, l, c = D[d]
        for s in (1, -1):
            x = h if s == 1 else -l; br = np.array([k >= 30 and x[k] > x[k-30:k].max() and not x[k-1] > x[max(k-31, 0):k-1].max() if k > 31 else False for k in range(len(m))]); P[d, s] = m[br & ((m >= 360) & (m < 600) if nm == "BOT 1" else (m >= 600) & (m < 780))]
    for _ in range(300):
        L = []
        for i, d in enumerate(days):
            q = []
            for a, b, s in real[i]:
                p = P[d, s]; p = p[(p < a - 3) | (p > b + 3)]
                if len(p): k = int(rng.choice(p)); q.append((k - (b - a), k, s))
            L.append(q)
        f.append(score(L))
    say(f"   {nm}: real {score(real):.1f} (max possible {len(tt)}) | fakes median {np.median(f):.1f}, 95th {np.percentile(f,95):.1f}, max {max(f):.1f}")
say("\n## B - points from the level to the end of the move inside his bar"); room = []
for t in T.itertuples():
    m, o, h, l, c = D[t.date]
    for k, s, lv in sig(t.date, *(B1 if t.a < 600 else B2)):
        if s == t.s and t.a <= m[k] <= t.b: z = (m >= m[k]) & (m <= t.b); room.append((round((h[z].max() - lv) if s == 1 else (lv - l[z].min()), 2), t.date[5:], hm(t.a)))
room.sort(); say("   smallest: " + ", ".join(f"{x[0]} ({x[1]} {x[2]})" for x in room[:10])); say(f"   median {np.median([x[0] for x in room]):.1f}")
say("\n## C - every signal, 2 Nov - 16 Dec (MAE = worst points against before +5 / +10; '-' = target never reached by 16:00)")
TR = []
for d in D:
    m, o, h, l, c = D[d]; line = []
    for nm, g in (("1", B1), ("2", B2)):
        for k, s, lv in sig(d, *g):
            f, a = ((h - lv), (lv - l)) if s == 1 else ((lv - l), (h - lv)); f, a = f[k:].copy(), a[k:].copy(); a[0] = max(0, (lv - c[k]) * s); r = {}
            for tp in (3, 5, 8, 10, 15): hit = np.flatnonzero(f >= tp + .5); r[tp] = a[:hit[0] + 1].max() if len(hit) else np.inf
            r["mx"] = a.max(); TR.append((d, nm, r)); line.append(f"[{nm}] {hm(int(m[k]))} {'L' if s>0 else 'S'} {lv:.0f} mae {r[5]:.0f}/{r[10]:.0f}")
    say(f"   {d}{' (seen)' if d in days else ''}: " + " | ".join(line).replace("inf", "-"))
say("\n   losers by target / stop: 2-11 Nov | 12 Nov-15 Dec (he had 0) | 16 Dec (he had a losing day)")
for tp in (3, 5, 8, 10, 15):
    say(f"      +{tp:2d}: " + "  ".join(f"-{sl}: " + "|".join(str(sum(r[tp] >= sl for d, _, r in TR if a <= d <= b)) for a, b in (("2026-11-02", "2026-11-11"), ("2026-11-12", "2026-12-15"), ("2026-12-16", "2026-12-16"))) for sl in (40, 60, 80, 100, 150, 200)))
open(os.path.join(H, "range_verify.md"), "w").write("\n".join(OUT) + "\n")
