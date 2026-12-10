"""TAL'S DOOR + KEY + COMPASS (the user's transcript of Tal Yitzhak, 10 Dec 2026). Pre-registration: qt/TAL_DOOR.md.
Everything below is fixed BEFORE any real run. NQ is traded; ES is the correlated pair.
  CYCLES (ladder, big -> small): month | week | day | session | 90 min. Each splits into 4 quarters:
    month  : the week of the month by its Monday's date: 1-7 Q1, 8-14 Q2, 15-21 Q3, 22-28 Q4, 29+ none
    week   : Mon Q1, Tue Q2, Wed Q3, Thu Q4, Fri none                       (a session is named by its trading day)
    day    : from 18:00 NY: 18-00 Q1, 00-06 Q2, 06-12 Q3, 12-17 Q4
    session: each 6 h block in 4 x 90 min          90 min: each 90-min block (from 18:00) in 4 x 22.5 min
  DOOR (when): at a 5-min bar, a chain = >= 3 cycles ADJACENT on the ladder (no skipping) whose current quarters are
    the same number; the one exception: a Q4 next to a Q1 also links. A cycle is "in the door" if it is in such a chain.
  KEY (direction): SSMT on a cycle's PREVIOUS quarter: NQ's high takes that quarter's high and ES's does not (or ES takes
    it and NQ does not) -> SHORT NQ; the same on lows -> LONG NQ. Checked on wicks, first bar that takes it, one signal
    per cycle-quarter per side.
  COMPASS (filter): true opens = the open of each cycle's Q2 (month: week 2's first session; week: Monday 18:00; day:
    00:00; session: its 2nd 90 min; 90 min: its 2nd 22.5 min; before a cycle's Q2 starts, the previous cycle's).
    SHORT only if NQ is above >= 2 of the 5 true opens; LONG only if below >= 2.
  TRADE: NQ, next 5-min open; stop 1 tick beyond NQ's extreme of the current quarter of that cycle; flat 15:55; no new
    entries after 15:45; risk >= 0.02 % of price. Cost 0.5 pt (x2 tested). Results in R.
  TARGET (the only choice, on 2012-19 by t): 2R | 3R | LIQ = the other side of the same previous quarter (no trade if
    it is < 1R away).
  BOOK = door AND key AND compass.  CONTROL = key AND compass with that cycle NOT in a door (the claim: the door matters).
  Week / month signals are skipped in roll and expiry weeks (contract switch inside the range).
PASS (all): 2020-26 avg R > 0 with t >= 2 | 2012-19 avg R > 0 | the book beats the control by >= 0.05 R in BOTH periods
  | costs x2 still > 0 on 2020-26 | NULL: ES taken from a random other day (10 runs) - the real 2020-26 avg R beats >= 9.
    python qt\\tal_door.py [--check]   -> qt\\tal_door_results.txt
"""
import os, sys, math, datetime as dt, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "prop"))
sys.path.insert(0, os.path.join(H, "..", "loop"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
N = 1380; TICK = 0.25; COST = 0.5; FLAT = (15 * 60 + 55 - 18 * 60) % 1440; LAST = FLAT - 10
LV = ["month", "week", "day", "session", "m90"]


def third_friday(y, m):
    d = dt.date(y, m, 1); d += dt.timedelta((4 - d.weekday()) % 7); return d + dt.timedelta(14)


ROLL = {tuple((third_friday(y, m) - dt.timedelta(d)).isocalendar()[:2]) for y in range(2010, 2028) for m in (3, 6, 9, 12) for d in (0, 7)}


def link(a, b): return a is not None and b is not None and (a == b or {a, b} == {1, 4})


def chains(q):
    """q = quarters by ladder level -> set of levels that sit in a chain of >= 3 adjacent linked levels."""
    ind = set(); i = 0
    while i < len(q):
        j = i
        while j + 1 < len(q) and link(q[j], q[j + 1]): j += 1
        if j - i + 1 >= 3: ind |= set(range(i, j + 1))
        i = j + 1
    return ind


class Mk:
    def __init__(self, S):
        self.h = np.concatenate([s["h"][:N] for s in S]).astype(float); self.l = np.concatenate([s["l"][:N] for s in S]).astype(float)
        self.o = np.concatenate([s["o"][:N] for s in S]).astype(float); self.c = np.concatenate([s["c"][:N] for s in S]).astype(float)
        self.dh = self.h.reshape(-1, N).max(1); self.dl = self.l.reshape(-1, N).min(1)


def build(days):
    """calendar facts per session index."""
    wd = [d.weekday() for d in days]
    mon = [d - pd.Timedelta(days=d.weekday()) for d in days]
    wom = [((m.day - 1) // 7 + 1) if m.day <= 28 else None for m in mon]
    wq = [w + 1 if w <= 3 else None for w in wd]
    roll = [tuple(d.isocalendar()[:2]) in ROLL for d in days]
    return wd, mon, wom, wq, roll


def run(days, NQ, ES, detail=False, book_only=False):
    n = len(days); wd, mon, wom, wq, roll = build(days)
    # week true open: Monday session's 18:00 open is Tuesday's session o[0] -> per session, latest formed
    wto = np.full(n, np.nan); mto = np.full(n, np.nan); last_w = last_m = np.nan; cur_wk = cur_mo = None; seen2 = False
    for i, d in enumerate(days):
        if wd[i] == 1: last_w = NQ.o[i * N]                              # Tuesday session opens Monday 18:00
        wto[i] = last_w
        if (d.year, d.month) != cur_mo: cur_mo = (d.year, d.month); seen2 = False
        if wom[i] == 2 and not seen2 and wd[i] <= 1: last_m = NQ.o[i * N]; seen2 = True
        mto[i] = last_m
    # month / week quarter groups (session index lists) for previous-quarter ranges
    wgroups = {}; mgroups = {}
    for i in range(n):
        if wq[i]: wgroups.setdefault((mon[i], wq[i]), []).append(i)
        if wom[i]: mgroups.setdefault((mon[i].year, mon[i].month, wom[i]), []).append(i)
    wkeys = sorted(wgroups); mkeys = sorted(mgroups); wpos = {k: j for j, k in enumerate(wkeys)}; mpos = {k: j for j, k in enumerate(mkeys)}
    sigs = []
    for i in range(1, n):
        g0 = i * N; done = set()
        dayto = NQ.o[g0 + 360] if True else np.nan; pdayto = NQ.o[(i - 1) * N + 360]
        for b in range(0, LAST // 5):
            m = 5 * b; g = g0 + m
            q90 = int((m % 90) // 22.5) + 1; qs = (m % 360) // 90 + 1; qd = min(m // 360, 3) + 1
            q = [wom[i], wq[i], qd, qs, q90]; door = chains(q)
            # true opens (latest formed at minute m)
            t90 = g0 + (m // 90) * 90 + 23; t90 = t90 if g >= t90 else t90 - 90
            tse = g0 + (m // 360) * 360 + 90; tse = tse if g >= tse else tse - 360
            tos = [mto[i], wto[i], dayto if m >= 360 else pdayto, NQ.o[tse] if tse >= 0 else np.nan, NQ.o[t90] if t90 >= 0 else np.nan]
            px = NQ.c[g + 4]
            above = sum(px > t for t in tos if np.isfinite(t)); below = sum(px < t for t in tos if np.isfinite(t))
            for k, lv in enumerate(LV):
                if q[k] is None or (book_only and k not in door): continue
                if lv in ("m90", "session", "day"):
                    Lq = {"m90": 22.5, "session": 90.0, "day": 360.0}[lv]
                    qi = int(m // Lq); cs = g0 + math.ceil(qi * Lq) if lv != "day" else g0 + min(qi, 3) * 360
                    if lv == "day" and qi > 3: continue
                    if qi >= 1: ps = g0 + math.ceil((qi - 1) * Lq); pe = cs
                    else: ps = g0 - math.ceil(Lq) if lv != "day" else g0 - (N - 1080); pe = g0
                    qid = (lv, cs)
                    def rng(M, a=ps, e=pe): return M.h[a:e].max(), M.l[a:e].min()
                    def cur(M, a=cs, e=g + 5): return M.h[a:e].max(), M.l[a:e].min()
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
                    def rng(M, P=prev): return M.dh[P].max(), M.dl[P].min()
                    def cur(M, Bf=before, a=g0, e=g + 5):
                        hh, ll = M.h[a:e].max(), M.l[a:e].min()
                        if Bf: hh, ll = max(hh, M.dh[Bf].max()), min(ll, M.dl[Bf].min())
                        return hh, ll
                (pnh, pnl), (peh, pel) = rng(NQ), rng(ES)
                (cnh, cnl), (ceh, cel) = cur(NQ), cur(ES)
                bh, bl = NQ.h[g:g + 5].max(), NQ.l[g:g + 5].min(); bhe, ble = ES.h[g:g + 5].max(), ES.l[g:g + 5].min()
                for side in (-1, 1):
                    if (qid, side) in done: continue
                    if side == -1:
                        tn, te = cnh > pnh, ceh > peh; fresh = (bh > pnh and tn) or (bhe > peh and te)
                    else:
                        tn, te = cnl < pnl, cel < pel; fresh = (bl < pnl and tn) or (ble < pel and te)
                    if tn == te or not fresh: continue
                    done.add((qid, side))
                    e = NQ.o[g + 5]; stp = (cnh + TICK) if side == -1 else (cnl - TICK); risk = (stp - e) * -side
                    if risk < 0.0002 * e: continue
                    liq = pnl if side == -1 else pnh; lok = (liq - e) * side >= risk
                    comp = (above >= 2) if side == -1 else (below >= 2)
                    if book_only and not comp: continue
                    R = {}
                    for tg, tv in (("2R", e + side * 2 * risk), ("3R", e + side * 3 * risk), ("LIQ", liq if lok else None)):
                        R[tg] = path(NQ, g + 5, g0 + FLAT, side, e, stp, tv) if tv is not None else None
                    sigs.append(dict(d=days[i], lv=lv, side=side, door=k in door, comp=comp, risk=risk, e=e, **R,
                                     **({"q": tuple(q), "m": m} if detail else {})))
    return sigs


def path(M, a, end, side, e, stp, tgt):
    """-> gross R and risk; cost applied later. stop first (also in the entry minute); target not in the entry minute;
    a minute that touches both counts as the stop; flat at end."""
    risk = abs(e - stp); hh, ll = M.h[a:end], M.l[a:end]
    hs = (ll <= stp) if side == 1 else (hh >= stp); ht = (hh >= tgt) if side == 1 else (ll <= tgt); ht[0] = False
    i_s = int(np.argmax(hs)) if hs.any() else 10 ** 9; i_t = int(np.argmax(ht)) if ht.any() else 10 ** 9
    if i_s == 10 ** 9 and i_t == 10 ** 9: return (M.c[end - 1] - e) * side / risk, risk
    return (-1.0, risk) if i_s <= i_t else (abs(tgt - e) / risk, risk)


def rs(T, tg, cm=1.0):
    out = []
    for s in T:
        v = s[tg]
        if v is None: continue
        out.append((s["d"].year, v[0] - COST * cm / v[1]))
    return out


def st(x):
    x = np.array(x)
    if len(x) < 3: return len(x), 0.0, 0.0
    return len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def cell(T, tg, y0, y1, cm=1.0): return st([r for y, r in rs(T, tg, cm) if y0 <= y <= y1])


def fmt(c): return f"n {c[0]:5d} avg {c[1]:+.3f}R t {c[2]:+5.2f}"


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    A = {s["d"].normalize(): s for s in SN}; Bm = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(A) & set(Bm)) if d.year >= 2011]
    NQ, ES = Mk([A[d] for d in days]), Mk([Bm[d] for d in days])
    say(f"TAL DOOR + KEY + COMPASS - NQ traded, ES pair, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d} ({len(days)} sessions)")
    if "--check" in sys.argv:
        T = run(days[:60], NQ, ES, detail=True)
        say(f"check: {len(T)} signals in the first 60 sessions; door {sum(s['door'] for s in T)}, compass {sum(s['comp'] for s in T)}")
        for s in [x for x in T if x["door"]][:6]:
            say(f"  {s['d']:%Y-%m-%d %a} m {s['m']:4d} q {s['q']} lv {s['lv']:7} side {s['side']:+d} comp {s['comp']} 2R {s['2R']}")
        sys.exit()
    T = run(days, NQ, ES); T = [s for s in T if s["d"].year >= 2012]
    say(f"{len(T)} key signals 2012-26 (door {sum(s['door'] for s in T)}, compass {sum(s['comp'] for s in T)})")
    groups = [("KEY only", lambda s: True), ("KEY + COMPASS", lambda s: s["comp"]), ("KEY + DOOR", lambda s: s["door"]),
              ("BOOK: DOOR + KEY + COMPASS", lambda s: s["door"] and s["comp"]), ("CONTROL: KEY + COMPASS, NO DOOR", lambda s: s["comp"] and not s["door"])]
    for tg in ("2R", "3R", "LIQ"):
        say(f"\n## target {tg}            2012-19                         | 2020-26")
        for nm, f in groups:
            X = [s for s in T if f(s)]; say(f"  {nm:34} {fmt(cell(X, tg, 2012, 2019))} | {fmt(cell(X, tg, 2020, 2026))}")
    BK = [s for s in T if s["door"] and s["comp"]]; CT = [s for s in T if s["comp"] and not s["door"]]
    tg = max(("2R", "3R", "LIQ"), key=lambda t: cell(BK, t, 2012, 2019)[2]); say(f"\nCHOSEN target on 2012-19: {tg}")
    say("\n## the book by cycle (2020-26)")
    for lv in LV: say(f"  {lv:8} {fmt(cell([s for s in BK if s['lv'] == lv], tg, 2020, 2026))}")
    a, b = cell(BK, tg, 2012, 2019), cell(BK, tg, 2020, 2026); ca, cb = cell(CT, tg, 2012, 2019), cell(CT, tg, 2020, 2026)
    c2 = cell(BK, tg, 2020, 2026, 2.0)
    rng_ = np.random.default_rng(7); nulls = []
    for k in range(10):
        perm = rng_.permutation(len(days)); ESx = Mk([Bm[days[j]] for j in perm])
        TN = [s for s in run(days, NQ, ESx, book_only=True) if s["d"].year >= 2020 and s["door"] and s["comp"]]
        nulls.append(cell(TN, tg, 2020, 2026)[1]); say(f"  null {k + 1}: {nulls[-1]:+.3f}R")
    P = {"2020-26 avg > 0, t >= 2": b[1] > 0 and b[2] >= 2, "2012-19 avg > 0": a[1] > 0,
         "beats control by 0.05R in both": a[1] - ca[1] >= 0.05 and b[1] - cb[1] >= 0.05, "costs x2 > 0": c2[1] > 0,
         "beats >= 9 of 10 nulls": sum(b[1] > x for x in nulls) >= 9}
    say("\n## PASS / FAIL (fixed before the run)")
    for k, v in P.items(): say(f"  {'PASS' if v else 'fail'}  {k}")
    say(f"\nVERDICT: {'ALIVE' if all(P.values()) else 'DEAD'}  (book {fmt(b)} vs control {fmt(cb)} on 2020-26)")
    open(os.path.join(H, "tal_door_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
