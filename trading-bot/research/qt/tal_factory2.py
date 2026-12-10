"""TAL FACTORY v4 - "trade it like the trader": the chain's quarter number, a 1-min MSS entry after the SSMT, and the target
taken from the liquidity of the whole ladder. Pre-registration: qt/TAL_DOOR.md "v4" (written before any real run).
Definitions of cycles, quarters, door chains (Q4 next to Q1 links, as Tal says), true opens, SSMT and paths: qt/tal_door.py
and qt/tal_factory.py. Cost 0.5 pt, flat 15:55, entry window 30 min (5-min entries) / 60 min (MSS), risk >= 0.1 % of price.
NEW in v4:
  CHAIN Q   the quarter number the key cycle is in (1 / 2 / 3 / 4, or any). Tal's example 3, 3, 3 is Q3. QT reads Q2 as the
            manipulation and Q3 as the distribution - so the door may only work for one quarter number.
  MSS       after the SSMT, on 1-min bars: the leg start = the lowest low (short) of the 15 minutes before NQ's quarter
            extreme; the first 1-min CLOSE beyond it inside 60 min is the market-structure shift. MSS = enter at the next
            minute's open. MSSFVG = a limit at the last 1-min FVG of that displacement leg (short: the third bar's high),
            filled inside 30 min. Stop for both = 1 tick beyond NQ's quarter extreme (the high that made the SSMT); a setup
            whose stop is hit first is void.
  NEXT      target = the nearest UNTAKEN opposite previous-quarter level of any cycle (month .. 90 min) that is >= 2R away
            ("liquidity says where"); no trade without one.
GRID 2,880 = chain >= 3 / >= 4 x chain Q any / 1 / 2 / 3 / 4 x key cycle any / smallest / largest x SSMT wick / close x
  compass >= 2 / >= 3 true opens x entry PSP / IFVG / CISD / FIRST / MSS / MSSFVG x target 2R / 3R / LIQ / NEXT.
  (v3's MKT and FVG entries and the strict link are dropped - they were the worst in v3; owned as a choice made after v3.)
YEARS: CHOOSE 2023-24 (highest t, n >= 100), JUDGE 2025-26. Then CONFIRM: the chosen variant on 2016-22, never seen by the
  choice (information; a real edge should not be negative there).
NULL: the whole factory on ES from random other days (10 runs), each picking its own best the same way.
PASS (all): judge avg > 0 & t >= 2 | choose avg > 0 | costs x2 > 0 | pick beats >= 9 of 10 null picks | family (variants
  positive with t >= 1 in both periods) beats >= 9 of 10 null families.
    python qt\\tal_factory2.py [--check]   -> qt\\tal_factory2_results.txt     (~2-4 h on the PC)
"""
import os, sys, math, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import tal_door as T
from tal_door import N, TICK, COST, FLAT, LAST, LV, entries, path, build
from tal_factory import Mk, chain_of, st
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
CH, JU, CF = (2023, 2024), (2025, 2026), (2016, 2022)
ENT = ["PSP", "IFVG", "CISD", "FIRST", "MSS", "MSSFVG"]; TGT = ["2R", "3R", "LIQ", "NEXT"]
GRID = list(itertools.product((3, 4), ("any", 1, 2, 3, 4), ("any", "small", "large"), ("wick", "close"), (2, 3),
                              [e + "|" + t for e in ENT for t in TGT]))


def mss(NQ, g, side, stp, last):
    """1-min market-structure shift after the setup bar [g, g+5). -> {"MSS": (minute, price, stop), "MSSFVG": ...}"""
    out = {"MSS": None, "MSSFVG": None}; a = g + 5; lo = max(g - 360, 0)
    ext = stp - TICK if side == -1 else stp + TICK                            # NQ's quarter extreme (the SSMT high / low)
    hit = np.where((NQ.h[lo:a] >= ext - 1e-9) if side == -1 else (NQ.l[lo:a] <= ext + 1e-9))[0]
    if not len(hit): return out                                              # extreme made before today's last 6 h
    xm = lo + int(hit[-1])
    if xm - 15 < 0: return out
    lvl = NQ.l[xm - 15:xm].min() if side == -1 else NQ.h[xm - 15:xm].max()
    end = min(a + 60, last)
    for t in range(a, end):
        if (NQ.h[t] >= stp) if side == -1 else (NQ.l[t] <= stp): return out
        if (NQ.c[t] < lvl) if side == -1 else (NQ.c[t] > lvl):
            if t + 1 >= last: return out
            out["MSS"] = (t + 1, NQ.o[t + 1], stp)
            lim = None
            for j in range(t, xm + 1, -1):                                  # last FVG of the displacement leg
                if side == -1 and NQ.h[j] < NQ.l[j - 2]: lim = NQ.h[j]; break
                if side == 1 and NQ.l[j] > NQ.h[j - 2]: lim = NQ.l[j]; break
            if lim is not None and (lim - NQ.o[t + 1]) * side < 0:
                for u in range(t + 1, min(t + 31, last)):
                    if (NQ.h[u] >= stp) if side == -1 else (NQ.l[u] <= stp): break
                    if (NQ.h[u] >= lim) if side == -1 else (NQ.l[u] <= lim): out["MSSFVG"] = (u, lim, stp); break
            return out
    return out


