"""TAL FACTORY - every reading of door + key + compass that the transcript leaves open, judged with a selection-aware null.
Pre-registration: qt/TAL_DOOR.md "v3 factory" (written before any real run, 10 Dec 2026). Uses the definitions, entries and
paths of qt/tal_door.py (v2: min stop 0.1 %, entry window 30 min, cost 0.5 pt, flat 15:55).
GRID (1,296 variants) - the open choices in Tal's words:
  D1 door link   A: Q4 next to Q1 links (his exception) | B: equal quarters only
  D2 chain       >= 3 | >= 4 adjacent cycles
  D3 key cycle   any cycle in the chain | the smallest cycle in the chain | the largest
  D4 SSMT on     wicks (a high / low taken) | 5-min closes beyond the previous quarter's high / low
  D5 compass     >= 2 of the 5 true opens | >= 3 | ALL the true opens of the cycles in the chain
  D6 entry x target  MKT / PSP / FVG / IFVG / CISD / FIRST x 2R / 3R / LIQ (18)
YEARS (the user: only the new years): CHOOSE 2023-24 (highest t, n >= 100), JUDGE once on 2025-26.
NULL: the SAME factory on ES taken from a random other day (10 runs); each null picks ITS best variant on 2023-24 the same
  way. Family check: how many variants are positive with t >= 1 in BOTH periods - real vs each null.
PASS (all): judge 2025-26 avg > 0 with t >= 2 | choose 2023-24 avg > 0 | costs x2 > 0 on 2025-26 | the real pick's 2025-26
  beats >= 9 of 10 null picks | the real family count beats >= 9 of 10 null family counts.
    python qt\\tal_factory.py [--check]   -> qt\\tal_factory_results.txt     (~1-3 h on the PC)
"""
import os, sys, math, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import tal_door as T
from tal_door import N, TICK, COST, FLAT, LAST, LV, entries, path, build, ENTRIES, TARGETS
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
CH, JU = (2023, 2024), (2025, 2026)
LINK = {"A": lambda a, b: a is not None and b is not None and (a == b or {a, b} == {1, 4}),
        "B": lambda a, b: a is not None and b is not None and a == b}
GRID = list(itertools.product("AB", (3, 4), ("any", "small", "large"), ("wick", "close"), ("2", "3", "chain"),
                              [e + "|" + t for e in ENTRIES for t in TARGETS]))


def chain_of(q, lk):
    """-> per level: (chain length, index of the chain's first (largest) level, last (smallest) level)."""
    res = [None] * len(q); i = 0
    while i < len(q):
        j = i
        while j + 1 < len(q) and LINK[lk](q[j], q[j + 1]): j += 1
        for x in range(i, j + 1): res[x] = (j - i + 1, i, j)
        i = j + 1
    return res


class Mk(T.Mk):
    def __init__(self, S):
        super().__init__(S); self.dch = self.c.reshape(-1, N).max(1); self.dcl = self.c.reshape(-1, N).min(1)


