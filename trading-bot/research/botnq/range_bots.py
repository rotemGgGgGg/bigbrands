"""BOT 1 = first break of the 00:00-06:00 NY range (14/14 trades, 14 signals). Refine BOT 1's edges and find BOT 2 (after 10:00).
    python botnq/range_bots.py -> botnq/range_bots.md"""
import os, sys, numpy as np, pandas as pd, io, contextlib
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
with contextlib.redirect_stdout(io.StringIO()): import h4_break as B
D, T, hm = B.D, B.T, B.hm; OUT = []; days = list(D)
def say(s=""): print(s); OUT.append(s)
def sig(d, a, b, e, w=1, close=False, buf=0.0, cool=0):
    """w = bar length; close = the bar must CLOSE beyond the level (else touch); signals at the bar's start minute."""
    m, h, l = D[d]; r = (m >= a) & (m < b)
    if not r.any(): return []
    hi, lo = h[r].max() + buf, l[r].min() - buf; z = (m >= b) & (m < e); out = []
    for s, hit, lv in ((1, h[z] > hi, hi), (-1, l[z] < lo, lo)):
        if hit.any(): out.append((int(m[z][hit.argmax()]), s, lv))
    return sorted(out)
def ev(tt, a, b, e, one=False, skip=()):
    hit = ex = 0
    for d in days:
        if d in skip: continue
        S = sig(d, a, b, e); S = S[:1] if one else S; q = tt[tt.date == d]; u = 0
        for k, s, _ in S: u += any(s == t.s and t.a <= k <= t.b for t in q.itertuples())
        hit += u; ex += len(S) - u
    return hit, ex
for nm, tt, As, Bs, Es, skip in (("BOT 1", T[T.a < 600], range(-120, 181, 15), range(330, 391, 5), (570, 585, 600), ()),
                          ("BOT 2", T[T.a >= 600], range(360, 601, 5), range(570, 616, 5), (720, 750, 755, 780, 840, 960), ("2026-11-23",))):   # 23 Nov story was taken at 09:03 NY
    res = [(h - .5 * x, h, x, a, b, e, one) for a in As for b in Bs if a < b for e in Es for one in (False, True) for h, x in [ev(tt, a, b, e, one, skip)]]; res.sort(key=lambda r: -r[0])
    say(f"\n## {nm}: {len(tt)} trades, {len(res)} variants; score = hits - 0.5 x extra signals")
    for r in res[:14]: say(f"   {hm(r[3]%1440)}-{hm(r[4])} until {hm(r[5])}{' first side only' if r[6] else ''}: {r[1]}/{len(tt)} hits, {r[2]} extra")
    top = [r for r in res if r[0] == res[0][0]]; say(f"   {len(top)} variants tie at the top; range start {hm(min(r[3] for r in top)%1440)}..{hm(max(r[3] for r in top)%1440)}, end {hm(min(r[4] for r in top))}..{hm(max(r[4] for r in top))}")
    _, _, _, a, b, e, one = res[0]
    for d in days:
        S = sig(d, a, b, e); S = S[:1] if one else S; q = tt[tt.date == d]
        say(f"      {d} range {hm(a%1440)}-{hm(b)} | signals " + (", ".join(f"{hm(k)} {'L' if s>0 else 'S'}" for k, s, _ in S) or "-") + " | his " + (", ".join(f"{hm(t.a)}-{hm(t.b)} {'L' if t.s>0 else 'S'}" for t in q.itertuples()) or "-"))
open(os.path.join(H, "range_bots.md"), "w").write("\n".join(OUT) + "\n")
