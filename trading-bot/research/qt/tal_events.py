"""TAL EVENTS (v5) - does Tal's SSMT mark the turn? An event study, not a P&L test. Pre-registration: qt/TAL_DOOR.md "v5".
A trader in hindsight trusts one thing: the high (low) that made the SSMT holds. So for EVERY SSMT event (key on any cycle,
wick / close, door or not, any compass) measure from the next 5-min open, with the stop 1 tick beyond NQ's quarter extreme:
  HOLD  the stop is never touched before 15:55            REACH3  price reaches 3R before the stop
  (R = the distance from entry to that stop; no costs - this measures information, not a strategy)
GROUPS: door (chain >= 3, Q4/Q1 links) yes / no x chain quarter 1-4 (the key cycle's quarter) x key cycle (month .. 90 min)
  x SSMT wick / close x compass (>= 2 true opens) yes / no.  Every group is also run on 10 NULLS (ES from a random other day).
A group is FLAGGED if its real HOLD rate beats all 10 nulls in BOTH 2023-24 and 2025-26 (n >= 50 in each). If real and nulls
were alike, a group beats all 10 in one period with chance 1/11, in both ~1/121. FAMILY TEST: the number of flagged groups
vs that binomial expectation (p < 0.01). The same for REACH3. Tal's claim in this language: door + compass groups are
flagged and no-door groups are not.
2016-22 shown for every flagged group as information.
    python qt\\tal_events.py [--check]   -> qt\\tal_events_results.txt
"""
import os, sys, math, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from tal_door import N, TICK, FLAT, LAST, LV, build
from tal_factory import Mk, chain_of
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PER = {"2016-22": (2016, 2022), "2023-24": (2023, 2024), "2025-26": (2025, 2026)}


