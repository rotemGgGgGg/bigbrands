"""Building blocks: an idea (a dict from ideas.json) -> its variants (every list in it is a grid) -> trades.
ENTRY  time_dir   at the close of minute t1: side = sign(close t1 - open t0); dir "with" or "against"; enter at the next open
       vwap_band  MANY trades a day: the session VWAP from t_from with its running volume-weighted std (sigma); a close
                  more than k sigma from VWAP -> mode "fade" (back toward VWAP) or "break" (with it); stop = stop_k sigma;
                  target "vwap" (the VWAP at entry) or target_R; out after hold minutes at most; re-arms only once price is
                  back within 0.5 sigma of VWAP and the hold is over (signal-based, so the random-side null stays fair)
       lvl        a trader's level (IBH IBL ONH ONL PDH PDL), its FIRST touch from t_from (IBH/IBL only after 10:30):
                  mode "break" = a stop order 1 tick beyond, filled 1 tick worse; "fade" = a limit AT the level.
                  Stop and target = stop_k / target_k x yesterday's RTH range (zone_map found these levels break MORE
                  than the prices next to them - the stop-run idea)
       orb        range of the minutes t0 .. t1-1; the first close beyond it before "until": dir "break" (with it) or "fade"
FILTER prev_rth   "agree" / "disagree": the side against yesterday's RTH candle (09:30 open -> 15:59 close)
       weekdays   list of 0-4 (Mon = 0)
EXIT   stop_pts   stop in points (or stop_range: the far side of the ORB range, orb only)
       target_R   target in multiples of the stop (0 = none)
       flat       time everything is closed ("15:55")
       min_stop   skip a trade whose stop is smaller than this many points
A trade is simulated BOTH ways (long and short) so the null (a random side for the same trade) costs nothing extra.
Stop and target in the same minute -> the stop (pessimistic). The target is never filled in the entry minute."""
import itertools, numpy as np
from data import MK, hm


def variants(idea):
    keys, vals = [], []
    for sec in ("entry", "filter", "exit"):
        for k, v in idea.get(sec, {}).items():
            if isinstance(v, list) and k != "weekdays": keys.append((sec, k)); vals.append(v)
    out = []
    for combo in itertools.product(*vals) if vals else [()]:
        v = {sec: dict(idea.get(sec, {})) for sec in ("entry", "filter", "exit")}
        for (sec, k), x in zip(keys, combo): v[sec][k] = x
        v["name"] = idea["name"] + "".join(f" {k}={x}" for (_, k), x in zip(keys, combo))
        v["grid"] = {f"{s}.{k}": x for (s, k), x in zip(keys, combo)}
        v["market"] = idea.get("market", "NQ"); out.append(v)
    return out, {f"{s}.{k}": vs for (s, k), vs in zip(keys, vals)}


REC, PEND = None, []          # stage 4: set REC = [] and trades() also records each trade's orders (for the tick replay)
def _take():
    if REC is not None: REC.append(tuple(PEND[-2:])); PEND.clear()


def path(s, a, end, side, e, stp, tgt):
    """points won (side-adjusted) from entry minute a to end."""
    if REC is not None: PEND.append(dict(d=s["d"], a=a, end=end, side=side, e=e, stp=stp, tgt=tgt))
    hh, ll = s["h"][a:end], s["l"][a:end]
    hs = (ll <= stp) if side == 1 else (hh >= stp)
    i_s = int(np.argmax(hs)) if hs.any() else 10 ** 9
    if tgt is not None:
        ht = (hh >= tgt) if side == 1 else (ll <= tgt); ht[0] = False
        i_t = int(np.argmax(ht)) if ht.any() else 10 ** 9
    else: i_t = 10 ** 9
    if i_s == i_t == 10 ** 9: return (s["c"][end - 1] - e) * side
    return (stp - e) * side if i_s <= i_t else (tgt - e) * side


