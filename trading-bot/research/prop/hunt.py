"""Prop Hunt - the goal: a high win rate where one loss costs at most ~4 wins (SL <= 4 x TP), with a REAL edge.
The bar every setup must clear: with target a and stop b, a coin flip already wins b/(a+b) of the time
(SL = 4 x TP -> 80%). The edge is only the win rate ABOVE that - and above the same minutes traded with a random side.

For each setup: events (session, minute, side, entry price). For each TP (15/20/30 pts at NQ 27,000, scaled with price)
and loss size L = SL/TP (1..4): outcome on 1m bars (stop first when both in one bar; adverse move inside the entry bar
counts), time exit after 120 min, cost 0.5 pt. Chosen config per setup = best average on 2011-19, judged once on 2020-26.
    python prop\\hunt.py       (~5-10 min)  -> prop\\hunt_results.csv  +  edge-lab\\public\\js\\prop\\results.js
"""
import os, sys, json, datetime, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "botnq"))
from fp_hist import bias_1h
REF, COST, HOLD = 27000.0, 0.5, 120
TPS, LS = (15, 20, 30), (1, 2, 3, 4)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440           # NY clock -> session minute (18:00 = 0)


def first_touch(h, l, a, b, lvl, side_up):
    """first minute in [a, b) whose high reaches lvl (side_up) / low reaches lvl."""
    seg = h[a:b] >= lvl if side_up else l[a:b] <= lvl
    k = np.argmax(seg); return a + k if seg.size and seg[k] else None