def run(days, NQ, ES, y0=2023):
    n = len(days); wd, mon, wom, wq, roll = build(days)
    wto = np.full(n, np.nan); mto = np.full(n, np.nan); last_w = last_m = np.nan; cur_mo = None; seen2 = False
    for i, d in enumerate(days):
        if wd[i] == 1: last_w = NQ.o[i * N]
        wto[i] = last_w
        if (d.year, d.month) != cur_mo: cur_mo = (d.year, d.month); seen2 = False
        if wom[i] == 2 and not seen2 and wd[i] <= 1: last_m = NQ.o[i * N]; seen2 = True
        mto[i] = last_m
    wgroups = {}; mgroups = {}
    for i in range(n):
        if wq[i]: wgroups.setdefault((mon[i], wq[i]), []).append(i)
        if wom[i]: mgroups.setdefault((mon[i].year, mon[i].month, wom[i]), []).append(i)
    wkeys = sorted(wgroups); mkeys = sorted(mgroups); wpos = {k: j for j, k in enumerate(wkeys)}; mpos = {k: j for j, k in enumerate(mkeys)}
    ev = []
    for i in range(1, n):
        if days[i].year < y0: continue
        g0 = i * N; done = set(); dayto = NQ.o[g0 + 360]; pdayto = NQ.o[(i - 1) * N + 360]
        for b in range(0, LAST // 5):
            m = 5 * b; g = g0 + m
            q = [wom[i], wq[i], min(m // 360, 3) + 1, (m % 360) // 90 + 1, int((m % 90) // 22.5) + 1]
            CA, CB = chain_of(q, "A"), chain_of(q, "B")
            if not any(c and c[0] >= 3 for c in CA): continue                  # loosest door closed: nothing to do
            t90 = g0 + (m // 90) * 90 + 23; t90 = t90 if g >= t90 else t90 - 90
            tse = g0 + (m // 360) * 360 + 90; tse = tse if g >= tse else tse - 360
            tos = np.array([mto[i], wto[i], dayto if m >= 360 else pdayto, NQ.o[tse] if tse >= 0 else np.nan, NQ.o[t90] if t90 >= 0 else np.nan])
            px = NQ.c[g + 4]
            for k, lv in enumerate(LV):
                if q[k] is None or CA[k][0] < 3: continue
                if lv in ("m90", "session", "day"):
                    Lq = {"m90": 22.5, "session": 90.0, "day": 360.0}[lv]
                    qi = int(m // Lq)
                    if lv == "day" and qi > 3: continue
                    cs = g0 + math.ceil(qi * Lq) if lv != "day" else g0 + qi * 360
                    if qi >= 1: ps = g0 + math.ceil((qi - 1) * Lq); pe = cs
                    else: ps = g0 - math.ceil(Lq) if lv != "day" else g0 - (N - 1080); pe = g0
                    qid = (lv, cs)
                    def rng(M, a=ps, e=pe): return M.h[a:e].max(), M.l[a:e].min(), M.c[a:e].max(), M.c[a:e].min()
                    def cur(M, a=cs, e=g + 5): return M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min()
                else:
                    if roll[i]: continue
                    if lv == "week":
                        key = (mon[i], wq[i]); j = wpos[key]
                        if j == 0: continue
                        prev = wgroups[wkeys[j - 1]]; grp = wgroups[key]
                    else:
                        key = (mon[i].year, mon[i].month, wom[i]); j = mpos[key]
                        if j == 0: continue
                        prev = mgroups[mkeys[j - 1]]; grp = mgroups[key]
                    if any(roll[x] for x in prev) or i - prev[-1] > 10: continue
                    before = [x for x in grp if x < i]; qid = (lv, key)
                    def rng(M, P=prev): return M.dh[P].max(), M.dl[P].min(), M.dch[P].max(), M.dcl[P].min()
                    def cur(M, Bf=before, a=g0, e=g + 5):
                        r = [M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min()]
                        if Bf: r = [max(r[0], M.dh[Bf].max()), min(r[1], M.dl[Bf].min()), max(r[2], M.dch[Bf].max()), min(r[3], M.dcl[Bf].min())]
                        return r
                PN, PE, CN, CE = rng(NQ), rng(ES), cur(NQ), cur(ES)
                bN = (NQ.H5[g // 5], NQ.L5[g // 5], NQ.C5[g // 5], NQ.C5[g // 5]); bE = (ES.H5[g // 5], ES.L5[g // 5], ES.C5[g // 5], ES.C5[g // 5])
                for mode, (ih, il) in (("wick", (0, 1)), ("close", (2, 3))):
                    for side in (-1, 1):
                        if (qid, side, mode) in done: continue
                        x = ih if side == -1 else il; ref = 0 if side == -1 else 1
                        beyond = (lambda a, p: a > p) if side == -1 else (lambda a, p: a < p)
                        pi = ih - (0 if mode == "wick" else 2) if side == -1 else il - (0 if mode == "wick" else 2)
                        pN, pE = (PN[0], PE[0]) if side == -1 else (PN[1], PE[1])
                        tn, te = beyond(CN[x], pN), beyond(CE[x], pE)
                        fresh = (beyond(bN[x], pN) and tn) or (beyond(bE[x], pE) and te)
                        if tn == te or not fresh: continue
                        done.add((qid, side, mode))
                        stp = (CN[0] + TICK) if side == -1 else (CN[1] - TICK); liq = PN[1] if side == -1 else PN[0]
                        okTO = tos[np.isfinite(tos)]
                        cnt = int(np.sum(px > okTO)) if side == -1 else int(np.sum(px < okTO))
                        if cnt < 2: continue
                        ctos = tos[CA[k][1]:CA[k][2] + 1]; ctos = ctos[np.isfinite(ctos)]
                        callA = bool(len(ctos)) and bool(np.all(px > ctos) if side == -1 else np.all(px < ctos))
                        ctB = tos[CB[k][1]:CB[k][2] + 1]; ctB = ctB[np.isfinite(ctB)]
                        callB = bool(len(ctB)) and bool(np.all(px > ctB) if side == -1 else np.all(px < ctB))
                        E = entries(NQ, ES, g, side, stp, g0 + LAST); R = {}
                        for en, v in E.items():
                            if v is None: continue
                            a0, ee, sp = v; rk = abs(ee - sp)
                            if rk < 0.001 * ee: continue
                            lk = (liq - ee) * side >= rk
                            for tg, tv in (("2R", ee + side * 2 * rk), ("3R", ee + side * 3 * rk), ("LIQ", liq if lk else None)):
                                if tv is not None:
                                    r, rr = path(NQ, a0, g0 + FLAT, side, ee, sp, tv); R[en + "|" + tg] = (r, COST / rr)
                        if not R: continue
                        ev.append(dict(y=days[i].year, mode=mode, cnt=cnt,
                                       A=(CA[k][0], k == CA[k][1], k == CA[k][2], callA), B=(CB[k][0], k == CB[k][1], k == CB[k][2], callB), R=R))
    return ev


def keep(e, v):
    lk, cl, kc, md, cp, _ = v
    L, first, last, call = e[lk]
    if L < cl or e["mode"] != md: return False
    if kc == "small" and not last: return False
    if kc == "large" and not first: return False
    if cp == "3" and e["cnt"] < 3: return False
    if cp == "chain" and not call: return False
    return True


def table(ev):
    """-> {variant: {(period): array of net R}} for the choose and judge years (and costs x2 on judge)."""
    out = {}
    for v in GRID:
        a, b, b2 = [], [], []
        for e in ev:
            r = e["R"].get(v[5])
            if r is None or not keep(e, v): continue
            if CH[0] <= e["y"] <= CH[1]: a.append(r[0] - r[1])
            elif JU[0] <= e["y"] <= JU[1]: b.append(r[0] - r[1]); b2.append(r[0] - 2 * r[1])
        out[v] = (np.array(a), np.array(b), np.array(b2))
    return out


def st(x):
    if len(x) < 3 or x.std(ddof=1) == 0: return (len(x), float(x.mean()) if len(x) else 0.0, 0.0)
    return (len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def pick(tb):
    best = None
    for v, (a, b, b2) in tb.items():
        s = st(a)
        if s[0] >= 100 and (best is None or s[2] > best[1]): best = (v, s[2])
    return best[0] if best else None


def family(tb): return sum(1 for a, b, b2 in tb.values() if st(a)[2] >= 1 and st(b)[2] >= 1 and st(a)[1] > 0 and st(b)[1] > 0)


def name(v): return f"link {v[0]} chain>={v[1]} key {v[2]:5} {v[3]:5} compass {v[4]:5} {v[5]}"


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    Aa = {s["d"].normalize(): s for s in SN}; Bb = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(Aa) & set(Bb)) if d >= pd.Timestamp("2022-09-01")]          # 4 months of warm-up
    NQ, ES = Mk([Aa[d] for d in days]), Mk([Bb[d] for d in days])
    say(f"TAL FACTORY - {len(GRID)} variants, NQ traded, ES pair, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d}; choose 2023-24, judge 2025-26")
    if "--check" in sys.argv:
        ev = run(days[:120], NQ, ES, y0=days[0].year)
        say(f"check: {len(ev)} events in 120 sessions; wick {sum(e['mode'] == 'wick' for e in ev)}, close {sum(e['mode'] == 'close' for e in ev)}")
        for e in ev[:5]: say(f"  y {e['y']} {e['mode']:5} cnt {e['cnt']} A {e['A']} B {e['B']} entries {sorted(set(k.split('|')[0] for k in e['R']))}")
        tb = table([dict(e, y=2023) for e in ev]); say(f"  variants with trades: {sum(len(a) > 0 for a, b, c in tb.values())} of {len(GRID)}")
        sys.exit()
    ev = run(days, NQ, ES); tb = table(ev); say(f"{len(ev)} events 2023-26")
    rows = sorted(tb.items(), key=lambda kv: -st(kv[1][0])[2])
    say("\n## top 25 on the CHOOSE years 2023-24 (n >= 100)            choose 2023-24                 | judge 2025-26")
    for v, (a, b, b2) in [r for r in rows if len(r[1][0]) >= 100][:25]:
        sa, sb = st(a), st(b); say(f"  {name(v)} | n {sa[0]:4d} {sa[1]:+.3f}R t {sa[2]:+5.2f} | n {sb[0]:4d} {sb[1]:+.3f}R t {sb[2]:+5.2f}")
    say("\n## each choice on its own: median 2025-26 avg R over the variants that use it")
    for d, vals in enumerate((("A", "B"), (3, 4), ("any", "small", "large"), ("wick", "close"), ("2", "3", "chain"), ENTRIES)):
        for val in vals:
            xs = [st(b)[1] for v, (a, b, b2) in tb.items() if (v[5].split("|")[0] == val if d == 5 else v[d] == val) and len(b) >= 30]
            say(f"  D{d + 1} {str(val):6}: median {np.median(xs) if xs else 0:+.3f}R over {len(xs)} variants")
    v = pick(tb); fam = family(tb)
    if v is None: say("VERDICT: DEAD (no variant with 100 trades)"); sys.exit()
    a, b, b2 = (st(x) for x in tb[v])
    say(f"\nCHOSEN: {name(v)}\n  choose {a[1]:+.3f}R t {a[2]:+.2f} n {a[0]} | judge {b[1]:+.3f}R t {b[2]:+.2f} n {b[0]} | costs x2 {b2[1]:+.3f}R")
    say(f"  family (positive with t >= 1 in both periods): {fam} of {len(GRID)}")
    rng_ = np.random.default_rng(11); npk, nfam = [], []
    for k in range(10):
        perm = rng_.permutation(len(days)); ESx = Mk([Bb[days[j]] for j in perm])
        tn = table(run(days, NQ, ESx)); vn = pick(tn)
        npk.append(st(tn[vn][1])[1] if vn else -9.0); nfam.append(family(tn))
        say(f"  null {k + 1}: picks {name(vn) if vn else '-'} -> judge {npk[-1]:+.3f}R | family {nfam[-1]}")
    P = {"judge 2025-26 avg > 0, t >= 2": b[1] > 0 and b[2] >= 2, "choose 2023-24 avg > 0": a[1] > 0, "costs x2 > 0": b2[1] > 0,
         "pick beats >= 9 of 10 null picks": sum(b[1] > x for x in npk) >= 9, "family beats >= 9 of 10 null families": sum(fam > x for x in nfam) >= 9}
    say("\n## PASS / FAIL (fixed before the run)")
    for k2, x in P.items(): say(f"  {'PASS' if x else 'fail'}  {k2}")
    say(f"\nVERDICT: {'ALIVE' if all(P.values()) else 'DEAD'}")
    open(os.path.join(H, "tal_factory_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