def run(days, NQ, ES, y0=2016):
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

    def level(i, m, k):
        """-> (qid, prev-range fn, current-range fn, end of the previous quarter as a global minute) or None."""
        g0 = i * N; g = g0 + m; lv = LV[k]
        if lv in ("m90", "session", "day"):
            Lq = {"m90": 22.5, "session": 90.0, "day": 360.0}[lv]; qi = int(m // Lq)
            if lv == "day" and qi > 3: return None
            cs = g0 + math.ceil(qi * Lq) if lv != "day" else g0 + qi * 360
            if qi >= 1: ps, pe = g0 + math.ceil((qi - 1) * Lq), cs
            else: ps, pe = (g0 - math.ceil(Lq) if lv != "day" else g0 - (N - 1080)), g0
            rng = lambda M, a=ps, e=pe: (M.h[a:e].max(), M.l[a:e].min())
            cur = lambda M, a=cs, e=g + 5: (M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min())
            return (lv, cs), rng, cur, pe
        if roll[i]: return None
        if lv == "week":
            if not wq[i]: return None
            key = (mon[i], wq[i]); j = wpos[key]
            if j == 0: return None
            prev = wgroups[wkeys[j - 1]]; grp = wgroups[key]
        else:
            if not wom[i]: return None
            key = (mon[i].year, mon[i].month, wom[i]); j = mpos[key]
            if j == 0: return None
            prev = mgroups[mkeys[j - 1]]; grp = mgroups[key]
        if any(roll[x] for x in prev) or i - prev[-1] > 10: return None
        before = [x for x in grp if x < i]
        rng = lambda M, P=prev: (M.dh[P].max(), M.dl[P].min())
        def cur(M, Bf=before, a=g0, e=g + 5):
            r = [M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min()]
            if Bf: r = [max(r[0], M.dh[Bf].max()), min(r[1], M.dl[Bf].min()), max(r[2], M.dch[Bf].max()), min(r[3], M.dcl[Bf].min())]
            return r
        return (lv, key), rng, cur, (prev[-1] + 1) * N

    ev = []
    for i in range(1, n):
        if days[i].year < y0: continue
        g0 = i * N; done = set(); dayto = NQ.o[g0 + 360]; pdayto = NQ.o[(i - 1) * N + 360]
        for b in range(0, LAST // 5):
            m = 5 * b; g = g0 + m
            q = [wom[i], wq[i], min(m // 360, 3) + 1, (m % 360) // 90 + 1, int((m % 90) // 22.5) + 1]
            CA = chain_of(q, "A")
            if not any(c and c[0] >= 3 for c in CA): continue
            t90 = g0 + (m // 90) * 90 + 23; t90 = t90 if g >= t90 else t90 - 90
            tse = g0 + (m // 360) * 360 + 90; tse = tse if g >= tse else tse - 360
            tos = np.array([mto[i], wto[i], dayto if m >= 360 else pdayto, NQ.o[tse] if tse >= 0 else np.nan, NQ.o[t90] if t90 >= 0 else np.nan])
            tos = tos[np.isfinite(tos)]; px = NQ.c[g + 4]; LVcache = {}
            for k in range(5):
                if q[k] is None or CA[k][0] < 3: continue
                L = level(i, m, k)
                if L is None: continue
                qid, rng, cur, _ = L; LVcache[k] = L
                PN, PE, CN, CE = rng(NQ), rng(ES), cur(NQ), cur(ES)
                bN = (NQ.H5[g // 5], NQ.L5[g // 5], NQ.C5[g // 5], NQ.C5[g // 5]); bE = (ES.H5[g // 5], ES.L5[g // 5], ES.C5[g // 5], ES.C5[g // 5])
                for mode, (ih, il) in (("wick", (0, 1)), ("close", (2, 3))):
                    for side in (-1, 1):
                        if (qid, side, mode) in done: continue
                        x = ih if side == -1 else il
                        bey = (lambda a_, p_: a_ > p_) if side == -1 else (lambda a_, p_: a_ < p_)
                        pN, pE = (PN[0], PE[0]) if side == -1 else (PN[1], PE[1])
                        tn, te = bey(CN[x], pN), bey(CE[x], pE)
                        if tn == te or not ((bey(bN[x], pN) and tn) or (bey(bE[x], pE) and te)): continue
                        done.add((qid, side, mode))
                        cnt = int(np.sum(px > tos)) if side == -1 else int(np.sum(px < tos))
                        if cnt < 2: continue
                        stp = (CN[0] + TICK) if side == -1 else (CN[1] - TICK); liq = PN[1] if side == -1 else PN[0]
                        # untaken opposite previous-quarter levels of every cycle ("liquidity says where")
                        opp = []
                        for kk in range(5):
                            LL = LVcache.get(kk) or (level(i, m, kk) if q[kk] is not None else None)
                            if LL is None: continue
                            LVcache[kk] = LL; ph, pl = LL[1](NQ); pe = LL[3]
                            lvv = pl if side == -1 else ph
                            if pe < g + 5:
                                seen = NQ.l[pe:g + 5].min() if side == -1 else NQ.h[pe:g + 5].max()
                                if (seen > lvv) if side == -1 else (seen < lvv): opp.append(lvv)
                        E = entries(NQ, ES, g, side, stp, g0 + LAST); E.update(mss(NQ, g, side, stp, g0 + LAST)); R = {}
                        for en in ENT:
                            v = E.get(en)
                            if v is None: continue
                            a0, ee, sp = v; rk = abs(ee - sp)
                            if rk < 0.001 * ee or a0 >= g0 + FLAT: continue
                            far = [o for o in opp if (ee - o) * -side >= 2 * rk] 
                            nxt = (max(far) if side == -1 else min(far)) if far else None
                            lk = (liq - ee) * side >= rk
                            for tg, tv in (("2R", ee + side * 2 * rk), ("3R", ee + side * 3 * rk), ("LIQ", liq if lk else None), ("NEXT", nxt)):
                                if tv is not None:
                                    r, rr = path(NQ, a0, g0 + FLAT, side, ee, sp, tv); R[en + "|" + tg] = (r, COST / rr)
                        if R:
                            ev.append(dict(y=days[i].year, mode=mode, cnt=cnt, q=q[k], A=CA[k], k=k, R=R))
    return ev


def table(ev):
    """vectorised: per entry|target the events that have it, then one boolean mask per grid cell."""
    if not ev: return {v: (np.array([]),) * 4 for v in GRID}
    y = np.array([e["y"] for e in ev]); md = np.array([e["mode"] == "wick" for e in ev]); cnt = np.array([e["cnt"] for e in ev])
    qq = np.array([e["q"] for e in ev]); L = np.array([e["A"][0] for e in ev])
    sm = np.array([e["k"] == e["A"][2] for e in ev]); lg = np.array([e["k"] == e["A"][1] for e in ev])
    pa, pb, pc = (y >= CH[0]) & (y <= CH[1]), (y >= JU[0]) & (y <= JU[1]), (y >= CF[0]) & (y <= CF[1])
    net, cst, has = {}, {}, {}
    for et in [e + "|" + t for e in ENT for t in TGT]:
        h = np.array([et in e["R"] for e in ev]); r = np.array([e["R"][et][0] if et in e["R"] else 0.0 for e in ev])
        c = np.array([e["R"][et][1] if et in e["R"] else 0.0 for e in ev]); has[et], net[et], cst[et] = h, r - c, c
    out = {}
    for v in GRID:
        cl, cq, kc, mo, cp, et = v
        m = has[et] & (L >= cl) & (md == (mo == "wick")) & (cnt >= cp)
        if cq != "any": m &= qq == cq
        if kc == "small": m &= sm
        if kc == "large": m &= lg
        x = net[et]
        out[v] = (x[m & pa], x[m & pb], (x - cst[et])[m & pb], x[m & pc])
    return out


def pick(tb):
    best = None
    for v, (a, b, b2, c) in tb.items():
        s = st(a)
        if s[0] >= 100 and (best is None or s[2] > best[1]): best = (v, s[2])
    return best[0] if best else None


def family(tb): return sum(1 for a, b, b2, c in tb.values() if st(a)[1] > 0 and st(b)[1] > 0 and st(a)[2] >= 1 and st(b)[2] >= 1)
def name(v): return f"chain>={v[0]} Q{v[1]!s:3} key {v[2]:5} {v[3]:5} compass>={v[4]} {v[5]}"


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    Aa = {s["d"].normalize(): s for s in SN}; Bb = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(Aa) & set(Bb)) if d >= pd.Timestamp("2015-09-01")]
    NQ, ES = Mk([Aa[d] for d in days]), Mk([Bb[d] for d in days])
    say(f"TAL FACTORY v4 - {len(GRID)} variants, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d}; choose 2023-24, judge 2025-26, confirm 2016-22")
    if "--check" in sys.argv:
        ev = run(days[:150], NQ, ES, y0=days[0].year)
        say(f"check: {len(ev)} events in 150 sessions; by chain Q " + ", ".join(f"Q{x} {sum(e['q'] == x for e in ev)}" for x in (1, 2, 3, 4)))
        for en in ENT: say(f"  entry {en:6}: {sum(any(k.startswith(en + '|') for k in e['R']) for e in ev)} events fill | NEXT target on {sum((en + '|NEXT') in e['R'] for e in ev)}")
        sys.exit()
    ev = run(days, NQ, ES); tb = table(ev); say(f"{len(ev)} events 2016-26")
    rows = sorted([r for r in tb.items() if len(r[1][0]) >= 100], key=lambda kv: -st(kv[1][0])[2])
    say("\n## top 30 on CHOOSE 2023-24 (n >= 100)                      choose 2023-24          | judge 2025-26          | confirm 2016-22")
    for v, (a, b, b2, c) in rows[:30]:
        sa, sb, sc = st(a), st(b), st(c)
        say(f"  {name(v):58} | n {sa[0]:4d} {sa[1]:+.3f}R t {sa[2]:+5.2f} | n {sb[0]:4d} {sb[1]:+.3f}R t {sb[2]:+5.2f} | n {sc[0]:5d} {sc[1]:+.3f}R t {sc[2]:+5.2f}")
    say("\n## each choice on its own: median avg R on 2023-24 / 2025-26 / 2016-22 over the variants that use it (n >= 30)")
    for d, vals in enumerate(((3, 4), ("any", 1, 2, 3, 4), ("any", "small", "large"), ("wick", "close"), (2, 3), ENT, TGT)):
        for val in vals:
            sel = [(a, b, c) for v, (a, b, b2, c) in tb.items()
                   if (v[5].split("|")[0] == val if d == 5 else v[5].split("|")[1] == val if d == 6 else v[d] == val) and len(b) >= 30 and len(a) >= 30]
            if sel: say(f"  D{d + 1} {str(val):6}: {np.median([st(a)[1] for a, b, c in sel]):+.3f} / {np.median([st(b)[1] for a, b, c in sel]):+.3f} / {np.median([st(c)[1] for a, b, c in sel if len(c)]) if any(len(c) for a, b, c in sel) else 0:+.3f}R  ({len(sel)} variants)")
    v = pick(tb); fam = family(tb)
    if v is None: say("VERDICT: DEAD (no variant with 100 trades)"); sys.exit()
    a, b, b2, c = (st(x) for x in tb[v])
    say(f"\nCHOSEN: {name(v)}\n  choose {a[1]:+.3f}R t {a[2]:+.2f} n {a[0]} | judge {b[1]:+.3f}R t {b[2]:+.2f} n {b[0]} | costs x2 {b2[1]:+.3f}R | confirm 2016-22 {c[1]:+.3f}R t {c[2]:+.2f} n {c[0]}")
    say(f"  family (positive, t >= 1, in both 2023-24 and 2025-26): {fam} of {len(GRID)}")
    rng_ = np.random.default_rng(13); npk, nfam = [], []
    for k in range(10):
        perm = rng_.permutation(len(days)); ESx = Mk([Bb[days[j]] for j in perm])
        tn = table(run(days, NQ, ESx, y0=2023)); vn = pick(tn)
        npk.append(st(tn[vn][1])[1] if vn else -9.0); nfam.append(family(tn))
        say(f"  null {k + 1}: picks {name(vn) if vn else '-'} -> judge {npk[-1]:+.3f}R | family {nfam[-1]}")
    P = {"judge 2025-26 avg > 0, t >= 2": b[1] > 0 and b[2] >= 2, "choose 2023-24 avg > 0": a[1] > 0, "costs x2 > 0": b2[1] > 0,
         "pick beats >= 9 of 10 null picks": sum(b[1] > x for x in npk) >= 9, "family beats >= 9 of 10 null families": sum(fam > x for x in nfam) >= 9}
    say("\n## PASS / FAIL (fixed before the run)")
    for k2, x in P.items(): say(f"  {'PASS' if x else 'fail'}  {k2}")
    say(f"  (information) confirm 2016-22: {c[1]:+.3f}R t {c[2]:+.2f} - an edge should not be negative there")
    say(f"\nVERDICT: {'ALIVE' if all(P.values()) else 'DEAD'}")
    open(os.path.join(H, "tal_factory2_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
