"""Two user ideas (04.12.2026), one run. 2023-26, shown 2023-24 / 2025-26, next to the same minutes with a random side.
A) AVP at 01:00 Israel (= 18:00 New York, the futures reopen) - also tried at 01:00 New York. One minute before, take the
   AVP zone (allo/avp_port zones, real NQ volume) nearest to price. When price gets to it (first touch, until 16:00 NY):
     bounce = trade AWAY from the zone (came down onto it -> long at its top; came up -> short at its bottom)
     break  = the other way. Exits +10/+20/+40 with stops 20..100. Filters: VWAP (the session VWAP's slope over the last 30 min agrees with the side),
     Alligator (5-min lips/teeth/jaw stacked the trade's way), both.
B) Time-based 09:30: at 09:29 NY (16:29 Israel) find, among the last 10 sessions' 09:30 candles (1-min open), the one
   closest to price; trade TOWARD it: target = that level, stop = k x the distance (k = 1..5 -> one loss = k wins).
   Only when the level is 5-80 pts away. Also the fade (away from it) and the 5-min 09:30 candle's middle as the level.
    python prop\\ideas2.py     (~5-10 min)  -> prop\\ideas2_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
from avp_touch import zones, bars5
from alligator import smma
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
Y0 = 2023


def gator(S, i):
    """5-min Alligator state per minute of session i: +1 lips>teeth>jaw, -1 reverse, 0 mixed (uses session i-1 to warm up)."""
    h = np.r_[S[i - 1]["h"], S[i]["h"]].reshape(-1, 5).max(1); l = np.r_[S[i - 1]["l"], S[i]["l"]].reshape(-1, 5).min(1); m = (h + l) / 2
    sh = lambda x, n: np.r_[np.full(n, np.nan), x[:-n]]
    jw, tt, lp = sh(smma(m, 13), 8), sh(smma(m, 8), 5), sh(smma(m, 5), 3)
    st = np.where((lp > tt) & (tt > jw), 1, np.where((lp < tt) & (tt < jw), -1, 0))[276:]   # this session's 276 bars
    return np.repeat(np.r_[0, st[:-1]], 5)                                                     # last CLOSED bar's state


def idea_a(S, t0):
    out = []
    for i in range(6, len(S)):
        s = S[i]
        if s["d"].year < Y0: continue
        B = [bars5(S[j]) for j in range(i - 5, i)]
        Z = zones(np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]), np.concatenate([b[2] for b in B]))
        h, l, c, v = s["h"], s["l"], s["c"], np.maximum(s["v"], 1); px = s["o"][0] if t0 == 0 else c[t0 - 1]
        Z = [z for z in Z if not (z[0] <= px <= z[1])]
        if not Z: continue
        bot, top = min(Z, key=lambda z: min(abs(px - z[0]), abs(px - z[1])))
        above = bot > px; lvl = bot if above else top
        hit = np.nonzero((h[t0:J(16, 0)] >= lvl) if above else (l[t0:J(16, 0)] <= lvl))[0]
        if not len(hit): continue
        k = t0 + hit[0]; side = -1 if above else 1                                      # bounce side
        tp_ = (h + l + c) / 3; vw = np.cumsum(tp_ * v) / np.cumsum(v); vsl = (vw[k - 1] - vw[max(k - 31, 0)]) if k > 1 else 0.0
        g = gator(S, i)[k]
        out.append(dict(i=i, k=k, side=side, px=float(lvl), vwap=int(np.sign(vsl)), gator=int(g)))
    return out


def idea_b(S, mode):
    out = []
    for i in range(10, len(S)):
        s = S[i]
        if s["d"].year < Y0: continue
        k = J(9, 30); px = s["c"][k - 1]
        if mode == "1m open": L = [S[j]["o"][k] for j in range(i - 10, i)]
        else: L = [(S[j]["h"][k:k + 5].max() + S[j]["l"][k:k + 5].min()) / 2 for j in range(i - 10, i)]
        lv = min(L, key=lambda x: abs(x - px)); d = abs(lv - px)
        if 5 <= d <= 80: out.append(dict(i=i, k=k - 1, side=int(np.sign(lv - px)), px=float(px), dist=d))
    return out


def report(S, rows, yr, label, exits, lvl, L_, fixed=True):
    if len(rows) < 40: L_.append(f"  {label}: only {len(rows)} trades"); return
    ev = [(r["i"], r["k"], r["side"], r["px"], lvl) for r in rows]; P = paths(S, ev); y = yr[[r["i"] for r in rows]]
    for tp, sl in exits:
        line = f"  {label:34} +{tp}/-{sl}" if fixed else f"  {label:34} stop {sl}x"
        for per, m in (("23-24", y <= 2024), ("25-26", y >= 2025)):
            r, o = [], []
            for j in range(len(ev)):
                if not m[j] or P[j][0] is None: continue
                T, Sl = (tp, sl) if fixed else (rows[j]["dist"], sl * rows[j]["dist"])
                r.append(trade(P[j][0], T, Sl)[0]); o.append(trade(P[j][1], T, Sl)[0])
            r, o = np.array(r), np.array(o)
            if len(r) < 20: line += f" | {per}: n {len(r)}"; continue
            line += f" | {per}: n {len(r):3d} win {np.mean(r > 0):5.1%} avg {r.mean():+6.2f} rnd {(r.mean() + o.mean()) / 2:+6.2f}"
        loss = f"{(sl + COST) / (tp - COST):.1f}" if fixed else f"~{sl}"
        L_.append(line + f" | 1 loss = {loss} wins")


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); yr = np.array([s["d"].year for s in S]); L_ = [f"Ideas round 2 - {SYMBOL} 2023-26 (pts per trade after cost; rnd = same minutes, random side)", ""]
    EXA = ((10, 20), (10, 40), (20, 40), (20, 60), (20, 100), (40, 100))
    for tname, t0 in (("01:00 Israel = 18:00 NY", 0), ("01:00 NY", J(1, 0))):
        A = idea_a(S, t0); L_.append(f"=== A) nearest AVP zone, checked at {tname}: {len(A)} days with a touch")
        for flt, f in (("all", lambda r, s: True), ("+VWAP", lambda r, s: r["vwap"] == s), ("+Alligator", lambda r, s: r["gator"] == s),
                       ("+VWAP+Alligator", lambda r, s: r["vwap"] == s and r["gator"] == s)):
            for kind, sg in (("bounce", 1), ("break", -1)):
                rows = [dict(r, side=r["side"] * sg) for r in A if f(r, r["side"] * sg)]
                report(S, rows, yr, f"{kind} {flt}", EXA, True, L_)
        L_.append("")
    for mode in ("1m open", "5m middle"):
        Bv = idea_b(S, mode); L_.append(f"=== B) 09:30 candle of the last 10 days nearest to price ({mode}), toward it: {len(Bv)} days")
        report(S, Bv, yr, "toward (target = the level)", [(0, k) for k in (1, 2, 3, 4, 5)], False, L_, fixed=False)
        report(S, [dict(r, side=-r["side"]) for r in Bv], yr, "away (fade, target = same distance)", [(0, k) for k in (1, 2, 3, 4, 5)], False, L_, fixed=False)
        L_.append("")
    open(os.path.join(H, "ideas2_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
