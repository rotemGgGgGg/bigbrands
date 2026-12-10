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
  TARGET: 2R | 3R | LIQ = the other side of the same previous quarter (no trade if < 1R away). Entry x target chosen
    together on 2023-24 by t (n >= 100).
  BOOK = door AND key AND compass.  CONTROL = key AND compass with that cycle NOT in a door (the claim: the door matters).
  Week / month signals are skipped in roll and expiry weeks (contract switch inside the range).
YEARS (user, 10 Dec 2026: only the new years): CHOOSE on 2023-24, JUDGE once on 2025-26; 2012-22 printed as information.
PASS (all): 2025-26 avg R > 0 with t >= 2 | 2023-24 avg R > 0 | the book beats the no-door control by >= 0.05 R in both
  | costs x2 still > 0 on 2025-26 | NULL: ES from a random other day (10 runs), each null PICKS ITS OWN best variant the
  same way - the real 2025-26 avg R must beat >= 9 of them.
MIN STOP (v2): the risk of every entry >= 0.1 % of price - the house rule from loop round 49 (1-min stops under it are
  eaten by the cost). Added after v1 showed ~ -0.3 R a trade from costs on tiny stops; owned as a v2 change.
ENTRY MENU (the user: Tal's entries change between PSP, QT FVG and more): see entries(); 6 entries x 3 targets = 18 variants.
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
        self.H5 = self.h.reshape(-1, 5).max(1); self.L5 = self.l.reshape(-1, 5).min(1)
        self.O5 = self.o[0::5].copy(); self.C5 = self.c[4::5].copy()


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
                    E = entries(NQ, ES, g, side, stp, g0 + LAST)
                    R = {}
                    for en, v in E.items():
                        if v is None: R[en] = None; continue
                        a0, ee, sp = v; rk = abs(ee - sp); lk = (liq - ee) * side >= rk
                        for tg, tv in (("2R", ee + side * 2 * rk), ("3R", ee + side * 3 * rk), ("LIQ", liq if lk else None)):
                            R[en + "|" + tg] = path(NQ, a0, g0 + FLAT, side, ee, sp, tv) if (tv is not None and rk >= 0.001 * ee) else None
                    sigs.append(dict(d=days[i], lv=lv, side=side, door=k in door, comp=comp, risk=risk, e=e, R=R,
                                     **({"q": tuple(q), "m": m} if detail else {})))
    return sigs


ENTRIES = ["MKT", "PSP", "FVG", "IFVG", "CISD", "FIRST"]
TARGETS = ["2R", "3R", "LIQ"]
VARIANTS = [e + "|" + t for e in ENTRIES for t in TARGETS]
WIN = 6                                                                      # bars (30 min) after the setup bar


def entries(NQ, ES, g, side, stp0, last):
    """Entry menu after a setup (door + key + compass) closed at 5-min bar B = g // 5. Each -> (first 1-min of the trade,
    entry price, stop) or None. Stop = 1 tick beyond NQ's extreme since the quarter began, updated by the bars before the
    entry. A setup whose stop is hit before the entry is void for that entry.
      MKT   next 5-min open after the setup bar
      PSP   the first bar in the window where NQ and ES close in opposite colours -> next open
      FVG   the first 5-min FVG in the trade direction in the window (bars from the setup bar on); limit at its near edge
            (short: the third bar's high; long: its low), filled if price comes back inside the window
      IFVG  the first FVG AGAINST the trade (made in the 6 bars up to the setup or in the window) that a bar CLOSES through
            -> next open
      CISD  short: a close below the open of the run of up-closing bars that ended at or before the setup bar (long: the
            mirror) -> next open
      FIRST whichever of PSP / FVG / IFVG / CISD comes first"""
    B = g // 5; out = {"MKT": (g + 5, NQ.o[g + 5], stp0)}; ext = stp0
    def tick_ext(j):
        return (NQ.H5[j] + TICK) if side == -1 else (NQ.L5[j] - TICK)
    col = lambda M, j: np.sign(M.C5[j] - M.O5[j])
    # CISD level: the run of bars against the trade ending at the setup bar
    j = B; lvl = None
    while j > B - 12 and ((col(NQ, j) > 0) if side == -1 else (col(NQ, j) < 0)): lvl = NQ.O5[j]; j -= 1
    if lvl is None:                                                         # setup bar itself was with the trade: use the last run before it
        j = B - 1
        while j > B - 12 and not ((col(NQ, j) > 0) if side == -1 else (col(NQ, j) < 0)): j -= 1
        while j > B - 12 and ((col(NQ, j) > 0) if side == -1 else (col(NQ, j) < 0)): lvl = NQ.O5[j]; j -= 1
    # IFVG candidates: FVGs against the trade in bars B-6 .. now
    ifv = []
    def fvg_against(z):                                                     # gap edge to close through, or None
        x = z - 2
        if side == -1 and NQ.L5[z] > NQ.H5[x]: return NQ.H5[x]               # bullish FVG, short when a close < its low (x.high)
        if side == 1 and NQ.H5[z] < NQ.L5[x]: return NQ.L5[x]                # bearish FVG, long when a close > its high (x.low)
        return None
    for z in range(B - 4, B + 1):
        v = fvg_against(z)
        if v is not None: ifv.append(v)
    got = {k: None for k in ("PSP", "FVG", "IFVG", "CISD")}; lim = None
    for w in range(1, WIN + 1):
        j = B + w
        if 5 * j + 5 > last: break
        a = 5 * j
        # limit fill of a pending FVG order inside this bar (stop checked by the path from the fill minute)
        if lim is not None and got["FVG"] is None:
            hit = np.where((NQ.h[a:a + 5] >= lim) if side == -1 else (NQ.l[a:a + 5] <= lim))[0]
            if len(hit): got["FVG"] = (a + int(hit[0]), lim, ext)
        if (NQ.H5[j] >= ext) if side == -1 else (NQ.L5[j] <= ext): break       # stop taken before any later entry
        nxt = a + 5
        if got["PSP"] is None and col(NQ, j) * col(ES, j) < 0: got["PSP"] = (nxt, NQ.o[nxt], ext)
        if got["CISD"] is None and lvl is not None and ((NQ.C5[j] < lvl) if side == -1 else (NQ.C5[j] > lvl)): got["CISD"] = (nxt, NQ.o[nxt], ext)
        if got["IFVG"] is None and any((NQ.C5[j] < v) if side == -1 else (NQ.C5[j] > v) for v in ifv): got["IFVG"] = (nxt, NQ.o[nxt], ext)
        v = fvg_against(j)
        if v is not None: ifv.append(v)
        if lim is None and j - 2 >= B:
            if side == -1 and NQ.H5[j] < NQ.L5[j - 2]: lim = NQ.H5[j]
            if side == 1 and NQ.L5[j] > NQ.H5[j - 2]: lim = NQ.L5[j]
            if lim is not None and (lim - NQ.o[nxt]) * side >= 0: lim = None   # price already through the edge: no order
        ext = max(ext, tick_ext(j)) if side == -1 else min(ext, tick_ext(j))
    out.update(got)
    fs = [v for v in got.values() if v is not None]
    out["FIRST"] = min(fs, key=lambda v: v[0]) if fs else None
    return out


def path(M, a, end, side, e, stp, tgt):
    """-> gross R and risk; cost applied later. stop first (also in the entry minute); target not in the entry minute;
    a minute that touches both counts as the stop; flat at end."""
    risk = abs(e - stp); hh, ll = M.h[a:end], M.l[a:end]
    hs = (ll <= stp) if side == 1 else (hh >= stp); ht = (hh >= tgt) if side == 1 else (ll <= tgt); ht[0] = False
    i_s = int(np.argmax(hs)) if hs.any() else 10 ** 9; i_t = int(np.argmax(ht)) if ht.any() else 10 ** 9
    if i_s == 10 ** 9 and i_t == 10 ** 9: return (M.c[end - 1] - e) * side / risk, risk
    return (-1.0, risk) if i_s <= i_t else (abs(tgt - e) / risk, risk)


def rs(T, var, cm=1.0):
    out = []
    for s in T:
        v = s["R"].get(var)
        if v is None: continue
        out.append((s["d"].year, v[0] - COST * cm / v[1]))
    return out


def st(x):
    x = np.array(x)
    if len(x) < 3: return len(x), 0.0, 0.0
    return len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def cell(T, var, y0, y1, cm=1.0): return st([r for y, r in rs(T, var, cm) if y0 <= y <= y1])


def fmt(c): return f"n {c[0]:5d} avg {c[1]:+.3f}R t {c[2]:+5.2f}"


IN, CH, JU = (2012, 2022), (2023, 2024), (2025, 2026)                    # info | choose | judge


def pick(T):
    """the variant with the highest t on the CHOICE years 2023-24 (n >= 100)."""
    best = None
    for v in VARIANTS:
        c = cell(T, v, *CH)
        if c[0] >= 100 and (best is None or c[2] > best[1]): best = (v, c[2])
    return best[0] if best else None


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    A = {s["d"].normalize(): s for s in SN}; Bm = {s["d"].normalize(): s for s in SE}
    days = [d for d in sorted(set(A) & set(Bm)) if d.year >= 2011]
    NQ, ES = Mk([A[d] for d in days]), Mk([Bm[d] for d in days])
    say(f"TAL DOOR + KEY + COMPASS + ENTRY MENU - NQ traded, ES pair, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d} ({len(days)} sessions)")
    if "--check" in sys.argv:
        T = run(days[:60], NQ, ES, detail=True)
        say(f"check: {len(T)} signals in the first 60 sessions; door {sum(s['door'] for s in T)}, compass {sum(s['comp'] for s in T)}")
        for en in ENTRIES: say(f"  entry {en:5}: fills on {sum(s['R'].get(en + '|2R') is not None for s in T)} of {len(T)}")
        for s in [x for x in T if x["door"] and x["comp"]][:4]:
            say(f"  {s['d']:%Y-%m-%d %a} m {s['m']:4d} q {s['q']} lv {s['lv']:7} side {s['side']:+d} | " +
                " ".join(f"{en} {s['R'][en + '|2R'][0]:+.2f}" if s['R'].get(en + '|2R') else f"{en} -" for en in ENTRIES))
        sys.exit()
    T = run(days, NQ, ES); T = [s for s in T if s["d"].year >= 2012]
    BK = [s for s in T if s["door"] and s["comp"]]; CT = [s for s in T if s["comp"] and not s["door"]]
    say(f"{len(T)} key signals 2012-26 | book (door + key + compass) {len(BK)} | control (no door) {len(CT)}")
    say("\n## every entry x target - BOOK   info 2012-22                    | CHOOSE 2023-24                  | JUDGE 2025-26")
    for v in VARIANTS: say(f"  {v:11} {fmt(cell(BK, v, *IN))} | {fmt(cell(BK, v, *CH))} | {fmt(cell(BK, v, *JU))}")
    say("\n## the same - KEY + COMPASS, NO DOOR (control)")
    for v in VARIANTS: say(f"  {v:11} {fmt(cell(CT, v, *IN))} | {fmt(cell(CT, v, *CH))} | {fmt(cell(CT, v, *JU))}")
    v = pick(BK); say(f"\nCHOSEN on 2023-24 (highest t, n >= 100): {v}")
    if v is None: say("VERDICT: DEAD (no variant with 100 trades)"); sys.exit()
    say("\n## the chosen variant by cycle (CHOOSE 2023-24 | JUDGE 2025-26)")
    for lv in LV: X = [s for s in BK if s["lv"] == lv]; say(f"  {lv:8} {fmt(cell(X, v, *CH))} | {fmt(cell(X, v, *JU))}")
    a, b = cell(BK, v, *CH), cell(BK, v, *JU); ca, cb = cell(CT, v, *CH), cell(CT, v, *JU)
    c2 = cell(BK, v, *JU, 2.0)
    rng_ = np.random.default_rng(7); nulls = []
    for k in range(10):
        perm = rng_.permutation(len(days)); ESx = Mk([Bm[days[j]] for j in perm])
        TN = [s for s in run(days, NQ, ESx, book_only=True) if s["d"].year >= 2012]
        vn = pick(TN); nulls.append(cell(TN, vn, *JU)[1] if vn else -9.0)
        say(f"  null {k + 1}: picks {vn} -> 2025-26 {nulls[-1]:+.3f}R")
    P = {"JUDGE 2025-26 avg > 0, t >= 2": b[1] > 0 and b[2] >= 2, "CHOOSE 2023-24 avg > 0": a[1] > 0,
         "beats the no-door control by 0.05R in both": a[1] - ca[1] >= 0.05 and b[1] - cb[1] >= 0.05, "costs x2 > 0": c2[1] > 0,
         "beats >= 9 of 10 nulls (each null picks its own best variant)": sum(b[1] > x for x in nulls) >= 9}
    say("\n## PASS / FAIL (fixed before the run)")
    for k, x in P.items(): say(f"  {'PASS' if x else 'fail'}  {k}")
    say(f"\nVERDICT: {'ALIVE' if all(P.values()) else 'DEAD'}  ({v}: book {fmt(b)} vs control {fmt(cb)} on 2025-26)")
    open(os.path.join(H, "tal_door_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
