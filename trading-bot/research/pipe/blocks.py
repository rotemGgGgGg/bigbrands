"""Building blocks: an idea (a dict from ideas.json) -> its variants (every list in it is a grid) -> trades.
ENTRY  time_dir   at the close of minute t1: side = sign(close t1 - open t0); dir "with" or "against"; enter at the next open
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


def path(s, a, end, side, e, stp, tgt):
    """points won (side-adjusted) from entry minute a to end."""
    hh, ll = s["h"][a:end], s["l"][a:end]
    hs = (ll <= stp) if side == 1 else (hh >= stp)
    i_s = int(np.argmax(hs)) if hs.any() else 10 ** 9
    if tgt is not None:
        ht = (hh >= tgt) if side == 1 else (ll <= tgt); ht[0] = False
        i_t = int(np.argmax(ht)) if ht.any() else 10 ** 9
    else: i_t = 10 ** 9
    if i_s == i_t == 10 ** 9: return (s["c"][end - 1] - e) * side
    return (stp - e) * side if i_s <= i_t else (tgt - e) * side


def trades(S, v, late=0):
    """-> list of (day, side, pts if long, pts if short) for variant v."""
    E, F, X = v["entry"], v.get("filter", {}), v["exit"]
    flat = hm(X.get("flat", "15:55")); out = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if F.get("weekdays") and s["d"].weekday() not in F["weekdays"]: continue
        side = 0; a = None; rng = None
        if E["type"] == "time_dir":
            t0, t1 = hm(E["t0"]), hm(E["t1"]); mv = s["c"][t1] - s["o"][t0]
            side = int(np.sign(mv)) * (1 if E.get("dir", "with") == "with" else -1); a = t1 + 1
        elif E["type"] == "orb":
            t0, t1, un = hm(E["t0"]), hm(E["t1"]), hm(E.get("until", "11:00"))
            hi, lo = s["h"][t0:t1].max(), s["l"][t0:t1].min(); rng = (hi, lo)
            for m in range(t1, un):
                if s["c"][m] > hi: side = 1; a = m + 1; break
                if s["c"][m] < lo: side = -1; a = m + 1; break
            if E.get("dir", "break") == "fade": side = -side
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
            else: sp = e - sd * float(X["stop_pts"])
            dist = (e - sp) * sd
            if dist < X.get("min_stop", 0) or dist <= 0: res = None; break
            tg = e + sd * X["target_R"] * dist if X.get("target_R") else None
            res.append(path(s, a, flat, sd, e, sp, tg))
        if res is None: continue
        out.append((s["d"], side, res[0], res[1]))
    return out


def dollars(T, market, cost_mult=1.0, contracts=1, side_override=None):
    """per-trade dollars after costs; side_override: array of +1/-1 (the null's random sides)."""
    m = MK[market]; out = []
    for k, (d, side, pl, ps) in enumerate(T):
        sd = side if side_override is None else side_override[k]
        pts = pl if sd == 1 else ps
        out.append((d, (pts - m["slip"] * cost_mult) * m["pv"] * contracts - m["comm"] * cost_mult * contracts))
    return out