def setups(S, B):
    """-> dict name -> (description, list of (i, k, side, entry, at_level))"""
    E = {n: [] for n in ("bot_break", "bot_fade", "orb_break", "orb_fade", "pdhl_fade", "asia_fade", "onhl_fade",
                         "vwap_pullback", "gap_fill", "drive_pullback")}
    for i, s in enumerate(S):
        if i < 5: continue
        h, l, c, o = s["h"], s["l"], s["c"], s["o"]; p = S[i - 1]; so = o[0]; c5 = S[i - 5]["c"][-1]
        # bot break / fade: windows 05:45-07:10, 09:30-12:30, 2m break of prior 30 min, 1H + day + week trend
        for a, b in ((J(5, 45), J(7, 10)), (J(9, 30), J(12, 30))):
            prev = {1: False, -1: False}
            for k in range(a + 1 if (a + 1) % 2 else a + 2, b, 2):
                bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k]); rh, rl = h[k - 31:k - 1].max(), l[k - 31:k - 1].min(); hit = None
                for sd in (1, -1):
                    br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                    if fr and B[i, (k + 1) // 60 - 1] == sd and np.sign(c[k] - so) == sd and np.sign(c[k] - c5) == sd: hit = sd
                if hit: E["bot_break"].append((i, k, hit, c[k], False)); E["bot_fade"].append((i, k, -hit, c[k], False)); break
        # opening range 09:30-09:45, trade 09:45-11:30: first touch beyond the range
        r0, r1, t1 = J(9, 30), J(9, 45), J(11, 30); oh, ol = h[r0:r1].max(), l[r0:r1].min()
        ku, kd = first_touch(h, l, r1, t1, oh + 0.25, True), first_touch(h, l, r1, t1, ol - 0.25, False)
        if ku is not None and (kd is None or ku < kd): E["orb_break"].append((i, ku, 1, oh + 0.25, True)); E["orb_fade"].append((i, ku, -1, oh + 0.25, True))
        if kd is not None and (ku is None or kd < ku): E["orb_break"].append((i, kd, -1, ol - 0.25, True)); E["orb_fade"].append((i, kd, 1, ol - 0.25, True))
        # prior RTH high / low, first touch 09:30-14:00 -> fade
        ph, pl = p["h"][J(9, 30):J(16, 0)].max(), p["l"][J(9, 30):J(16, 0)].min(); a, b = J(9, 30), J(14, 0)
        if c[a - 1] < ph:
            k = first_touch(h, l, a, b, ph, True)
            if k is not None: E["pdhl_fade"].append((i, k, -1, ph, True))
        if c[a - 1] > pl:
            k = first_touch(h, l, a, b, pl, False)
            if k is not None: E["pdhl_fade"].append((i, k, 1, pl, True))
        # Asia 20:00-00:00 high / low, first touch 02:00-11:00 -> fade
        ah, al = h[J(20, 0):J(0, 0)].max(), l[J(20, 0):J(0, 0)].min(); a, b = J(2, 0), J(11, 0)
        if l[J(0, 0):a].min() > al - 1e9:
            for lvl, up in ((ah, True), (al, False)):
                if (c[a - 1] < lvl) if up else (c[a - 1] > lvl):
                    k = first_touch(h, l, a, b, lvl, up)
                    if k is not None: E["asia_fade"].append((i, k, -1 if up else 1, lvl, True))
        # overnight 18:00-09:30 high / low, first touch 09:30-12:00 -> fade
        nh, nl = h[:J(9, 30)].max(), l[:J(9, 30)].min(); a, b = J(9, 30), J(12, 0)
        for lvl, up in ((nh, True), (nl, False)):
            k = first_touch(h, l, a, b, lvl, up)
            if k is not None: E["onhl_fade"].append((i, k, -1 if up else 1, lvl, True))
        # RTH VWAP from 09:30; trend = 10:00 price vs 09:30 open; first touch of VWAP 10:00-12:00 after being 0.15% away
        a = J(9, 30); tp_ = (h + l + c) / 3; v = np.maximum(s["v"], 1); cv = np.cumsum(tp_[a:] * v[a:]) / np.cumsum(v[a:])
        sd = int(np.sign(c[J(10, 0)] - o[a]))
        if sd:
            away = False
            for k in range(J(10, 0), J(12, 0)):
                vw = cv[k - a - 1]
                if (c[k - 1] - vw) * sd > 0.0015 * vw: away = True
                if away and ((l[k] <= vw) if sd == 1 else (h[k] >= vw)): E["vwap_pullback"].append((i, k, sd, vw, True)); break
        # RTH gap vs prior 16:00 close > 0.3% -> trade toward the fill at 09:31
        g = o[J(9, 30)] - p["c"][J(16, 0) - 1]
        if abs(g) > 0.003 * o[J(9, 30)]: E["gap_fill"].append((i, J(9, 30), -int(np.sign(g)), c[J(9, 30)], False))
        # opening drive 09:30-10:00; first retrace to 50% of it 10:00-11:30 -> with the drive
        dh, dl = h[J(9, 30):J(10, 0)].max(), l[J(9, 30):J(10, 0)].min(); sd = int(np.sign(c[J(10, 0) - 1] - o[J(9, 30)]))
        if sd and dh - dl > 0.004 * dl:
            k = first_touch(h, l, J(10, 0), J(11, 30), (dh + dl) / 2, sd == -1)
            if k is not None: E["drive_pullback"].append((i, k, sd, (dh + dl) / 2, True))
    return E


DESC = {"bot_break": "BOT NQ fingerprint: 2m break of the prior 30 min with 1H + day + week trend (05:45-07:10, 09:30-12:30 NY)",
        "bot_fade": "the opposite side of the BOT NQ break",
        "orb_break": "first touch beyond the 09:30-09:45 range, with the break", "orb_fade": "first touch beyond the 09:30-09:45 range, fade it",
        "pdhl_fade": "first touch of the prior day's RTH high / low (09:30-14:00), fade",
        "asia_fade": "first touch of the Asia high / low (20:00-00:00) during 02:00-11:00, fade",
        "onhl_fade": "first touch of the overnight high / low during 09:30-12:00, fade",
        "vwap_pullback": "trend day (10:00 vs open): first pullback to RTH VWAP after 0.15% away, with the trend",
        "gap_fill": "RTH open gap > 0.3% vs prior close: trade toward the fill at 09:31",
        "drive_pullback": "opening drive > 0.4% (09:30-10:00): first retrace to its middle, with the drive"}


def outcomes(S, ev):
    """-> array [event, side(0 real / 1 opposite), tp, L] of R in TP units"""
    R = np.full((len(ev), 2, len(TPS), len(LS)), np.nan)
    for e, (i, k, sd, px, lvl) in enumerate(ev):
        s = S[i]; h, l, c = s["h"], s["l"], s["c"]; b = min(k + 1 + HOLD, 1380); kk = k + 1
        if kk >= b: continue
        scale = c[k] / REF
        for z, d in enumerate((sd, -sd)):
            fav = np.maximum.accumulate((h[kk:b] - px) if d == 1 else (px - l[kk:b]))
            adv = np.maximum.accumulate((px - l[kk:b]) if d == 1 else (h[kk:b] - px))
            adv0 = max(0.0, ((px - l[k]) if d == 1 else (h[k] - px))) if lvl else 0.0
            adv = np.maximum(adv, adv0); last = (c[b - 1] - px) * d
            for t, tp0 in enumerate(TPS):
                tp = tp0 * scale; cst = COST / tp
                for u, L in enumerate(LS):
                    sl = L * tp
                    if adv0 >= sl: R[e, z, t, u] = -L - cst; continue
                    ia = np.argmax(adv >= sl) if (adv >= sl).any() else 10**9; ib = np.argmax(fav >= tp) if (fav >= tp).any() else 10**9
                    R[e, z, t, u] = (-L if ia <= ib else 1.0) - cst if min(ia, ib) < 10**9 else last / tp - cst
    return R


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); B = bias_1h(S); yr = np.array([s["d"].year for s in S]); E = setups(S, B); rows, cards = [], []
    for name, ev in E.items():
        if not ev: continue
        R = outcomes(S, ev); y = yr[[e[0] for e in ev]]; IS, OOS = y <= 2019, y >= 2020
        best = None
        for t, tp0 in enumerate(TPS):
            for u, L in enumerate(LS):
                for part, m in (("2011-19", IS), ("2020-26", OOS)):
                    r = R[m, 0, t, u]; rr = R[m, 1, t, u]; r = r[~np.isnan(r)]; rr = rr[~np.isnan(rr)]
                    if len(r) < 30: continue
                    wr = (r > 0).mean(); wr_rand = ((r > 0).mean() + (rr > 0).mean()) / 2
                    row = dict(setup=name, tp=tp0, L=L, part=part, n=len(r), wr=wr, coin=L / (L + 1), wr_rand=wr_rand,
                               edge=wr - L / (L + 1), avg=r.mean(), t=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))))
                    rows.append(row)
                    if part == "2011-19" and L >= 2 and (best is None or row["avg"] > best["avg"]): best = row
        if best is None: continue
        o = next((r for r in rows if r["setup"] == name and r["part"] == "2020-26" and r["tp"] == best["tp"] and r["L"] == best["L"]), None)
        if o: cards.append(dict(id=name, desc=DESC[name], tp=best["tp"], L=best["L"], is_=best, oos=o,
                                verdict="pass" if o["edge"] > 0.02 and o["t"] > 2 and o["wr"] > o["wr_rand"] else ("close" if o["avg"] > 0 else "fail")))
    D = pd.DataFrame(rows); D.to_csv(os.path.join(H, "hunt_results.csv"), index=False)
    clean = lambda d: {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}
    out = dict(updated=datetime.date.today().isoformat(), symbol=SYMBOL, sessions=len(S), span=f"{S[0]['d'].year}-{S[-1]['d'].year}",
               cards=[dict(c, is_=clean(c["is_"]), oos=clean(c["oos"])) for c in cards])
    js = os.path.join(H, "..", "..", "edge-lab", "public", "js", "prop", "results.js"); os.makedirs(os.path.dirname(js), exist_ok=True)
    open(js, "w").write("// generated by trading-bot/research/prop/hunt.py - do not edit by hand\nexport default " + json.dumps(out, indent=1) + ";\n")
    for c in cards:
        o = c["oos"]; print(f"{c['id']:15} TP{c['tp']} L{c['L']} 2020-26: n {o['n']:5d} win {o['wr']:.1%} coin {o['coin']:.0%} "
                            f"random-side {o['wr_rand']:.1%} edge {o['edge']:+.1%} avg {o['avg']:+.3f} t {o['t']:+.2f} -> {c['verdict']}")
