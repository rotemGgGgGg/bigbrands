"""OTE LAB 2 - the Golden OTE trader decoded from 12 transcripts (notes/RULES.md, every rule with its source line).
v1 (ote_lab.py) result: Golden OTE as I first coded it = DEAD (+0.04R, t 0.04); the PDA step was the ONLY step with an effect
(0.705 without a PDA -0.16R, t -4.4). Everything below was fixed from the transcripts BEFORE any v2 run on real data.

PART A - HIS CLAIMS, TESTED DIRECTLY (no strategy, just counting)
  A1 "News data highs/lows: once one gets swept, 80% of the time the other is the target" (L2183-2184).
     News day = the 8:30 one-minute bar's range >= 3x the median 1-minute range of 8:00-8:29 (a release spike).
     Data high/low = that 8:30 bar's high/low (L2158-2161). First side swept between 8:31 and 11:00 -> is the other side hit
     by 16:55? Placebo: the same count on NON-news days (the 8:30 bar of a quiet morning).
  A2 "Most of my days: the last three daily candles are bearish -> be bearish" (L1801-1802), "60%+ correct" (L1904).
     P(today's candle has the same colour | the last 3 had one colour) vs the base rate. Candle = 18:00 open to 16:59 close.
  A3 "Statistically, 10 A+ setups have never failed in a row in 3 years" (L2470-2475) with a "37% / 30-40% win rate"
     (L345, L2261). Printed for every strategy below: its longest losing run.

PART B - THREE STRATEGIES (each: a small grid chosen on 2012-19 by t, n >= 100; then the full RDM battery)
 S1 NEWS DATA-SWEEP OTE (V9 L2128-2241, the most mechanical thing he teaches)
    day      a news day (as A1). Grid: ALL news days | NFP-like (news day, a Friday, day-of-month <= 7).
    sweep    the first minute after 8:30 (until 11:00) that trades beyond the data high or low; both in one minute -> skip.
             Swept low -> longs only, target = the data HIGH; swept high -> shorts, target = the data LOW (L2180-2181).
    range    after the sweep: a 1-minute leg = the lowest low since the sweep (or since the last failed range) to a confirmed
             1-minute pivot high (2 bars each side). Leg >= 2 % of the 20-day average session range.
    entry    grid: F705 = a limit at the 0.705 | OB = the 0.62/0.705/0.79 that sits in a 1-minute order block formed inside
             the leg (+-1 pt scaled), nearest the 0.705 (L2177, L2208, L2230). Fill = 1 tick through, 8:31-12:00, before a new
             leg high or a break of the leg low. Skip if the target is < 1R away.
    exit     stop 1 tick beyond the leg low (L2180); target = the opposing data extreme; else the 16:55 close.
    day max  2 trades, none after a win ("if this range fails, wait for the inducement and take the second", L2204-2205).
    control  the SAME mechanics on NON-news days (the 8:30 bar of a quiet morning) - is the "data" what matters?
 S2 GOLDEN OTE v2 (the 3-step as he describes it across V1-V12, with the fixes v1 missed)
    bias     the last 3 daily candles one colour -> trade that side only; mixed -> no trade (L1801-1805, L1904).
    range    15-MINUTE swings (2 bars each side): "on the 15 minute, the most comfortable range" (L587, L398, L209).
             Leg >= 15 % of the 20-day average range; valid = the leg's origin swept the previous pivot, yesterday's
             high/low, or the Asia extreme (L160-161, L1348-1349). Unchanged from v1.
    PDA      FVGs on 5 / 15 / 60 min that are UNTOUCHED since they formed; order blocks on 15 / 60 min even if touched
             ("order blocks don't cheat", L201-205; "FVGs once filled, do not re-enter", L202). Formed any time in the
             session up to the leg's confirmation. The 0.62/0.705/0.79 inside one (+-1 pt scaled), nearest the 0.705.
    time     grid: NYAM = fills 9:30-12:00 only ("high leverage: trade after 9:30", L594, L621) | GOOD = Asia 19:00-23:00
             (not the open, L1711) + London 03:00-05:00 + NY 9:30-12:00; never after NY PM (L1754-1762).
    stop     grid: LOW = 1 tick beyond the leg origin | FIX = 5 % of the 20-day range from the entry (his "20-point stop",
             L213, L402, L1422, at a ~400-pt 2026 range).
    target   grid: 4R ("fixed 4R", L414, L1232) | H = the leg's end (internal high).
    day max  3 trades, none after a win (L269, L375).
    control  the same legs at the 0.705 when NO PDA is aligned (v1's T4, kept).
 S3 NY-OPEN DRAW (V5 L567-614, V9 L2328-2341: overnight sweeps one side, NY runs to the other)
    setup    at 9:30: the overnight (18:00-9:29) LOW went below yesterday's low and the overnight HIGH is still >= 10 % of
             the 20-day range above the 9:29 close -> longs; mirror for shorts; both or neither -> no trade.
    range    5-minute legs after 9:30 (2 bars each side) whose origin stays above the overnight low ("protected low", L575).
    entry    grid: F705 | PDA (the S2 zones). Fill 9:30-12:00.  stop: 1 tick beyond the leg origin.
    target   the overnight high ("the full draw = the Asia/London highs", L572-573, L608). Skip if < 1R away.
    day max  2 trades, none after a win.   control: the same entries on days WITHOUT the overnight sweep.
 COMBINED  every strategy's daily net added (one unit each) - printed for the record whatever the verdicts.

Costs 1 pt NQ / 0.5 pt ES per round trip. Sister = ES. Late = the next minute's open. Not testable here (no history):
GEX walls / gamma flip (V10-V12), SMT with judgement, "devil's mark" as a draw, the discretionary "A+" filter.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python ote\\ote_lab2.py      (~20-60 min) -> ote\\ote_lab2_results.txt + ote\\ote2_trades_S1.csv / _S2 / _S3
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "loop"))
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
M830, M800, M1100, M1200, M930, END = J(8, 30), J(8, 0), J(11, 0), J(12, 0), J(9, 30), J(16, 55)
LDN, NYS = J(3, 0), J(8, 0)
TICK = 0.25
FIBS = (0.62, 0.705, 0.79)
WIN = {"NYAM": [(M930, M1200)], "GOOD": [(J(19, 0), J(23, 0)), (J(3, 0), J(5, 0)), (M930, M1200)]}


def tag(m): return "Asia" if m < LDN else "London" if m < NYS else "NY"


def bars(s, m):
    n = 1380 // m; o = s["o"][: n * m].reshape(n, m)[:, 0]; c = s["c"][: n * m].reshape(n, m)[:, -1]
    return o, s["h"][: n * m].reshape(n, m).max(1), s["l"][: n * m].reshape(n, m).min(1), c


def fvgs(s, m, side):
    o, h, l, c = bars(s, m); out = []
    for i in range(2, len(o)):
        if side == 1 and l[i] > h[i - 2]: out.append((float(h[i - 2]), float(l[i]), (i + 1) * m))
        if side == -1 and h[i] < l[i - 2]: out.append((float(h[i]), float(l[i - 2]), (i + 1) * m))
    return out


def obs(s, m, side):
    o, h, l, c = bars(s, m); out = []
    for i in range(1, len(o)):
        j = i - 1
        if side == 1 and c[j] < o[j] and c[i] > h[j]: out.append((float(l[j]), float(h[j]), (i + 1) * m))
        if side == -1 and c[j] > o[j] and c[i] < l[j]: out.append((float(l[j]), float(h[j]), (i + 1) * m))
    return out


# ---------------------------------------------------------------- per-session facts (no look-ahead: all from before the day)
def day_info(S):
    info = []
    for i, s in enumerate(S):
        if i < 21: info.append(None); continue
        rng = float(np.mean([S[j]["h"].max() - S[j]["l"].min() for j in range(i - 20, i)]))
        cols = [np.sign(float(S[j]["c"][-1]) - float(S[j]["o"][0])) for j in range(i - 3, i)]
        b3 = int(cols[0]) if cols[0] != 0 and all(x == cols[0] for x in cols) else 0
        p = S[i - 1]
        r830 = float(s["h"][M830] - s["l"][M830]); base = float(np.median(s["h"][M800:M830] - s["l"][M800:M830]))
        news = r830 >= 3 * max(base, TICK)
        nfp = news and s["d"].weekday() == 4 and s["d"].day <= 7
        info.append(dict(rng=rng, b3=b3, ph=float(p["h"].max()), pl=float(p["l"].min()), news=news, nfp=nfp))
    return info


def zones_all(s, side):
    """S2 PDAs: FVG 5/15/60 (must stay untouched) and OB 15/60 (touch allowed)"""
    Z = [(lo, hi, t0, "F") for m in (5, 15, 60) for lo, hi, t0 in fvgs(s, m, side)]
    Z += [(lo, hi, t0, "O") for m in (15, 60) for lo, hi, t0 in obs(s, m, side)]
    return Z


def aligned(s, side, Z, lev, conf, tol, t_min=0):
    out = []
    for f, px in lev.items():
        for lo, hi, t0, kind in Z:
            if t0 > conf or t0 < t_min: continue
            if not (lo - tol <= px <= hi + tol): continue
            if kind == "F":
                seg = s["l"][t0:conf] if side == 1 else s["h"][t0:conf]
                if len(seg) and ((seg.min() <= hi) if side == 1 else (seg.max() >= lo)): continue
            out.append(f); break
    return out


def swing_legs(s, m, K, side, a0, a1, minleg):
    """confirmed legs on m-minute bars: origin pivot -> next opposite pivot, no deeper point between; minutes a0..a1"""
    o, h, l, c = bars(s, m); n = len(o)
    pl = [i for i in range(K, n - K) if l[i] == l[i - K:i + K + 1].min()]
    ph = [i for i in range(K, n - K) if h[i] == h[i - K:i + K + 1].max()]
    A, Bp = (pl, ph) if side == 1 else (ph, pl); out = []
    for k, a in enumerate(A):
        nxt = [b for b in Bp if b > a]
        if not nxt: continue
        b = nxt[0]
        if side == 1 and l[a:b + 1].min() < l[a]: continue
        if side == -1 and h[a:b + 1].max() > h[a]: continue
        Lp, Hp = (float(l[a]), float(h[b])) if side == 1 else (float(h[a]), float(l[b]))
        conf = (b + K + 1) * m
        if abs(Hp - Lp) < minleg or conf < a0 or conf >= a1: continue
        prev = (float(l[A[k - 1]]) if side == 1 else float(h[A[k - 1]])) if k else None
        out.append(dict(L=Lp, H=Hp, iL=a * m, iH=b * m, conf=conf, prev=prev))
    return out


def trade(s, side, px, stop, target, conf, L, Hh, wins, late, cost, e_end=END):
    """limit at px from conf; dead on a new leg extreme beyond Hh or a break of L; fill must be inside wins.
    -> (fill minute, entry, exit minute, result in points) or None"""
    fill = None
    for m in range(conf, min(e_end, END)):
        if (s["h"][m] > Hh) if side == 1 else (s["l"][m] < Hh): return None
        if (s["l"][m] < L) if side == 1 else (s["h"][m] > L): return None
        if (s["l"][m] <= px - TICK) if side == 1 else (s["h"][m] >= px + TICK):
            if not any(a <= m < b for a, b in wins): return None
            fill = m; break
    if fill is None: return None
    e = px
    if late:
        if fill + 1 >= END: return None
        e = float(s["o"][fill + 1]); fill += 1
        if (e <= stop) if side == 1 else (e >= stop): return None
    for m in range(fill, END):
        if (s["l"][m] <= stop) if side == 1 else (s["h"][m] >= stop): return fill, e, m, (stop - e) * side
        if m > fill and ((s["h"][m] >= target) if side == 1 else (s["l"][m] <= target)): return fill, e, m, (target - e) * side
    return fill, e, END, (float(s["c"][END]) - e) * side


def rec(s, side, f, e, stop, target, fill, res, cost, extra=""):
    risk = abs(e - stop)
    return (s["d"], res / e, cost / e, res / risk, tag(fill), cost / risk, fill, side, f, e, stop, target, extra)


# ---------------------------------------------------------------- S1 news data-sweep
def s1(S, I, cell, cost, late=0, control=False):
    days, entry = cell; T = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        isnews = x["nfp"] if days == "NFP" else x["news"]
        if (not isnews) if not control else x["news"]: continue
        DH, DL = float(s["h"][M830]), float(s["l"][M830]); sw = None
        for m in range(M830 + 1, M1100):
            up, dn = s["h"][m] > DH, s["l"][m] < DL
            if up and dn: break
            if up or dn: sw, side = m, (-1 if up else 1); break
        if sw is None: continue
        target = DH if side == 1 else DL
        h, l = s["h"], s["l"]; Kp = 2; n_t, won, start, busy = 0, False, sw, sw
        for piv in range(sw + Kp, M1200 - Kp):
            if n_t >= 2 or won: break
            if piv - Kp < start: continue
            hp = h[piv] if side == 1 else -l[piv]; win = h[piv - Kp:piv + Kp + 1] if side == 1 else -l[piv - Kp:piv + Kp + 1]
            if hp < win.max(): continue
            seg = l[start:piv + 1] if side == 1 else h[start:piv + 1]
            iL = start + int(np.argmin(seg) if side == 1 else np.argmax(seg)); Lp = float(seg.min() if side == 1 else seg.max())
            if iL >= piv: continue
            Hp = float(h[piv] if side == 1 else l[piv]); conf = piv + Kp + 1
            if abs(Hp - Lp) < 0.02 * x["rng"] or conf <= busy: continue
            if (Hp >= target) if side == 1 else (Hp <= target): break                 # the draw got taken: day done
            lev = {f: Hp - side * f * abs(Hp - Lp) for f in FIBS}
            if entry == "F705": f = 0.705
            else:
                Z = [(lo, hi, t0, "O") for lo, hi, t0 in obs(s, 1, side) if iL <= t0 <= piv + 1]
                al = aligned(s, side, Z, lev, conf, max(TICK, 0.0025 * x["rng"]))
                if not al: continue
                f = min(al, key=lambda v: abs(v - 0.705))
            px, stop = lev[f], Lp - side * TICK
            if abs(target - px) < abs(px - stop) or abs(px - stop) < 0.0005 * px: continue
            r = trade(s, side, px, stop, target, conf, Lp, Hp, [(M830 + 1, M1200)], late, cost, M1200)
            if r is None: continue
            fill, e, xm, res = r
            T.append(rec(s, side, f, e, stop, target, fill, res, cost, "NFP" if x["nfp"] else "news"))
            n_t += 1; won = res > 0; busy = xm; start = xm
    return T


# ---------------------------------------------------------------- S2 golden v2
CACHE = {}
def s2_pre(S, I, key):
    if key in CACHE: return CACHE[key]
    P = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None or x["b3"] == 0: P.append(None); continue
        side = x["b3"]; asia = (float(s["l"][:LDN].min()), float(s["h"][:LDN].max()))
        lg = swing_legs(s, 15, 2, side, 0, END, 0.15 * x["rng"])
        P.append((side, lg, zones_all(s, side), asia))
    CACHE[key] = P; return P


def s2(S, I, cell, cost, late=0, control=False, key="NQ", use_bias=True, nopda=False):
    wname, stopm, tgt = cell; T = []; P = s2_pre(S, I, key) if use_bias else None
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        if use_bias:
            if P[i] is None: continue
            sides = [P[i]]
        else:
            asia = (float(s["l"][:LDN].min()), float(s["h"][:LDN].max()))
            sides = [(sd, swing_legs(s, 15, 2, sd, 0, END, 0.15 * x["rng"]), zones_all(s, sd), asia) for sd in (1, -1)]
        cand = sorted([(g["conf"], side, g, Z, asia) for side, lg, Z, asia in sides for g in lg], key=lambda c: c[0])
        n_t, won, busy = 0, False, -1
        for conf, side, g, Z, asia in cand:
            if n_t >= 3 or won or conf <= busy: continue
            Lp, Hp = g["L"], g["H"]
            sweep = [v for v in (g["prev"], x["pl"] if side == 1 else x["ph"], (asia[0] if side == 1 else asia[1]) if g["iL"] >= LDN else None) if v is not None]
            if not any((Lp < v) if side == 1 else (Lp > v) for v in sweep): continue
            lev = {f: Hp - side * f * abs(Hp - Lp) for f in FIBS}
            al = aligned(s, side, Z, lev, conf, max(TICK, 0.0025 * x["rng"]))
            if nopda: f = 0.705
            elif control:
                if al: continue
                f = 0.705
            else:
                if not al: continue
                f = min(al, key=lambda v: abs(v - 0.705))
            px = lev[f]
            stop = Lp - side * TICK if stopm == "LOW" else px - side * 0.05 * x["rng"]
            risk = abs(px - stop)
            if risk < 0.0005 * px: continue
            target = px + side * 4 * risk if tgt == "4R" else Hp
            if (target - px) * side <= 0: continue
            r = trade(s, side, px, stop, target, conf, Lp, Hp, WIN[wname], late, cost)
            if r is None: continue
            fill, e, xm, res = r
            T.append(rec(s, side, f, e, stop, target, fill, res, cost)); n_t += 1; won = res > 0; busy = xm
    return T


# ---------------------------------------------------------------- S3 NY-open draw
def s3(S, I, cell, cost, late=0, control=False, key="NQ"):
    entry = cell[0]; T = []
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        onl, onh, p929 = float(s["l"][:M930].min()), float(s["h"][:M930].max()), float(s["c"][M930 - 1])
        lo_sw, hi_sw = onl < x["pl"], onh > x["ph"]
        room_up, room_dn = onh - p929 >= 0.10 * x["rng"], p929 - onl >= 0.10 * x["rng"]
        if not control:
            if lo_sw == hi_sw: continue
            side = 1 if lo_sw else -1
            if not (room_up if side == 1 else room_dn): continue
        else:                                           # placebo: no overnight sweep at all, same draw logic
            if lo_sw or hi_sw: continue
            if room_up == room_dn: continue
            side = 1 if room_up else -1
        target = onh if side == 1 else onl; prot = onl if side == 1 else onh
        lg = swing_legs(s, 5, 2, side, M930, M1200, 0.05 * x["rng"])
        Z = zones_all(s, side) if entry == "PDA" else None
        n_t, won, busy = 0, False, -1
        for g in lg:
            if n_t >= 2 or won or g["conf"] <= busy: continue
            Lp, Hp = g["L"], g["H"]
            if (Lp <= prot) if side == 1 else (Lp >= prot): continue
            if (Hp >= target) if side == 1 else (Hp <= target): break
            lev = {f: Hp - side * f * abs(Hp - Lp) for f in FIBS}
            if entry == "F705": f = 0.705
            else:
                al = aligned(s, side, Z, lev, g["conf"], max(TICK, 0.0025 * x["rng"]))
                if not al: continue
                f = min(al, key=lambda v: abs(v - 0.705))
            px, stop = lev[f], Lp - side * TICK
            if abs(target - px) < abs(px - stop) or abs(px - stop) < 0.0005 * px: continue
            r = trade(s, side, px, stop, target, g["conf"], Lp, Hp, [(M930, M1200)], late, cost)
            if r is None: continue
            fill, e, xm, res = r
            T.append(rec(s, side, f, e, stop, target, fill, res, cost)); n_t += 1; won = res > 0; busy = xm
    return T


# ---------------------------------------------------------------- reporting
def st(T, a=2012, b=2026):
    x = [t for t in T if a <= t[0].year <= b]
    if len(x) < 2: return dict(n=len(x), win=np.nan, R=np.nan, bp=np.nan, t=np.nan, Ry=np.nan)
    net = np.array([t[1] - t[2] for t in x]); Rn = np.array([t[3] - t[5] for t in x])
    return dict(n=len(x), win=100 * np.mean(net > 0), R=Rn.mean(), bp=1e4 * net.mean(),
                t=net.mean() / net.std(ddof=1) * np.sqrt(len(net)) if net.std() > 0 else 0.0, Ry=Rn.sum() / max(1, b - a + 1))


def line(nm, x): return f"  {nm:30} n {x['n']:5d} | win {x['win']:4.1f}% | avg {x['R']:+.3f}R ({x['bp']:+5.1f} bp) | {x['Ry']:+6.1f} R/yr | t {x['t']:+5.2f}"


def runs(T):
    best = cur = 0
    for t in sorted(T, key=lambda t: (t[0], t[6])):
        cur = cur + 1 if t[1] - t[2] <= 0 else 0; best = max(best, cur)
    return best


def claims(S, I):
    say("=== PART A - HIS CLAIMS, COUNTED ===")
    for nm, want in (("news days", True), ("placebo: quiet 8:30 days", False)):
        n = hit = 0
        for i, s in enumerate(S):
            x = I[i]
            if x is None or x["news"] != want: continue
            DH, DL = float(s["h"][M830]), float(s["l"][M830])
            for m in range(M830 + 1, M1100):
                up, dn = s["h"][m] > DH, s["l"][m] < DL
                if up and dn: break
                if up or dn:
                    n += 1
                    hit += int((s["l"][m + 1:END + 1].min() < DL) if up else (s["h"][m + 1:END + 1].max() > DH)); break
        say(f"  A1 {nm:26} first side swept {n:5d} days | other side also hit by 16:55: {100 * hit / max(n, 1):5.1f}%   (his claim: 80%)")
    up = [np.sign(float(s["c"][-1]) - float(s["o"][0])) for s in S]
    base = np.mean([u > 0 for u in up]); same = [up[i] == I[i]["b3"] for i in range(len(S)) if I[i] is not None and I[i]["b3"] != 0]
    say(f"  A2 last-3-candles rule: {len(same)} days with 3 same-colour candles | today same colour {100 * np.mean(same):.1f}% "
        f"(base rate up-days {100 * base:.1f}%; his claim 60%+)")
    for sd, nm in ((1, "after 3 green"), (-1, "after 3 red")):
        z = [up[i] == sd for i in range(len(S)) if I[i] is not None and I[i]["b3"] == sd]
        say(f"     {nm:14} n {len(z):4d} | next day same colour {100 * np.mean(z) if z else float('nan'):.1f}%")
    say("")


def block(name, fn, cells, S, I, SE, IE, key):
    say(f"=== {name} ===")
    say("CHOICE on 2012-19 (highest t, n >= 100):")
    res = {}
    for c in cells:
        T = fn(S, I, c, 1.0, key=key) if fn is not s1 else fn(S, I, c, 1.0); res[c] = (st(T, 2012, 2019), T)
        say(line(" / ".join(c), res[c][0]))
    ok = {k: v for k, v in res.items() if v[0]["n"] >= 100 and np.isfinite(v[0]["t"])}
    if not ok: say("  no cell with 100 trades in 2012-19 -> DEAD\n"); return None, [], None
    pick = max(ok, key=lambda k: ok[k][0]["t"]); T = res[pick][1]
    say(f"\nCHOSEN: {' / '.join(pick)}")
    say(line("2012-19 (choice)", st(T, 2012, 2019))); say(line("2020-26 (judge)", st(T, 2020, 2026))); say(line("2012-26", st(T)))
    for y in (2024, 2025, 2026): say(line(f"{y}", st(T, y, y)))
    for tg in ("Asia", "London", "NY"):
        z = [t for t in T if t[4] == tg]
        if z: say(line(f"session {tg}", st(z)))
    for sd, nm in ((1, "longs"), (-1, "shorts")): say(line(nm, st([t for t in T if t[7] == sd])))
    for f in FIBS:
        z = [t for t in T if t[8] == f]
        if z: say(line(f"entered at the {f}", st(z)))
    say(f"  longest losing run: {runs(T)} trades in a row   (his claim: never 10 A+ in a row)")
    with open(os.path.join(H, f"ote2_trades_{name.split()[0]}.csv"), "w", encoding="utf-8") as fh:
        hm = lambda m: f"{(m + 18 * 60) // 60 % 24:02d}:{m % 60:02d}"
        fh.write("session_date,fill_time_NY,side,fib,entry,stop,target,R_after_cost,session,note\n")
        for t in T: fh.write(f"{t[0].date()},{hm(t[6])},{'long' if t[7] == 1 else 'short'},{t[8]},{t[9]:.2f},{t[10]:.2f},{t[11]:.2f},{t[3] - t[5]:+.3f},{t[4]},{t[12]}\n")

    def make(data="main", cost_mult=1.0, late=0, control=False):
        SS, II, c, k = (S, I, 1.0, key) if data == "main" else (SE, IE, 0.5, key + "ES")
        if SS is None: return []
        T_ = fn(SS, II, pick, c * cost_mult, late=late, control=control) if fn is s1 else fn(SS, II, pick, c * cost_mult, late=late, control=control, key=k)
        return [(t[0], t[1], t[2]) for t in T_]
    say("\nBATTERY (the RDM standard):")
    v = B.run(f"{name} {'/'.join(pick)}", make, sister=SE is not None, say=say); say("")
    return v, T, pick


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); I = day_info(S)
    dfr_zones.SYMBOL = "ES"
    try: SE = dfr_zones.load(); IE = day_info(SE)
    except Exception as ex: SE, IE = None, None; say(f"(ES not available: {type(ex).__name__})")
    dfr_zones.SYMBOL = "NQ"
    say(f"OTE LAB 2 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | decoded from 12 transcripts (notes/RULES.md) | cost 1 pt\n")
    claims(S, I)
    V = {}
    V["S1"] = block("S1 NEWS DATA-SWEEP OTE", s1, [(d, e) for d in ("ALL", "NFP") for e in ("F705", "OB")], S, I, SE, IE, "NQ")
    v2 = block("S2 GOLDEN OTE v2", s2, [(w, sm, tg) for w in ("NYAM", "GOOD") for sm in ("LOW", "FIX") for tg in ("4R", "H")], S, I, SE, IE, "NQ")
    V["S2"] = v2
    if v2[2] is not None:
        pick = v2[2]
        say("S2 ablations on the chosen cell (what each step adds):")
        say(line("chosen", st(v2[1])))
        say(line("without the bias (both sides)", st(s2(S, I, pick, 1.0, use_bias=False))))
        say(line("without the PDA (0.705 always)", st(s2(S, I, pick, 1.0, nopda=True))))
        say("")
    V["S3"] = block("S3 NY-OPEN DRAW", s3, [("F705",), ("PDA",)], S, I, SE, IE, "NQ")
    say("=== COMBINED (every strategy above, one unit each, by day) ===")
    allT = [t for k in V for t in (V[k][1] or [])]
    if allT:
        say(line("all three together", st(allT))); say(line("  2012-19", st(allT, 2012, 2019))); say(line("  2020-26", st(allT, 2020, 2026)))
    say("VERDICTS: " + " | ".join(f"{k} {V[k][0] or 'DEAD'}" for k in V))
    open(os.path.join(H, "ote_lab2_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