def run(days, NQ, ES, y0):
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
        g0 = i * N; done = set(); dayto = NQ.o[g0 + 360]; pdayto = NQ.o[(i - 1) * N + 360]; end = g0 + FLAT
        for b in range(0, LAST // 5):
            m = 5 * b; g = g0 + m
            q = [wom[i], wq[i], min(m // 360, 3) + 1, (m % 360) // 90 + 1, int((m % 90) // 22.5) + 1]
            CA = chain_of(q, "A")
            t90 = g0 + (m // 90) * 90 + 23; t90 = t90 if g >= t90 else t90 - 90
            tse = g0 + (m // 360) * 360 + 90; tse = tse if g >= tse else tse - 360
            tos = np.array([mto[i], wto[i], dayto if m >= 360 else pdayto, NQ.o[tse] if tse >= 0 else np.nan, NQ.o[t90] if t90 >= 0 else np.nan])
            tos = tos[np.isfinite(tos)]; px = NQ.c[g + 4]
            for k, lv in enumerate(LV):
                if q[k] is None: continue
                if lv in ("m90", "session", "day"):
                    Lq = {"m90": 22.5, "session": 90.0, "day": 360.0}[lv]; qi = int(m // Lq)
                    if lv == "day" and qi > 3: continue
                    cs = g0 + math.ceil(qi * Lq) if lv != "day" else g0 + qi * 360
                    if qi >= 1: ps, pe = g0 + math.ceil((qi - 1) * Lq), cs
                    else: ps, pe = (g0 - math.ceil(Lq) if lv != "day" else g0 - (N - 1080)), g0
                    qid = (lv, cs)
                    PN = (NQ.h[ps:pe].max(), NQ.l[ps:pe].min()); PE = (ES.h[ps:pe].max(), ES.l[ps:pe].min())
                    cur = lambda M, a=cs, e=g + 5: (M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min())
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
                    PN = (NQ.dh[prev].max(), NQ.dl[prev].min()); PE = (ES.dh[prev].max(), ES.dl[prev].min())
                    def cur(M, Bf=before, a=g0, e=g + 5):
                        r = [M.h[a:e].max(), M.l[a:e].min(), M.C5[a // 5:e // 5].max(), M.C5[a // 5:e // 5].min()]
                        if Bf: r = [max(r[0], M.dh[Bf].max()), min(r[1], M.dl[Bf].min()), max(r[2], M.dch[Bf].max()), min(r[3], M.dcl[Bf].min())]
                        return r
                CN, CE = cur(NQ), cur(ES)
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
                        a = g + 5
                        if a >= end: continue
                        e = NQ.o[a]; stp = (CN[0] + TICK) if side == -1 else (CN[1] - TICK); risk = (stp - e) * -side
                        if risk < 0.0005 * e: continue
                        hh, ll = NQ.h[a:end], NQ.l[a:end]
                        hs = (hh >= stp) if side == -1 else (ll <= stp)
                        js = int(np.argmax(hs)) if hs.any() else len(hh)
                        tg = e + side * 3 * risk; ht = ((ll <= tg) if side == -1 else (hh >= tg))[:js]
                        comp = (int(np.sum(px > tos)) if side == -1 else int(np.sum(px < tos))) >= 2
                        ev.append((days[i].year, CA[k][0] >= 3, q[k], k, mode == "wick", comp, js == len(hh), bool(ht.any())))
    return np.array(ev, dtype=float) if ev else np.zeros((0, 8))


GROUPS = list(itertools.product((1, 0), (1, 2, 3, 4), range(5), (1, 0), (1, 0)))      # door, chain Q, cycle, wick, compass


def rates(E):
    """-> {(group, period): (n, hold rate, reach3 rate)}"""
    out = {}
    for gp in GROUPS:
        m = (E[:, 1] == gp[0]) & (E[:, 2] == gp[1]) & (E[:, 3] == gp[2]) & (E[:, 4] == gp[3]) & (E[:, 5] == gp[4])
        for p, (y0, y1) in PER.items():
            mm = m & (E[:, 0] >= y0) & (E[:, 0] <= y1); nn = int(mm.sum())
            out[(gp, p)] = (nn, E[mm, 6].mean() if nn else np.nan, E[mm, 7].mean() if nn else np.nan)
    return out


def gname(gp): return f"{'DOOR   ' if gp[0] else 'no door'} Q{gp[1]} {LV[gp[2]]:7} {'wick ' if gp[3] else 'close'} {'compass' if gp[4] else 'no comp'}"


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    Aa = {s["d"].normalize(): s for s in SN}; Bb = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(Aa) & set(Bb)) if d >= pd.Timestamp("2015-09-01")]
    NQ, ES = Mk([Aa[d] for d in days]), Mk([Bb[d] for d in days])
    say(f"TAL EVENTS - SSMT hold / reach-3R vs 10 random-ES nulls, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d}, {len(GROUPS)} groups")
    if "--check" in sys.argv:
        E = run(days[:120], NQ, ES, days[0].year)
        say(f"check: {len(E)} events in 120 sessions | door {int(E[:, 1].sum())} | hold {E[:, 6].mean():.3f} | reach3 {E[:, 7].mean():.3f}")
        sys.exit()
    R = rates(run(days, NQ, ES, 2016))
    rng_ = np.random.default_rng(17); NR = []
    for k in range(10):
        perm = rng_.permutation(len(days)); NR.append(rates(run(days, NQ, Mk([Bb[days[j]] for j in perm]), 2016)))
        say(f"  null {k + 1} done")
    for metric, ix in (("HOLD", 1), ("REACH3", 2)):
        flagged = []; tested = 0
        for gp in GROUPS:
            ok = True; usable = True
            for p in ("2023-24", "2025-26"):
                r = R[(gp, p)]
                if r[0] < 50: usable = False; break
                if not all(r[ix] > nr[(gp, p)][ix] for nr in NR): ok = False
            if not usable: continue
            tested += 1
            if ok: flagged.append(gp)
        pv = sum(math.comb(tested, j) * (1 / 121) ** j * (120 / 121) ** (tested - j) for j in range(len(flagged), tested + 1)) if tested else 1.0
        say(f"\n## {metric}: {len(flagged)} of {tested} usable groups beat all 10 nulls in BOTH 2023-24 and 2025-26 "
            f"(chance ~{tested / 121:.1f}; p {pv:.4f}) -> {'INFORMATION' if pv < 0.01 else 'no more than chance'}")
        for gp in flagged:
            row = " | ".join(f"{p} n {R[(gp, p)][0]:4d} {R[(gp, p)][ix]:.3f} (nulls {np.mean([nr[(gp, p)][ix] for nr in NR]):.3f})" for p in PER)
            say(f"  {gname(gp)} | {row}")
    say("\n## Tal's claim, pooled: hold rate, door + compass vs no door + compass (real | null mean)")
    for p in PER:
        def pool(RR, door):
            num = sum(RR[(gp, p)][0] * RR[(gp, p)][1] for gp in GROUPS if gp[0] == door and gp[4] == 1 and RR[(gp, p)][0])
            den = sum(RR[(gp, p)][0] for gp in GROUPS if gp[0] == door and gp[4] == 1 and RR[(gp, p)][0]); return num / den if den else np.nan
        say(f"  {p}: door {pool(R, 1):.3f} | no door {pool(R, 0):.3f}   ||   nulls: door {np.mean([pool(x, 1) for x in NR]):.3f} | no door {np.mean([pool(x, 0) for x in NR]):.3f}")
    open(os.path.join(H, "tal_events_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