QLV = {"5.625m": 5.625, "22.5m": 22.5, "90m": 90.0, "Daily": 360.0}
def q_at(x, dq): return int(x // dq) % 4 + 1                   # quarter of session minute x (18:00 = 0), like the indicator
def pi(q): return (q + 1) % 4 + 1                              # q + 2 (mod 4): 1->3, 2->4, 3->1, 4->2


def fvg_entry(s, E, X, tk):
    """QT FVG (the user's indicator): 3-bar gaps on tf-minute bars; each gap carries the quarter it was made in (level dq);
    it is ON while the live quarter is q or pi(q). Unfilled only: a close through its far side kills it.
    Entry = limit at the gap's near / mid / far edge, the first touch inside [t_from, t_to) of a gap that qt allows.
    -> (entry minute, price, stop distance, side) or None"""
    tf = int(E.get("tf", 5)); lvl = E.get("level", "auto")
    dq = QLV[lvl] if lvl != "auto" else (5.625 if tf <= 1 else 22.5 if tf <= 5 else 90.0 if tf <= 15 else 360.0)
    a0, a1 = hm(E.get("t_from", "09:30")), hm(E.get("t_to", "11:30")); want = E.get("qt", "on"); sides = E.get("side", "both")
    nb = a1 // tf; o = s["o"]; h = s["h"].reshape(-1)[: nb * tf].reshape(nb, tf).max(1); l = s["l"][: nb * tf].reshape(nb, tf).min(1)
    gaps = []                                                   # [ready minute, top, bottom, side, quarter, alive]
    for b in range(2, nb):
        if l[b] > h[b - 2] and (l[b] - h[b - 2]) >= E.get("min_gap", 0) * s.get("k", 1.0): gaps.append([(b + 1) * tf, l[b], h[b - 2], 1, q_at(b * tf, dq), True])
        if h[b] < l[b - 2] and (l[b - 2] - h[b]) >= E.get("min_gap", 0) * s.get("k", 1.0): gaps.append([(b + 1) * tf, l[b - 2], h[b], -1, q_at(b * tf, dq), True])
    if not gaps: return None
    for m in range(max(a0, tf * 3), a1):
        ql = q_at(m, dq)
        for g in gaps:
            rdy, top, bot, sd, q, alive = g
            if not alive or m < rdy: continue
            if (s["c"][m - 1] < bot) if sd == 1 else (s["c"][m - 1] > top): g[5] = False; continue   # inverted -> gone
            if sides != "both" and (sides == "long") != (sd == 1): continue
            on = q == ql or q == pi(ql)
            if want != "all" and (want == "on") != on: continue
            edge = E.get("edge", "near")
            lvlp = (top if sd == 1 else bot) if edge == "near" else (bot if sd == 1 else top) if edge == "far" else (top + bot) / 2
            if (s["l"][m] <= lvlp) if sd == 1 else (s["h"][m] >= lvlp):
                far = bot if sd == 1 else top; buf = max(tk, X.get("stop_buf", 0.25) * (top - bot))
                sp = far - sd * buf; dist = (lvlp - sp) * sd
                g[5] = False
                return (m, lvlp, dist, sd)
    return None


def avp_entry(s, E, X, tk):
    """AVP zones (data.py): the first touch inside [t_from, t_to) that the filters allow.
    zone   "blue" / "L1" / "L2" / "L3" / "any"       mode  "fade" (bounce) or "break" (through)
    q      the quarter the touch happens in (level: 22.5m / 90m / Daily), "any" or 1-4 - the time question
    speed  "any" / "fast" / "slow": the move of the 15 minutes before the touch vs speed_k x S (S = the ladder step)
    touch  "first" / "second": the first or the second touch of that zone today
    confirm "none" = a limit at the zone's near edge | "fvg" = after the touch, the first fvg_tf-minute gap in the trade's
           direction within 30 minutes, a limit at its near edge
    Stop = beyond the zone's far edge by stop_buf x the zone's height (break: back at the near edge). -> (m, price, dist, side)"""
    if "avp" not in s: return None
    a0, a1 = hm(E.get("t_from", "09:30")), hm(E.get("t_to", "12:00")); want = E.get("zone", "any"); Sx = s["avpS"]
    dq = QLV[E.get("level", "90m")]; qf = E.get("q", "any"); spd = E.get("speed", "any"); nth = 1 if E.get("touch", "first") == "first" else 2
    Z = [(k, lo, hi) for k, (lo, hi) in s["avp"].items() if want == "any" or k.startswith(want)]
    seen = {k: 0 for k, _, _ in Z}; h, l, c, o = s["h"], s["l"], s["c"], s["o"]
    for m in range(max(a0, 16), a1):
        for k, lo, hi in Z:
            above, below = c[m - 1] > hi, c[m - 1] < lo
            if not ((above and l[m] <= hi) or (below and h[m] >= lo)): continue
            seen[k] += 1
            if seen[k] != nth: continue
            if qf != "any" and q_at(m, dq) != int(qf): continue
            mv = abs(c[m - 1] - c[m - 16])
            if spd == "fast" and mv < E.get("speed_k", 1.0) * Sx: continue
            if spd == "slow" and mv >= E.get("speed_k", 1.0) * Sx: continue
            approach = -1 if above else 1                                   # price coming down into the zone -> -1
            hgt = hi - lo; buf = max(tk, X.get("stop_buf", 0.5) * hgt)
            if E.get("mode", "fade") == "fade":
                sd = -approach; near = hi if above else lo; far = lo if above else hi
                if E.get("confirm", "none") == "none":
                    sp = far - sd * buf; return (m, near, (near - sp) * sd, sd)
                tf = int(E.get("fvg_tf", 1))                                # wait for a gap in the trade's direction
                for b in range(m + tf * 2, min(m + 30, a1 + 30), tf):
                    if b + tf > len(h): break
                    h3, l3 = h[b:b + tf].max(), l[b:b + tf].min(); h1, l1 = h[b - 2 * tf:b - tf].max(), l[b - 2 * tf:b - tf].min()
                    if (l3 > h1) if sd == 1 else (h3 < l1):
                        lvl = l3 if sd == 1 else h3; ext = l[m:b + tf].min() if sd == 1 else h[m:b + tf].max()
                        sp = ext - sd * buf
                        for u in range(b + tf, min(b + tf + 30, len(h))):
                            if (l[u] <= sp) if sd == 1 else (h[u] >= sp): return None
                            if (l[u] <= lvl) if sd == 1 else (h[u] >= lvl): return (u, lvl, (lvl - sp) * sd, sd)
                        return None
                return None
            sd = approach; far = lo if above else hi                       # break: through the far edge, on a close
            for u in range(m, min(m + 30, a1 + 30)):
                if (c[u] < far) if sd == -1 else (c[u] > far):
                    e = o[u + 1]; sp = (hi if above else lo) + (-sd) * buf * 0
                    sp = (hi + buf) if sd == -1 else (lo - buf); return (u + 1, e, (e - sp) * sd, sd)
            return None
    return None


def vwap_trades(s, E, X, flat, late=0):
    a0, a1 = hm(E.get("t_from", "09:30")), hm(E.get("t_to", "15:30")); k = float(E.get("k", 2.0)); mode = E.get("mode", "fade")
    hold = int(X.get("hold", 30)); sk = float(X.get("stop_k", 1.0)); tgt_mode = X.get("target", "vwap"); out = []
    tp = (s["h"] + s["l"] + s["c"]) / 3; vv = s["v"] if s["v"][a0:a1].sum() > 0 else np.ones_like(tp)
    cw = np.cumsum((tp * vv)[a0:a1]); cv = np.cumsum(vv[a0:a1]); cw2 = np.cumsum((tp * tp * vv)[a0:a1])
    armed, busy = True, -1
    for j in range(15, a1 - a0 - 1):
        m = a0 + j
        if cv[j] <= 0: continue
        vw = cw[j] / cv[j]; sg = np.sqrt(max(cw2[j] / cv[j] - vw * vw, 0.0))
        if sg <= 0: continue
        dev = (s["c"][m] - vw) / sg
        if not armed:
            if m >= busy and abs(dev) < 0.5: armed = True
            continue
        if abs(dev) < k: continue
        side = int(-np.sign(dev)) if mode == "fade" else int(np.sign(dev))
        a = m + 1 + late
        if a >= flat: break
        e = s["o"][a]; dist = sk * sg; end = min(flat, a + hold); res = []
        for sd in (1, -1):
            sp = e - sd * dist
            if tgt_mode == "vwap": tg = vw if (vw - e) * sd > 0 else None
            else: tg = e + sd * float(tgt_mode) * dist
            res.append(path(s, a, end, sd, e, sp, tg))
        out.append((s["d"], side, res[0], res[1])); _take(); armed, busy = False, a + hold
    return out


def lvl_entry(s, y, E, X, tk):
    T0, IB1 = hm("09:30"), hm("10:30"); t_to = hm(E.get("t_to", "15:30")); name = E["level"]
    yh, yl = y["h"][T0:hm("16:00")].max(), y["l"][T0:hm("16:00")].min(); rg = yh - yl
    L = dict(PDH=yh, PDL=yl, ONH=s["h"][:T0].max(), ONL=s["l"][:T0].min(), IBH=s["h"][T0:IB1].max(), IBL=s["l"][T0:IB1].min())
    lvl = L[name]; a0 = max(hm(E.get("t_from", "09:31")), IB1 if name in ("IBH", "IBL") else T0 + 1)
    for m in range(a0, t_to):
        if s["l"][m] <= lvl <= s["h"][m]:
            prev = s["c"][m - 1]
            if prev == lvl: return None
            come = 1 if prev < lvl else -1                         # +1 = price came from below
            if E.get("mode", "break") == "break": side = come; e = lvl + side * 2 * tk
            else: side = -come; e = lvl
            return m, e, float(X.get("stop_k", 0.05)) * rg, side, float(X.get("target_k", 0.05)) * rg
    return None


def trades(S, v, late=0):
    """-> list of (day, side, pts if long, pts if short) for variant v."""
    E, F, X = v["entry"], v.get("filter", {}), v["exit"]
    flat = hm(X.get("flat", "15:55")); out = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if F.get("weekdays") and s["d"].weekday() not in F["weekdays"]: continue
        side = 0; a = None; rng = None; PEND.clear()
        if E["type"] == "vwap_band": out.extend(vwap_trades(s, E, X, flat, late)); continue
        if E["type"] == "lvl":
            r = lvl_entry(s, y, E, X, MK[v["market"]]["tick"])
            if r is None: continue
            m, e, dist, side, tdist = r
            if late: m += late; e = s["o"][m]
            if m >= flat or dist <= 0: continue
            res = [path(s, m, flat, sd, e, e - sd * dist, e + sd * tdist) for sd in (1, -1)]
            out.append((s["d"], side, res[0], res[1])); _take(); continue
        if E["type"] == "time_dir":
            t0, t1 = hm(E["t0"]), hm(E["t1"]); mv = s["c"][t1] - s["o"][t0]
            side = int(np.sign(mv)) * (1 if E.get("dir", "with") == "with" else -1); a = t1 + 1
        elif E["type"] == "orb":
            t0 = hm(E["t0"])
            if "len" in E: t1 = t0 + int(E["len"]); un = t1 + int(E.get("win", 90))      # a range of len minutes from t0
            else: t1, un = hm(E["t1"]), hm(E.get("until", "11:00"))
            hi, lo = s["h"][t0:t1].max(), s["l"][t0:t1].min(); rng = (hi, lo)
            for m in range(t1, un):
                if s["c"][m] > hi: side = 1; a = m + 1; break
                if s["c"][m] < lo: side = -1; a = m + 1; break
            if E.get("dir", "break") == "fade": side = -side
        elif E["type"] in ("fvg", "avp"):
            r = (fvg_entry if E["type"] == "fvg" else avp_entry)(s, E, X, MK[v["market"]]["tick"])
            if r is None: continue
            m, e, dist, side = r
            if late: m += late; e = s["o"][m]                               # a late fill = market at the next minutes' open
            if dist < X.get("min_stop", 0) * s.get("k", 1.0) or dist <= 0 or m >= flat: continue
            if F.get("prev_rth"):
                ys = np.sign(y["c"][hm("15:59")] - y["o"][hm("09:30")])
                if ys == 0 or (F["prev_rth"] == "disagree") != (side != ys): continue
            res = []
            for sd in (1, -1):
                sp = e - sd * dist; tg = e + sd * X["target_R"] * dist if X.get("target_R") else None
                res.append(path(s, m, flat, sd, e, sp, tg))
            out.append((s["d"], side, res[0], res[1])); _take(); continue
        if not side or a is None or a >= flat: continue
        if F.get("prev_rth"):
            ys = np.sign(y["c"][hm("15:59")] - y["o"][hm("09:30")])
            if ys == 0 or (F["prev_rth"] == "disagree") != (side != ys): continue
        a += late; e = s["o"][a]; res = []; tk = MK[v["market"]]["tick"]
        for sd in (1, -1):
            if X.get("stop_range") and rng:
                # the stop sits beyond whatever was made BEFORE entry on the losing side: the range's far edge, or (when
                # the trade goes against a break) the break's extreme - so it is always on the correct side of the entry
                lo_seen, hi_seen = min(rng[1], s["l"][hm(E["t0"]):a].min()), max(rng[0], s["h"][hm(E["t0"]):a].max())
                sp = (lo_seen - tk) if sd == 1 else (hi_seen + tk)
                if E.get("dir", "break") == "break": sp = (rng[1] - tk) if sd == 1 else (rng[0] + tk)
            else: sp = e - sd * float(X["stop_pts"]) * s.get("k", 1.0)
            dist = (e - sp) * sd
            if dist < X.get("min_stop", 0) * s.get("k", 1.0) or dist <= 0: res = None; break
            tg = e + sd * X["target_R"] * dist if X.get("target_R") else None
            res.append(path(s, a, flat, sd, e, sp, tg))
        if res is None: continue
        out.append((s["d"], side, res[0], res[1])); _take()
    return out


def dollars(T, market, cost_mult=1.0, contracts=1, side_override=None):
    """per-trade dollars after costs; side_override: array of +1/-1 (the null's random sides)."""
    m = MK[market]; out = []
    for k, (d, side, pl, ps) in enumerate(T):
        sd = side if side_override is None else side_override[k]
        pts = pl if sd == 1 else ps
        out.append((d, (pts - m["slip"] * cost_mult) * m["pv"] * contracts - m["comm"] * cost_mult * contracts))
    return out
