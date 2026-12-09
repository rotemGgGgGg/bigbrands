"""ICT LAB - everything mechanical in the ICT material sent 2026-12-09 (notes/SOURCES.md: 12 images, the 2022 mentorship
notes, two transcripts, the 213-page core content), as counted claims and as six separate strategies.
Everything below was fixed BEFORE any run on real data. NQ 1-minute, sessions 18:00-16:59 NY, cost 1 pt (ES 0.5).

PART A - CLAIMS, COUNTED (each next to what chance gives)
  A1 "the week's high or low forms Monday-Wednesday 70% of the time" (core L2983)
  A2 "Monday consolidates -> the week's low/high forms Tuesday / Wednesday" (weekly-profile sketch, core L2690-2737)
  A3 quarterly theory AMDX: Q2 takes ONE side of Q1 (manipulation) -> Q3 goes the other way (cheat sheet). Day quarters
     18-00 / 00-06 / 06-12 and the 90-minute quarters of 06-12.
  A4 "Asia expansion -> London consolidation -> NY continuation" (killzone image)
  A5 "the 9:30-10:30 opening range tends to create the high or low of the day" (core L4467-4487)
  A6 "a day that exceeded its 5-day ADR retraces 20-30% of its range around the London close" (core L3711-3716)
  A7 micro-cycle times 10:22 / 10:31 / 10:36 / 10:45 / 10:53 / 10:58 / 11:07 as turning points (playbook image)
  A8 "a daily high takes out the previous high, the next day's high is lower -> short on day 3" (2022 ep 16)
  A9 "the opening range gap (previous close to the 9:30 open) tends to fill" (2022 ep 34)
  A10 stock-index seasonals by month (core L4759-4771)
  Placebo for the intraday counts: the same day with every 1-minute return's sign flipped at random (keeps the day's
  volatility clock, removes any direction structure).

PART B - SIX STRATEGIES (a small grid each, chosen on 2012-19 by t with n >= 100 [weekly: 50]; then the RDM battery;
sister = ES; late = one minute later at the open; control = the same trade WITHOUT the ICT ingredient)
 T  ICT 2022 MODEL (2022 notes ep 2-6, 24, 31): 8:30-11:00. A liquidity pool is run (overnight high/low, previous day's
    high/low, London 2-5 high/low, 7:00-8:30 high/low) -> market structure shift (closes beyond the last short-term
    low/high) with displacement that leaves an FVG -> limit entry at the FVG edge -> stop above the FVG's first candle
    (FVGC) or the sweep extreme (SWP) -> target = the opposing recent low/high since 7:00 (>= 1R away) -> out after 120
    min. Bars 2 | 5 min. Bias none | D20 (20-day trend) | P3 (short above / long below the midnight open, ep 16, 39).
    Control: the same FVG + shift with NO liquidity run before it ("don't use random FVGs", ep 6).
 C  CISD MODEL (CISD image, transcript 2): a pool is run -> a bar CLOSES beyond the OPEN of the series of candles that
    made the extreme -> entry at that close (CLS) or on the retest of that open (RET), 9:30-11:30 -> stop at the
    manipulation extreme -> target 1x | 2x the manipulation leg projected ("-1 / -2 standard deviations"). Bars 2 | 5.
    Control: the same CISD at a local extreme that ran NO pool.
 S  SMT (transcript 1; 2022 ep 7, 22, 29, 38; core L4504-4524): 9:30-11:00 a 5-minute swing low that is the low of the
    morning; ONE of NQ / ES is below its overnight low and the other is not -> long (mirror for highs). Stop at the
    swing, target 2R | 3R, out after 120 min. Bias none | D20. Control: BOTH (or neither... both) swept = no divergence.
 Q  QUARTERLY AMDX (cheat sheet): Q2 took exactly one side of Q1 -> at the Q3 open trade the other way; stop at the Q2
    extreme; target the opposite Q1 extreme (OPP) or the Q3 end (END). Day quarters | NY 90-min quarters. All | only
    when Q1 "accumulated" (range under its 20-day median). Control: no one-sided sweep, fade Q2's net direction.
 W  WEEKLY PROFILE (sketch, core L2690-2737): Monday quiet (range < 80% of the 20-day average) | any Monday; Tuesday |
    Tuesday-Wednesday runs Monday's low and a 15-minute bar closes back above it -> long (mirror); stop at the run's
    extreme; out at Monday's opposite extreme (MON) or Friday's close (FRI). Control: non-quiet Mondays.
 P  PM SESSION (2022 ep 5, 27, 41; core L4570-4610): 13:30-15:00 the lunch (12:00-13:30) low is run and a 5-minute bar
    closes back above it -> long (mirror); stop at the run's extreme; target the morning's high (AM) or the 15:55 close
    (CLS). Only with the day's direction at 13:30 (DAY) | any. Control: runs against the day's direction.
 Max 2 trades a day per strategy, none after a winner; a stop and a target in one minute = the stop.
NOT TESTABLE (no data / stated as judgement): GEX, COT, open interest, rates, forex CBDR in pips, "narrative",
"HTF PD-array matrix", PSP candles.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python ict\\ict_lab.py      (~20-60 min) -> ict\\ict_lab_results.txt + ict\\ict_trades_<T|C|S|Q|W|P>.csv

RECENT MODE (asked 2026-12-09: "not those years, closer years") - fixed before any run:
    python ict\\ict_lab.py recent     -> ict\\ict_lab_recent_results.txt
  the same strategies and grids; CHOICE on 2020-2023 (n >= 60, weekly 30), JUDGE on 2024-2026, which the choice never
  sees. Verdict on 2020-26 only, the same bars as the battery where they apply:
    R1 judge years 2024-26 > 0 with t >= 1.75, and the choice years > 0     R2 >= 70% of the years 2020-26 up
    R3 control < half of the real average       R4 ES same sign, t >= 1.5    R5 costs x2 > 0 and 1 minute late > 0
  CANDIDATE = all five | LEAD = R1 only | DEAD = R1 fails.  Three judge years are few: a pass here is a lead to
  follow on paper, not the RDM standard.
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
for p in ("dfr", "loop", "ote"): sys.path.insert(0, os.path.join(H, "..", p))
import battery as B
from ote_lab2 import J, bars, TICK
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
RECENT = len(sys.argv) > 1 and sys.argv[1].lower() == "recent"
CH, JD = ((2020, 2023), (2024, 2026)) if RECENT else ((2012, 2019), (2020, 2026))


def recent_battery(name, make, sister, say):
    f = lambda rows: np.array([g - c for d, g, c in rows if d.year >= 2020]); yr = lambda rows: np.array([d.year for d, g, c in rows if d.year >= 2020])
    t_ = lambda v: v.mean() / v.std(ddof=1) * np.sqrt(len(v)) if len(v) > 2 and v.std() > 0 else 0.0
    R = make(); net, y = f(R), yr(R)
    if len(net) < 30: say(f"{name}: only {len(net)} trades in 2020-26 -> DEAD"); return "DEAD"
    a, b = net[y <= 2023], net[y >= 2024]; ys = sorted(set(y)); up = sum(net[y == k].sum() > 0 for k in ys)
    ctl = f(make(control=True)); c2 = f(make(cost_mult=2.0)); lt = f(make(late=1)); sis = f(make(data="sister")) if sister else np.array([])
    r1 = len(a) > 10 and len(b) > 10 and a.mean() > 0 and b.mean() > 0 and t_(b) >= 1.75; r2 = up / len(ys) >= 0.7
    r3 = (ctl.mean() if len(ctl) else 0.0) < 0.5 * net.mean(); r4 = len(sis) > 30 and np.sign(sis.mean()) == np.sign(net.mean()) and t_(sis) >= 1.5
    r5 = len(c2) > 0 and c2.mean() > 0 and len(lt) > 0 and lt.mean() > 0; bp = lambda v: f"{1e4 * v.mean():+.1f} bp" if len(v) else "-"
    v = "CANDIDATE" if all((r1, r2, r3, r4, r5)) else "LEAD" if r1 else "DEAD"; ok = lambda z: "PASS" if z else "fail"
    say(f"{name}: {len(net)} trades 2020-26 | avg {bp(net)} | win {100 * np.mean(net > 0):.0f}% | t {t_(net):+.2f}")
    say(f"  R1 judge      2020-23 {bp(a)} | 2024-26 {bp(b)} (t {t_(b):+.2f}, n {len(b)})      {ok(r1)}")
    say(f"  R2 years      {up}/{len(ys)} up                                         {ok(r2)}")
    say(f"  R3 control    {bp(ctl)} vs real {bp(net)}                         {ok(r3)}")
    say(f"  R4 sister ES  {bp(sis)} (t {t_(sis):+.2f})                              {ok(r4)}")
    say(f"  R5 execution  costs x2 {bp(c2)} | 1 min late {bp(lt)}             {ok(r5)}")
    say(f"  -> {v}"); return v
END, M930, MID = J(16, 55), J(9, 30), J(0, 0)


def info(S):
    out = []
    for i, s in enumerate(S):
        if i < 21: out.append(None); continue
        P = S[i - 20:i]
        rng = float(np.mean([p["h"].max() - p["l"].min() for p in P]))
        rth = [float(S[j]["c"][J(16, 0) - 1]) for j in range(i - 21, i)]
        out.append(dict(rng=rng, b20=1 if rth[-1] > np.mean(rth[:-1]) else -1, ph=float(S[i - 1]["h"].max()), pl=float(S[i - 1]["l"].min()),
                        adr=float(np.mean([p["h"].max() - p["l"].min() for p in P[-5:]])),
                        q1d=float(np.median([p["h"][:360].max() - p["l"][:360].min() for p in P])),
                        q1n=float(np.median([p["h"][J(6, 0):J(7, 30)].max() - p["l"][J(6, 0):J(7, 30)].min() for p in P]))))
    return out


def sim(h, l, c, side, fill, e, stop, target, tmax, lim=False):
    for m in range(fill, tmax):
        if (l[m] <= stop) if side == 1 else (h[m] >= stop): return m, (stop - e) * side
        if target is not None and not (lim and m == fill) and ((h[m] >= target) if side == 1 else (l[m] <= target)): return m, (target - e) * side
    return tmax, (float(c[tmax]) - e) * side


def rec(d, side, e, stop, res, cost, fill, tag=""):
    risk = abs(e - stop)
    return (d, res / e, cost / e, res / risk, cost / risk, fill, side, e, stop, tag)


def pools(s, x, w0):
    """nearest liquidity pools not yet taken at minute w0 -> (high pool, low pool)"""
    h, l = s["h"], s["l"]; hi, lo = [float(h[:w0].max())], [float(l[:w0].min())]
    if x["ph"] > hi[0]: hi.append(x["ph"])
    if x["pl"] < lo[0]: lo.append(x["pl"])
    a, b = J(2, 0), J(5, 0)
    if w0 > b:
        lh, ll = float(h[a:b].max()), float(l[a:b].min())
        if h[b:w0].max() < lh: hi.append(lh)
        if l[b:w0].min() > ll: lo.append(ll)
    p0 = J(7, 0)
    if w0 >= p0 + 30: hi.append(float(h[p0:w0].max())); lo.append(float(l[p0:w0].min()))
    return min(hi), max(lo)


def flip(a, side):   # mirror helper: for shorts work on negated prices so one code path handles both
    return a if side == 1 else -a


# ------------------------------------------------------------------ T: ICT 2022 model
def s_T(S, I, cell, cost, late=0, control=False, **k):
    m, stopm, bias = cell; w0, w1 = J(8, 30), J(11, 0); T = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        o, h, l, c = bars(s, m); b0, b1 = w0 // m, w1 // m; pH, pL = pools(s, x, w0); ev = []
        for j in range(b0 + 2, b1):
            for side in (1, -1):                         # side -1 = short after a run on highs
                # work in mirrored space: "up" = against the trade. hi = the swept extreme
                hi_, lo_ = (h, l) if side == -1 else (-l, -h); cl = c if side == -1 else -c
                if not hi_[j] < lo_[j - 2]: continue     # FVG in the trade's direction
                A = max(b0 - 6, j - 7, 1); hb = A + int(np.argmax(hi_[A:j - 1]))
                if hb < b0: continue
                swept = hi_[hb] >= hi_[b0:hb + 1].max() and hi_[hb] > (pH if side == -1 else -pL)
                if swept == control: continue
                p = next((q for q in range(hb - 1, max(hb - 12, 0), -1) if lo_[q] < lo_[q - 1] and lo_[q] <= lo_[q + 1]), None)
                if p is None or not cl[hb + 1:j + 1].min() < lo_[p]: continue
                ev.append((j, side, hb))
        n_t, won, busy = 0, False, -1
        H1, L1 = s["h"], s["l"]
        for j, side, hb in ev:
            t0 = (j + 1) * m
            if n_t >= 2 or won or t0 <= busy: continue
            px = float(h[j]) if side == -1 else float(l[j])
            ext = float(h[hb]) if side == -1 else float(l[hb])
            stop = (float(h[j - 2]) + TICK if side == -1 else float(l[j - 2]) - TICK) if stopm == "FVGC" else ext - side * TICK
            if bias == "D20" and side != x["b20"]: continue
            if bias == "P3" and (px - float(s["o"][MID])) * side > 0: continue
            lo7 = float(L1[J(7, 0):hb * m + 1].min()) if side == -1 else float(H1[J(7, 0):hb * m + 1].max())
            fill = None
            for t in range(t0, min(t0 + 10 * m, w1)):
                if (H1[t] > ext) if side == -1 else (L1[t] < ext): break
                if (H1[t] >= px + TICK) if side == -1 else (L1[t] <= px - TICK): fill = t; break
            if fill is None: continue
            e = px
            if late:
                fill += 1; e = float(s["o"][fill])
            risk = (stop - e) * -side
            if risk < 0.0005 * e or (e - lo7) * -side < risk: continue
            xm, res = sim(H1, L1, s["c"], side, fill, e, stop, lo7, min(fill + 120, END), lim=not late)
            T.append(rec(s["d"], side, e, stop, res, cost, fill)); n_t += 1; won = res > 0; busy = xm
    return T


# ------------------------------------------------------------------ C: CISD model
def s_C(S, I, cell, cost, late=0, control=False, **k):
    m, entry, tk = cell; w0, f0, f1 = J(8, 30), J(9, 30), J(11, 30); T = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        o, h, l, c = bars(s, m); b0, bE = w0 // m, f1 // m; pH, pL = pools(s, x, w0); ev = []
        for hb in range(b0 + 1, bE):
            for side in (-1, 1):
                hi_, op, cl = (h, o, c) if side == -1 else (-l, -o, -c)
                if not hi_[hb] >= hi_[max(b0, hb - 10):hb + 1].max(): continue
                swept = hi_[hb] >= hi_[b0:hb + 1].max() and hi_[hb] > (pH if side == -1 else -pL)
                if swept == control: continue
                kk = hb if cl[hb] > op[hb] else hb - 1
                if not cl[kk] > op[kk]: continue
                a = kk
                while a - 1 >= 1 and cl[a - 1] > op[a - 1]: a -= 1
                level = op[a]; leg = hi_[hb] - level
                if leg <= 0: continue
                jt = None
                for j in range(hb + 1, min(hb + 9, len(o))):
                    if hi_[j] > hi_[hb]: break
                    if cl[j] < level: jt = j; break
                if jt is None: continue
                ev.append(((jt + 1) * m, side, float(level) * (1 if side == -1 else -1), float(leg), float(hi_[hb]) * (1 if side == -1 else -1)))
        ev.sort(); n_t, won, busy = 0, False, -1; H1, L1 = s["h"], s["l"]
        for t0, side, level, leg, ext in ev:
            if n_t >= 2 or won or t0 <= busy or not f0 <= t0 < f1: continue
            stop = ext - side * TICK
            if entry == "CLS": fill, e, lim = t0 + late, float(s["o"][t0 + late]), False
            else:
                fill = None
                for t in range(t0, min(t0 + 10 * m, f1)):
                    if (H1[t] > ext) if side == -1 else (L1[t] < ext): break
                    if (H1[t] >= level + TICK) if side == -1 else (L1[t] <= level - TICK): fill = t; break
                if fill is None: continue
                e, lim = level, not late
                if late: fill += 1; e = float(s["o"][fill])
            risk = (stop - e) * -side; target = level + side * tk * leg
            if risk < 0.0005 * e or (target - e) * side < 0.5 * risk: continue
            xm, res = sim(H1, L1, s["c"], side, fill, e, stop, target, min(fill + 120, END), lim=lim)
            T.append(rec(s["d"], side, e, stop, res, cost, fill)); n_t += 1; won = res > 0; busy = xm
    return T


# ------------------------------------------------------------------ S: SMT
def s_S(S, I, cell, cost, late=0, control=False, other=None, **k):
    tg, bias = cell; w0, w1 = J(9, 30), J(11, 0); T = []
    for i, s in enumerate(S):
        x = I[i]; so = other.get(s["d"]) if other else None
        if x is None or so is None: continue
        o5, h5, l5, c5 = bars(s, 5); b0, b1 = w0 // 5, w1 // 5; ev = []
        for side in (1, -1):
            lo_ = l5 if side == 1 else -h5
            on_m = float(s["l"][:w0].min()) if side == 1 else -float(s["h"][:w0].max())
            on_o = float(so["l"][:w0].min()) if side == 1 else -float(so["h"][:w0].max())
            for p in range(b0, b1 - 2):
                if not (lo_[p] <= lo_[p - 2:p + 3].min() and lo_[p] <= lo_[b0:p + 1].min()): continue
                cm = (p + 3) * 5
                m_sw = lo_[p] < on_m
                o_ext = float(so["l"][w0:cm].min()) if side == 1 else -float(so["h"][w0:cm].max())
                o_sw = o_ext < on_o
                if (m_sw and o_sw) if control else (m_sw != o_sw): ev.append((cm, side, float(lo_[p]) * side))
        ev.sort(); n_t, won, busy = 0, False, -1
        for cm, side, ext in ev:
            if n_t >= 2 or won or cm <= busy or cm + late >= END: continue
            if bias == "D20" and side != x["b20"]: continue
            fill = cm + late; e = float(s["o"][fill]); stop = ext - side * TICK; risk = (e - stop) * side
            if risk < 0.0005 * e: continue
            xm, res = sim(s["h"], s["l"], s["c"], side, fill, e, stop, e + side * tg * risk, min(fill + 120, END))
            T.append(rec(s["d"], side, e, stop, res, cost, fill)); n_t += 1; won = res > 0; busy = xm
    return T


# ------------------------------------------------------------------ Q: quarterly AMDX
def s_Q(S, I, cell, cost, late=0, control=False, **k):
    lvl, tgt, flt = cell; T = []
    a, b, c3, d = (0, 360, 720, 1080) if lvl == "DAY" else (J(6, 0), J(7, 30), J(9, 0), J(10, 30))
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        h, l = s["h"], s["l"]; q1h, q1l, q2h, q2l = float(h[a:b].max()), float(l[a:b].min()), float(h[b:c3].max()), float(l[b:c3].min())
        if flt == "ACC" and q1h - q1l > x["q1d" if lvl == "DAY" else "q1n"]: continue
        sh, sl = q2h > q1h, q2l < q1l
        if not control:
            if sh == sl: continue
            side = -1 if sh else 1
        else:
            if sh != sl: continue
            dd = float(s["c"][c3 - 1]) - float(s["o"][b])
            if dd == 0: continue
            side = -1 if dd > 0 else 1
        fill = c3 + late; e = float(s["o"][fill]); stop = q2h + TICK if side == -1 else q2l - TICK; risk = (e - stop) * side
        if risk < 0.0005 * e: continue
        target = None
        if tgt == "OPP":
            target = q1l if side == -1 else q1h
            if (target - e) * side <= 0: continue
        xm, res = sim(h, l, s["c"], side, fill, e, stop, target, min(d, END))
        T.append(rec(s["d"], side, e, stop, res, cost, fill))
    return T


# ------------------------------------------------------------------ W: weekly profile
def s_W(S, I, cell, cost, late=0, control=False, **k):
    days, ex, quiet = cell; T = []; wk = {}
    for i, s in enumerate(S): wk.setdefault((s["d"] - np.timedelta64(int(s["d"].weekday()), "D")), []).append(i)
    for key, idx in wk.items():
        i0 = idx[0]; x = I[i0]
        if x is None or S[i0]["d"].weekday() != 0 or len(idx) < 3: continue
        mh, ml = float(S[i0]["h"].max()), float(S[i0]["l"].min()); isq = (mh - ml) < 0.8 * x["rng"]
        if quiet == "Q":
            if isq == control: continue
        elif control: continue
        rest = idx[1:]; hh = np.concatenate([S[j]["h"] for j in rest]); ll = np.concatenate([S[j]["l"] for j in rest])
        cc = np.concatenate([S[j]["c"] for j in rest]); oo = np.concatenate([S[j]["o"] for j in rest])
        nd = sum(1 for j in rest if S[j]["d"].weekday() in ((1,) if days == "TUE" else (1, 2)))
        lim_ = nd * 1380; last = (len(rest) - 1) * 1380 + END; t0 = side = None
        for t in range(0, min(lim_, len(hh))):
            if t % 1380 > END: continue
            dn, up = ll[t] < ml, hh[t] > mh
            if dn and up: break
            if dn or up: t0, side = t, (1 if dn else -1); break
        if t0 is None: continue
        ent = None; sess_end = (t0 // 1380) * 1380 + END
        for t in range(t0, sess_end - 1):
            if (t % 1380 + 1) % 15 == 0 and ((cc[t] > ml) if side == 1 else (cc[t] < mh)): ent = t + 1; break
        if ent is None: continue
        fill = ent + late; e = float(oo[fill]); ext = float(ll[t0:ent].min()) if side == 1 else float(hh[t0:ent].max())
        stop = ext - side * TICK; risk = (e - stop) * side
        if risk < 0.0005 * e: continue
        target = (mh if side == 1 else ml) if ex == "MON" else None
        xm, res = sim(hh, ll, cc, side, fill, e, stop, target, last)
        T.append(rec(S[rest[fill // 1380]]["d"], side, e, stop, res, cost, fill % 1380))
    return T


# ------------------------------------------------------------------ P: PM session
def s_P(S, I, cell, cost, late=0, control=False, **k):
    tgt, bias = cell; L0, L1, P1, PX = J(12, 0), J(13, 30), J(15, 0), J(15, 55); T = []
    if bias == "ANY" and control: return T
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        h, l, c, o = s["h"], s["l"], s["c"], s["o"]; lh, ll = float(h[L0:L1].max()), float(l[L0:L1].min())
        dd = np.sign(float(c[L1 - 1]) - float(o[M930])); t0 = side = None
        for t in range(L1, P1):
            dn, up = l[t] < ll, h[t] > lh
            if dn and up: break
            if dn or up: t0, side = t, (1 if dn else -1); break
        if t0 is None: continue
        if bias == "DAY" and (side == dd) == control: continue
        ent = next((t + 1 for t in range(t0, P1 + 30) if (t + 1) % 5 == 0 and ((c[t] > ll) if side == 1 else (c[t] < lh))), None)
        if ent is None: continue
        fill = ent + late; e = float(o[fill]); ext = float(l[t0:ent].min()) if side == 1 else float(h[t0:ent].max())
        stop = ext - side * TICK; risk = (e - stop) * side
        if risk < 0.0005 * e: continue
        target = None
        if tgt == "AM":
            target = float(h[M930:L1].max()) if side == 1 else float(l[M930:L1].min())
            if (target - e) * side <= 0: continue
        xm, res = sim(h, l, c, side, fill, e, stop, target, PX)
        T.append(rec(s["d"], side, e, stop, res, cost, fill))
    return T


# ------------------------------------------------------------------ Part A
def claims(S, I):
    say("=== PART A - THE CLAIMS, COUNTED ===")
    rg = np.random.default_rng(7)
    wk = {}
    for i, s in enumerate(S): wk.setdefault((s["d"] - np.timedelta64(int(s["d"].weekday()), "D")), []).append(i)
    full = [v for v in wk.values() if len(v) == 5 and S[v[0]]["d"].weekday() == 0]
    hiD = [int(np.argmax([S[j]["h"].max() for j in v])) for v in full]; loD = [int(np.argmin([S[j]["l"].min() for j in v])) for v in full]
    n = len(full); W = np.cumsum(rg.standard_normal((20000, 250)), axis=1).reshape(20000, 5, 50)
    rh, rl = W.max(2).argmax(1) <= 2, W.min(2).argmin(1) <= 2
    say(f"  A1 {n} full weeks | high on Mon-Wed {100 * np.mean([d <= 2 for d in hiD]):.1f}% | low on Mon-Wed {100 * np.mean([d <= 2 for d in loD]):.1f}%"
        f" | at least one of them {100 * np.mean([a <= 2 or b <= 2 for a, b in zip(hiD, loD)]):.1f}%"
        f"   (a pure random walk: {100 * rh.mean():.0f}% / {100 * rl.mean():.0f}% / {100 * (rh | rl).mean():.0f}%; his claim 70%)")
    q = [i for i, v in enumerate(full) if I[v[0]] is not None and (S[v[0]]["h"].max() - S[v[0]]["l"].min()) < 0.8 * I[v[0]]["rng"]]
    f2 = lambda ids: 100 * np.mean([(hiD[i] in (1, 2)) or (loD[i] in (1, 2)) for i in ids]) if ids else float("nan")
    say(f"  A2 quiet Monday ({len(q)} weeks): the week's high or low forms Tue/Wed {f2(q):.1f}%  |  all weeks {f2(list(range(n))):.1f}%")
    for nm, (a, b, c3, d) in (("day quarters 18/00/06/12", (0, 360, 720, 1080)), ("NY 90-min 6:00/7:30/9:00/10:30", (J(6, 0), J(7, 30), J(9, 0), J(10, 30)))):
        k = opp = ext = k0 = opp0 = 0
        for i, s in enumerate(S):
            if I[i] is None: continue
            h, l = s["h"], s["l"]; sh, sl = h[b:c3].max() > h[a:b].max(), l[b:c3].min() < l[a:b].min()
            q3 = float(s["c"][min(d, END) - 1]) - float(s["o"][c3]); q2 = float(s["c"][c3 - 1]) - float(s["o"][b])
            if sh != sl:
                side = -1 if sh else 1; k += 1; opp += q3 * side > 0
                ext += (l[c3:d].min() < l[a:b].min()) if side == -1 else (h[c3:d].max() > h[a:b].max())
            elif q2 != 0: k0 += 1; opp0 += q3 * (-np.sign(q2)) > 0
        say(f"  A3 {nm:30} Q2 took ONE side of Q1: {k} days | Q3 went the other way {100 * opp / max(k, 1):.1f}% | Q3 reached the far side of Q1 {100 * ext / max(k, 1):.1f}%"
            f"   | no one-sided sweep: Q3 against Q2 {100 * opp0 / max(k0, 1):.1f}% (n {k0})")
    k = same = 0
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        ar = s["h"][:360].max() - s["l"][:360].min(); lr = s["h"][360:720].max() - s["l"][360:720].min()
        da = float(s["c"][359]) - float(s["o"][0]); ny = float(s["c"][1079]) - float(s["o"][720])
        if ar > 1.5 * x["q1d"] and abs(da) > 0.6 * ar and lr < ar * 0.6: k += 1; same += ny * da > 0
    say(f"  A4 Asia expansion + London consolidation: {k} days | NY 06-12 continued Asia's direction {100 * same / max(k, 1):.1f}%   (coin 50%)")
    R0, R1 = M930, J(16, 0); hit = hitp = k = 0; a6 = []; a6p = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        c = s["c"][R0:R1].astype(float); o0 = float(s["o"][R0]); k += 1
        hit += (np.argmax(s["h"][R0:R1]) < 60) or (np.argmin(s["l"][R0:R1]) < 60)
        r = np.diff(np.r_[o0, c]) * rg.choice((-1, 1), len(c)); pc = o0 + np.cumsum(r)
        hitp += (np.argmax(pc) < 60) or (np.argmin(pc) < 60)
        t = J(10, 30); hi, lo = float(s["h"][:t].max()), float(s["l"][:t].min())
        if hi - lo > x["adr"]:
            px = float(s["c"][t - 1]); up = px - lo > hi - px; seg = s["l"][t:J(13, 0)] if up else s["h"][t:J(13, 0)]
            a6.append(((hi - seg.min()) if up else (seg.max() - lo)) / (hi - lo))
            full_c = s["c"][:J(13, 0)].astype(float); rr = np.diff(np.r_[float(s["o"][0]), full_c]) * rg.choice((-1, 1), len(full_c)); pp = float(s["o"][0]) + np.cumsum(rr)
            h2, l2 = pp[:t].max(), pp[:t].min()
            if h2 > l2:
                u2 = pp[t - 1] - l2 > h2 - pp[t - 1]; a6p.append(((h2 - pp[t:].min()) if u2 else (pp[t:].max() - l2)) / (h2 - l2))
    say(f"  A5 RTH high or low made 9:30-10:30: {100 * hit / k:.1f}% of {k} days | placebo (random signs, same volatility clock) {100 * hitp / k:.1f}%")
    say(f"  A6 days already past their 5-day ADR at 10:30: {len(a6)} | retraced >= 20% of the range by 13:00: {100 * np.mean([v >= 0.2 for v in a6]):.1f}%"
        f" | placebo {100 * np.mean([v >= 0.2 for v in a6p]):.1f}%")
    w0, w1 = J(10, 0), J(11, 30); cnt = np.zeros(w1 - w0); KK = 5
    for s in S:
        h, l = s["h"], s["l"]
        for t in range(w0, w1):
            if h[t] >= h[t - KK:t + KK + 1].max() or l[t] <= l[t - KK:t + KK + 1].min(): cnt[t - w0] += 1
    mc = [22, 31, 36, 45, 53, 58, 67]
    say(f"  A7 1-minute turning points 10:00-11:30 (5 min each side): at his 7 'micro-cycle' minutes {cnt[mc].mean() / len(S) * 100:.2f}% of days each"
        f" | all other minutes {np.delete(cnt, mc).mean() / len(S) * 100:.2f}%")
    d3 = []; base = []
    for i in range(3, len(S)):
        r = (float(S[i]["c"][-1]) - float(S[i]["o"][0])) / float(S[i]["o"][0]); base.append(r)
        if S[i - 2]["h"].max() > max(S[j]["h"].max() for j in range(max(0, i - 12), i - 2)) and S[i - 1]["h"].max() < S[i - 2]["h"].max(): d3.append(r)
    say(f"  A8 high takes out the 10-day high, next day a lower high -> day 3: {len(d3)} days | average {1e4 * np.mean(d3):+.1f} bp, down {100 * np.mean(np.array(d3) < 0):.1f}%"
        f"   (all days {1e4 * np.mean(base):+.1f} bp, down {100 * np.mean(np.array(base) < 0):.1f}%)")
    g = []
    for i in range(1, len(S)):
        x = I[i]
        if x is None: continue
        pc = float(S[i - 1]["c"][J(16, 0) - 1]); op = float(S[i]["o"][M930]); gap = op - pc
        if abs(gap) < 0.1 * x["adr"]: continue
        seg = S[i]["l"][M930:J(16, 0)] if gap > 0 else S[i]["h"][M930:J(16, 0)]
        g.append((abs(gap) / x["adr"], (seg.min() <= pc) if gap > 0 else (seg.max() >= pc), -np.sign(gap) * (float(S[i]["c"][J(16, 0) - 1]) - op) / op))
    for lo_, hi_ in ((0.1, 0.3), (0.3, 0.6), (0.6, 9)):
        z = [v for v in g if lo_ <= v[0] < hi_]
        if z: say(f"  A9 opening gap {lo_}-{hi_} x ADR: {len(z)} days | filled in RTH {100 * np.mean([v[1] for v in z]):.1f}% | fading it 9:30 -> 16:00 earns {1e4 * np.mean([v[2] for v in z]):+.1f} bp")
    mo = {}
    for i in range(1, len(S)):
        if S[i]["d"].month != S[i - 1]["d"].month: mo.setdefault((S[i]["d"].year, S[i]["d"].month), [float(S[i]["o"][0]), 0])
        if (S[i]["d"].year, S[i]["d"].month) in mo: mo[(S[i]["d"].year, S[i]["d"].month)][1] = float(S[i]["c"][-1])
    his = {1: -1, 2: 1, 4: 1, 5: -1, 7: 1, 10: 1, 11: 1, 12: 1}; ok = tot = 0; line = []
    for mm in range(1, 13):
        r = [v[1] / v[0] - 1 for (y, m_), v in mo.items() if m_ == mm and v[1] > 0]
        if not r: continue
        up = 100 * np.mean(np.array(r) > 0); line.append(f"{mm}:{up:.0f}%")
        if mm in his: tot += 1; ok += (up > 50) == (his[mm] == 1)
    say(f"  A10 months that closed up (NQ, {len(mo)} months): " + " ".join(line) + f" | his direction right in {ok} of {tot} months he calls (Jan, May bearish; Feb, Apr, Jul, Oct-Dec bullish)")
    say("")


def st(T, a=2012, b=2026):
    x = [t for t in T if a <= t[0].year <= b]
    if len(x) < 3: return dict(n=len(x), win=np.nan, R=np.nan, bp=np.nan, t=np.nan)
    net = np.array([t[1] - t[2] for t in x]); R = np.array([t[3] - t[4] for t in x]); sd = net.std(ddof=1)
    return dict(n=len(x), win=100 * np.mean(net > 0), R=R.mean(), bp=1e4 * net.mean(), t=net.mean() / sd * np.sqrt(len(net)) if sd > 0 else 0.0)


def line(nm, x): return f"  {nm:30} n {x['n']:5d} | win {x['win']:4.1f}% | avg {x['R']:+.3f}R ({x['bp']:+5.1f} bp) | t {x['t']:+5.2f}"


def block(code, name, fn, cells, D, minn=100):
    S, I, SE, IE, oN, oE = D
    if RECENT: minn = 30 if minn == 50 else 60
    say(f"=== {code}  {name} ===\nCHOICE on {CH[0]}-{CH[1]} (highest t, n >= {minn}):"); res = {}
    for c in cells:
        T = fn(S, I, c, 1.0, other=oE); res[c] = (st(T, *CH), T); say(line(" / ".join(map(str, c)), res[c][0]))
    ok = {k: v for k, v in res.items() if v[0]["n"] >= minn and np.isfinite(v[0]["t"])}
    if not ok: say(f"  no cell with {minn} trades in {CH[0]}-{CH[1]} -> DEAD\n"); return "DEAD", []
    pick = max(ok, key=lambda k: ok[k][0]["t"]); T = res[pick][1]
    say(f"\nCHOSEN: {' / '.join(map(str, pick))}")
    say(line(f"{CH[0]}-{CH[1]} (choice)", st(T, *CH))); say(line(f"{JD[0]}-{JD[1]} (judge)", st(T, *JD))); say(line("2012-26 (all)", st(T)))
    for y in (2020, 2021, 2022, 2023, 2024, 2025, 2026) if RECENT else (2024, 2025, 2026): say(line(str(y), st(T, y, y)))
    for sd, nm in ((1, "longs"), (-1, "shorts")): say(line(nm, st([t for t in T if t[6] == sd])))
    C = fn(S, I, pick, 1.0, control=True, other=oE); say(line("CONTROL (no ICT ingredient)", st(C)))
    hm = lambda m: f"{(m + 18 * 60) // 60 % 24:02d}:{m % 60:02d}"
    chk = [t for t in T if str(t[0].date()) in ("2024-07-29", "2024-07-30", "2024-08-01")]
    say("  his dated trades (29 Jul, 30 Jul, 1 Aug 2024): " + ("; ".join(f"{t[0].date()} {hm(t[5])} {'long' if t[6] == 1 else 'short'} {t[3] - t[4]:+.2f}R" for t in chk) if chk else "no trade from this engine on those days"))
    with open(os.path.join(H, f"ict_trades_{code}.csv"), "w", encoding="utf-8") as fh:
        fh.write("date,fill_time_NY,side,entry,stop,R_after_cost\n")
        for t in T: fh.write(f"{t[0].date()},{hm(t[5])},{'long' if t[6] == 1 else 'short'},{t[7]:.2f},{t[8]:.2f},{t[3] - t[4]:+.3f}\n")

    def make(data="main", cost_mult=1.0, late=0, control=False):
        SS, II, c, oth = (S, I, 1.0, oE) if data == "main" else (SE, IE, 0.5, oN)
        if SS is None: return []
        return [(t[0], t[1], t[2]) for t in fn(SS, II, pick, c * cost_mult, late=late, control=control, other=oth)]
    if RECENT: say("\nRECENT VERDICT (2020-26 only):"); v = recent_battery(f"{code} {'/'.join(map(str, pick))}", make, SE is not None, say); say("")
    else: say("\nBATTERY (the RDM standard):"); v = B.run(f"{code} {'/'.join(map(str, pick))}", make, sister=SE is not None, say=say); say("")
    return v, T


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); I = info(S); SE = IE = None
    try:
        dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); IE = info(SE)
    except Exception as ex: say(f"(ES not available: {type(ex).__name__} - SMT and the sister test are skipped)")
    dfr_zones.SYMBOL = "NQ"
    oN = {s["d"]: s for s in S}; oE = {s["d"]: s for s in SE} if SE else None
    say(f"ICT LAB{' - RECENT MODE (choice 2020-23, judge 2024-26)' if RECENT else ''} - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | cost 1 pt | sources: notes/SOURCES.md\n")
    claims(S, I)
    D = (S, I, SE, IE, oN, oE); V = {}
    V["T"] = block("T", "ICT 2022 MODEL (liquidity run -> MSS + FVG)", s_T, [(m, sm, b) for m in (2, 5) for sm in ("FVGC", "SWP") for b in ("none", "D20", "P3")], D)
    V["C"] = block("C", "CISD MODEL (run -> change in state of delivery)", s_C, [(m, e, k) for m in (2, 5) for e in ("CLS", "RET") for k in (1, 2)], D)
    if oE: V["S"] = block("S", "SMT (NQ vs ES at the morning extreme)", s_S, [(tg, b) for tg in (2, 3) for b in ("none", "D20")], D)
    V["Q"] = block("Q", "QUARTERLY AMDX (fade the Q2 manipulation at the Q3 open)", s_Q, [(lv, tg, f) for lv in ("DAY", "NY90") for tg in ("OPP", "END") for f in ("ALL", "ACC")], D)
    V["W"] = block("W", "WEEKLY PROFILE (Tuesday runs Monday's extreme)", s_W, [(dy, ex, q) for dy in ("TUE", "TUEWED") for ex in ("MON", "FRI") for q in ("Q", "ALL")], D, minn=50)
    V["P"] = block("P", "PM SESSION (lunch stop run)", s_P, [(tg, b) for tg in ("AM", "CLS") for b in ("DAY", "ANY")], D)
    say("=== THE BOOK: every strategy's chosen version together (one unit each) ===")
    allT = [t for k in V for t in V[k][1]]
    if allT: say(line("all strategies", st(allT))); say(line(f"  {CH[0]}-{CH[1]}", st(allT, *CH))); say(line(f"  {JD[0]}-{JD[1]}", st(allT, *JD)))
    say("VERDICTS: " + " | ".join(f"{k} {V[k][0]}" for k in V))
    keep = [k for k in V if V[k][0] in ("CANDIDATE", "LEAD")]
    say("TO THE BOT: " + (", ".join(keep) if keep else "nothing - no strategy cleared the first gate, so there is nothing a bot should trade"))
    open(os.path.join(H, "ict_lab_recent_results.txt" if RECENT else "ict_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
