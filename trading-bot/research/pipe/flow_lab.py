"""FLOW LAB - small MNQ trades from the REAL aggressor side (flow_bars.py: 1-second bars, buy / sell volume from bid / ask).
Chrysos makes its money in trades of seconds; price paths alone carry nothing at that scale (sec_lab, window_map), so the
information has to be in WHO is hitting. Three families, written before the run (09:35-15:50 New York):
  ABSORB  price at the day's high (low) so far, aggressive buying (selling) over the last W s >= K x normal, yet price
          moved <= 1 tick over those W s -> someone passive is absorbing them -> FADE
  DRIVE   aggressive net flow over W s >= K x normal AND price moved >= 2 ticks with it -> FOLLOW
  EXHAUST aggressive volume >= K x normal makes a new day high (low), then 5 s without a new one -> FADE
  HIDDEN  price moved >= 2 ticks over W s while the aggressive flow went the OTHER way (net <= -0.3 x K x normal): a
          passive player is pushing the price -> FOLLOW the price
  BIGPRINT one trade of >= X contracts (X 20 / 50) -> FOLLOW its side (W, K unused: X takes K's place)
  W 10 / 30 s, K 3 / 5, target 4 / 8 ticks, stop = 1 / 1.5 / 3 x target (3 x = the high-win-rate shape), out after 120 s:
  24 variants a family, 120 in all - the family null covers all 120.
  "normal" = that day's average volume per second so far x W (known in real time).
FILLS: market entry at the ask (buy) / bid (sell) of the signal second + 1; target = limit, filled only when a later
second trades a tick THROUGH it; stop = market at the far quote, 1 tick worse; time exit at the quote. $1.24 commission.
One position per variant at a time. CHOOSE on the first half of the days, JUDGE on the second half. NULL: the same
entries with random sides (outcomes of both sides are simulated), family max over all 48 -> the bar.
    python pipe\\flow_lab.py      (needs $EDGE_DATA/ticks/MNQ_flow_1s.npz)  -> pipe\\out\\flow_lab.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import DATA
TICK, PV = 0.25, 2.0
# Commission per MNQ-sized unit. Micros pay $1.24 a round trip on a $0.50 tick = 2.5 ticks: a 4-tick target is eaten
# before the spread. A NQ mini pays about $4 on a $5 tick = 0.8 tick, i.e. $0.40 per MNQ-sized unit. Lucid allows minis
# (40 micros = 4 minis), so small trades are judged at mini costs by default; --micro for $1.24.
COMM = 1.24 if "--micro" in sys.argv else 0.40
A0, A1 = (9 * 3600 + 35 * 60) - 8 * 3600, (15 * 3600 + 50 * 60) - 8 * 3600      # seconds after 08:00
MAXH = 120
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def signals(D, fam, W, K):
    """-> list of (second, side) where side = +1 buy / -1 sell, before the one-at-a-time rule."""
    c, h, l, bv, sv = D["c"], D["h"], D["l"], D["bv"].astype(float), D["sv"].astype(float); n = len(c)
    tot = np.cumsum(bv + sv); avg = tot / np.maximum(np.arange(1, n + 1), 1)
    cb, cs = np.r_[0, np.cumsum(bv)], np.r_[0, np.cumsum(sv)]
    t = np.arange(W, n); B = cb[t + 1] - cb[t + 1 - W]; S_ = cs[t + 1] - cs[t + 1 - W]; norm = K * avg[t] * W
    dh = np.maximum.accumulate(h); dl = np.minimum.accumulate(l); mv = c[t] - c[t - W]
    ok = (t >= A0) & (t <= A1) & (avg[t] > 0)
    if fam == "ABSORB":
        up = ok & (h[t] >= dh[t - 1] - TICK) & (B >= norm) & (mv <= TICK); dn = ok & (l[t] <= dl[t - 1] + TICK) & (S_ >= norm) & (mv >= -TICK)
        return [(int(x), -1) for x in t[up]] + [(int(x), 1) for x in t[dn]]
    if fam == "DRIVE":
        net = B - S_; up = ok & (net >= norm * 0.5) & (mv >= 2 * TICK); dn = ok & (-net >= norm * 0.5) & (mv <= -2 * TICK)
        return [(int(x), 1) for x in t[up]] + [(int(x), -1) for x in t[dn]]
    if fam == "HIDDEN":
        net = B - S_; up = ok & (mv >= 2 * TICK) & (net <= -0.3 * norm); dn = ok & (mv <= -2 * TICK) & (net >= 0.3 * norm)
        return [(int(x), 1) for x in t[up]] + [(int(x), -1) for x in t[dn]]
    if fam == "BIGPRINT":
        if "mx" not in D: return []
        X = 20 if K == 3 else 50; tt = np.arange(n); k = (tt >= A0) & (tt <= A1) & (D["mx"] >= X) & (D["mxs"] != 0)
        return [(int(x), int(D["mxs"][x])) for x in tt[k]] if W == 10 else []          # W unused: one copy only
    if fam == "EXHAUST":
        out = []
        newh = ok & (h[t] > dh[t - 1]) & (B >= norm); newl = ok & (l[t] < dl[t - 1]) & (S_ >= norm)
        for x in t[newh]:
            if x + 5 < n and h[x + 1:x + 6].max() <= h[x]: out.append((int(x + 5), -1))
        for x in t[newl]:
            if x + 5 < n and l[x + 1:x + 6].min() >= l[x]: out.append((int(x + 5), 1))
        return out


def outcome(D, s, side, T, Sk):
    """$ for one MNQ, entry at second s+1."""
    e_i = s + 1
    if e_i >= len(D["c"]) - 2: return None
    ent = D["ask"][e_i] if side == 1 else D["bid"][e_i]
    tgt = ent + side * T * TICK; stp = ent - side * Sk * TICK; end = min(e_i + MAXH, len(D["c"]) - 1)
    for i in range(e_i + 1, end + 1):
        if side == 1:
            if D["l"][i] <= stp: return ((stp - TICK - ent) * PV) - COMM
            if D["h"][i] >= tgt + TICK: return (tgt - ent) * PV - COMM
        else:
            if D["h"][i] >= stp: return ((ent - stp - TICK) * PV) - COMM
            if D["l"][i] <= tgt - TICK: return (ent - tgt) * PV - COMM
    x = D["bid"][end] if side == 1 else D["ask"][end]; return (x - ent) * side * PV - COMM


def main():
    z = np.load(os.path.join(DATA, "ticks", "MNQ_flow_1s.npz")); days = pd.to_datetime(z["day"], unit="D")
    Z = {k: z[k] for k in ("c", "h", "l", "bid", "ask", "bv", "sv", "mx", "mxs") if k in z.files}; Ds = [{k: Z[k][i].astype(float) for k in Z} for i in range(len(days))]
    half = len(days) // 2; rng = np.random.default_rng(3)
    say(f"FLOW LAB ({'MNQ micro' if COMM > 1 else 'NQ mini'} costs: spread paid + ${COMM:.2f} per MNQ-sized unit) | {len(days)} days {days[0].date()} -> {days[-1].date()} | choose: first {half} days, judge: last {len(days) - half}")
    # INFO - before any cost or fill rule: does the flow know where the MID price goes? Mid move in the signal's direction
    # 10 / 30 / 60 s later, in ticks, per family (W 10 s, K 3; BIGPRINT >= 20), day-clustered t; spread at the signal.
    say("\n## INFO - mid-price move in the signal's direction, in ticks (no costs, no fills); spread = ask - bid at the signal")
    for fam in ("ABSORB", "DRIVE", "EXHAUST", "HIDDEN", "BIGPRINT"):
        per = {h: [] for h in (10, 30, 60)}; spr = []
        for di, D in enumerate(Ds):
            mid = (D["bid"] + D["ask"]) / 2; acc = {h: [] for h in per}
            for s_, side in signals(D, fam, 10, 3):
                for h_ in per:
                    if s_ + h_ < len(mid): acc[h_].append(side * (mid[s_ + h_] - mid[s_]) / TICK)
                spr.append((D["ask"][s_] - D["bid"][s_]) / TICK)
            for h_ in per:
                if acc[h_]: per[h_].append(np.mean(acc[h_]))
        cells = []
        for h_ in per:
            x = np.array(per[h_]); cells.append(f"{h_}s {x.mean():+.2f} (t {x.mean() / x.std(ddof=1) * np.sqrt(len(x)):+.1f})" if len(x) > 2 and x.std() > 0 else f"{h_}s -")
        say(f"   {fam:8s}: " + " | ".join(cells) + (f" | median spread {np.median(spr):.1f} ticks, {len(spr)} signals" if spr else " | no signals"))
    rows = []
    for fam, W, K, T, SM in itertools.product(("ABSORB", "DRIVE", "EXHAUST", "HIDDEN", "BIGPRINT"), (10, 30), (3, 5), (4, 8), (1.0, 1.5, 3.0)):
        if fam == "BIGPRINT" and W != 10: continue
        Sk = SM * T; res = []                                     # (day index, real $, opposite-side $)
        for di, D in enumerate(Ds):
            busy = -1
            for s, side in sorted(signals(D, fam, W, K)):
                if s <= busy: continue
                u = outcome(D, s, side, T, Sk); v = outcome(D, s, -side, T, Sk)
                if u is None: continue
                res.append((di, u, v)); busy = s + MAXH
        R = np.array(res) if res else np.zeros((0, 3))
        ch, ju = R[R[:, 0] < half], R[R[:, 0] >= half]
        def t_(x): return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) >= 10 and x.std(ddof=1) > 1e-6 else 0.0
        nt = []
        for _ in range(300):
            if len(ch) < 3: nt.append(-9); continue
            flip = rng.random(len(ch)) < 0.5; nt.append(t_(np.where(flip, ch[:, 2], ch[:, 1])))
        rows.append(dict(lab=(f"BIGPRINT >= {20 if K == 3 else 50} lots" if fam == "BIGPRINT" else f"{fam:7s} W {W:2d}s K {K}") + f" target {T} stop {Sk:g}", nc=len(ch), tc=t_(ch[:, 1]) if len(ch) else 0, netc=float(ch[:, 1].sum()) if len(ch) else 0,
                         nj=len(ju), tj=t_(ju[:, 1]) if len(ju) else 0, netj=float(ju[:, 1].sum()) if len(ju) else 0,
                         win=float((ju[:, 1] > 0).mean()) if len(ju) else 0, null=np.array(nt)))
        r = rows[-1]
        say(f"   {r['lab']}: choose n {r['nc']:5d} ${r['netc']:>8,.0f} t {r['tc']:+5.2f} | judge n {r['nj']:5d} ${r['netj']:>8,.0f} t {r['tj']:+5.2f} win {100 * r['win']:3.0f}%")
    fam = float(np.percentile(np.max(np.stack([r["null"] for r in rows]), 0), 95)); best = max([r for r in rows if r["nc"] >= 30] or rows, key=lambda r: r["tc"])          # a book needs >= 30 trades to be chosen
    ok = best["tc"] > fam and best["netj"] > 0 and best["tj"] >= 2
    say(f"\n## VERDICT: chosen = {best['lab']}: choose t {best['tc']:+.2f} vs family bar (random sides) {fam:+.2f} -> judge n {best['nj']}, ${best['netj']:+,.0f}, "
        f"t {best['tj']:+.2f}, win {100 * best['win']:.0f}% -> {'ALIVE - build it further' if ok else 'DEAD'}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "flow_lab.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
