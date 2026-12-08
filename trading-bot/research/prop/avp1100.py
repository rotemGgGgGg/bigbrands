"""AVP 11:00 - user idea (08.12.2026): look for a REVERSAL entry at an AVP zone only between 11:00 and 11:30, catch the
bottom / top ticks with a limit, stop just beyond the zone, and let the trade run to its target whenever that comes
(flat 15:55 NY at the latest). Fixed BEFORE the run; the request had two readings, both are tested and judged apart:
  window   IL = 11:00-11:30 Israel time (04:00-04:30 NY, 05:00-05:30 in the weeks the clocks differ by 6 h)
           NY = 11:00-11:30 New York
  zones    Z5 = AVP zones of the last 5 sessions (the usual AVP, allo/avp_port)
           ZW = AVP zones of the ASIA part (18:00-00:00 NY) of the same weekday in each of the last 4 weeks
  At the window start: the nearest zone BELOW price (buy limit) and the nearest zone ABOVE (sell limit), OCO - the
  first fill inside the window is the trade, one a day.
  entry   near = the zone edge price meets first | mid = the middle | far = the far edge (catches the pierce ticks)
  stop    beyond the far edge by 2 / 5 / 10 pts            target  10 / 20 / 30 / 40 / 60 pts
  -> 3 x 3 x 5 = 45 variants per (window, zones) = 4 families. Cost 0.5 pt.
  Fill minute: the WHOLE minute's adverse range counts against the trade (pessimistic for tight stops, never flattering).
JUDGE per family: the highest t on 2023-24 (n >= 80) -> once on 2025-26 and on 2020-22: avg > 0, t >= 2, above the 95th pct
of 200 random-side twins, and real > moved-zone placebo (every zone moved 20-60 pts, 30 runs) in >= 90 % of runs.
Also: the share of 2023-24 positives that stay positive on 2025-26 (noise ~50 %).
    python prop\\avp1100.py     (~10-20 min) -> prop\\avp1100_results.txt + prop\\avp1100_grid.csv
"""
import os, sys, itertools, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp_touch import zones, bars5
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
FLAT, COST, ASIA = J(15, 55), 0.5, (J(18, 0), J(0, 0))
ENTRIES, BUF, TGTS = ("near", "mid", "far"), (2, 5, 10), (10, 20, 30, 40, 60)
NYZ, ILZ = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jerusalem")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def window(d, kind):
    if kind == "NY": return J(11, 0), J(11, 30)
    t = pd.Timestamp(d.date()).replace(hour=9).tz_localize(NYZ); off = int((t.tz_convert(ILZ).utcoffset() - t.utcoffset()).total_seconds() // 3600)
    return J(11 - off, 0), J(11 - off, 30)


def zone_sets(S, i, wd):
    B = [bars5(S[j]) for j in range(i - 5, i)]
    z5 = zones(*(np.concatenate([b[q] for b in B]) for q in range(3)))
    src = [j for j in range(i - 1, i - 30, -1) if wd[j] == wd[i]][:4]
    zw = []
    if len(src) == 4:
        a, b = ASIA[0] // 5, ASIA[1] // 5
        A = [bars5(S[j]) for j in src]; zw = zones(*(np.concatenate([x[q][a:b] for x in A]) for q in range(3)))
    return {"Z5": z5, "ZW": zw}


def setup(s, Z, a, b, entry, buf, shift=0.0):
    """-> (fill minute, side, entry price, stop distance) or None. OCO: nearest zone below (long) / above (short)."""
    h, l, c = s["h"], s["l"], s["c"]; px = c[a - 1]; Z = [(lo + shift, hi + shift) for lo, hi in Z]
    below = [z for z in Z if z[1] < px]; above = [z for z in Z if z[0] > px]; cand = []
    if below:
        lo, hi = max(below, key=lambda z: z[1]); e = {"near": hi, "mid": (lo + hi) / 2, "far": lo}[entry]
        f = np.nonzero(l[a:b] <= e)[0]
        if len(f): cand.append((a + int(f[0]), 1, e, e - lo + buf))
    if above:
        lo, hi = min(above, key=lambda z: z[0]); e = {"near": lo, "mid": (lo + hi) / 2, "far": hi}[entry]
        f = np.nonzero(h[a:b] >= e)[0]
        if len(f): cand.append((a + int(f[0]), -1, e, hi - e + buf))
    if not cand: return None
    cand.sort(key=lambda x: x[0])
    if len(cand) == 2 and cand[0][0] == cand[1][0]: return None                    # both filled in one minute: unknown order
    return cand[0]


def run(s, k, side, e, sl, tp):
    """pts before cost. The fill minute's whole adverse range counts; then stop before target; flat 15:55."""
    h, l, c = s["h"], s["l"], s["c"]
    if ((e - l[k]) if side == 1 else (h[k] - e)) >= sl: return -sl
    hh, ll = h[k + 1:FLAT + 1], l[k + 1:FLAT + 1]
    if not len(hh): return (c[FLAT] - e) * side
    adv = (e - ll) if side == 1 else (hh - e); fav = (hh - e) if side == 1 else (e - ll)
    js = np.argmax(adv >= sl) if (adv >= sl).any() else 10 ** 6; jt = np.argmax(fav >= tp) if (fav >= tp).any() else 10 ** 6
    if js == jt == 10 ** 6: return (c[FLAT] - e) * side
    return -sl if js <= jt else tp


def st(r):
    r = np.asarray(r, float)
    if len(r) < 2: return dict(n=len(r), win=np.nan, avg=np.nan, t=np.nan)
    sd = r.std(ddof=1); return dict(n=len(r), win=100 * np.mean(r > 0), avg=r.mean(), t=r.mean() / sd * np.sqrt(len(r)) if sd > 0 else np.nan)


def fm(x): return f"n {x['n']:4d} win {x['win']:5.1f}% avg {x['avg']:+6.2f} (MNQ ${2 * x['avg']:+6.2f}) t {x['t']:+5.2f}" if x["n"] > 1 else f"n {x['n']}"


def book(S, ZS, days, wkind, zkind, entry, buf, tp, shift_rng=None, side_rng=None):
    out = []
    for i in days:
        s = S[i]; a, b = window(s["d"], wkind); Z = ZS[i][zkind]
        if not Z: continue
        x = setup(s, Z, a, b, entry, buf, shift_rng.choice([-1, 1]) * shift_rng.uniform(20, 60) if shift_rng is not None else 0.0)
        if x is None: continue
        k, sd, e, sl = x
        if side_rng is not None: sd = 1 if side_rng.random() < 0.5 else -1
        out.append((s["d"].year, run(s, k, sd, e, sl, tp) - COST, sl))
    return np.array(out, float).reshape(-1, 3)


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); wd = [s["d"].weekday() for s in S]; yr = np.array([s["d"].year for s in S])
    idx = [i for i in range(30, len(S)) if yr[i] >= 2020]
    ZS = {i: zone_sets(S, i, wd) for i in idx}
    P = {"23-24": [i for i in idx if 2023 <= yr[i] <= 2024], "25-26": [i for i in idx if yr[i] >= 2025], "20-22": [i for i in idx if yr[i] <= 2022]}
    say(f"AVP 11:00 - reversal limit at the nearest AVP zone, 11:00-11:30, run to the target (flat 15:55 NY). {len(idx)} sessions 2020-26\n")
    rows = []
    for wk, zk in itertools.product(("IL", "NY"), ("Z5", "ZW")):
        a0, b0 = window(S[P["23-24"][0]]["d"], wk)
        say(f"===== window {wk}, zones {zk} (typical 1-min range in the window ~{np.median([np.median(S[i]['h'][a0:b0] - S[i]['l'][a0:b0]) for i in P['23-24']]):.1f} pts)")
        G = []
        for en, bf, tp in itertools.product(ENTRIES, BUF, TGTS):
            A, Bk = book(S, ZS, P["23-24"], wk, zk, en, bf, tp), book(S, ZS, P["25-26"], wk, zk, en, bf, tp)
            a, b = st(A[:, 1]), st(Bk[:, 1]); G.append((en, bf, tp, a, b, np.median(A[:, 2]) if len(A) else np.nan))
            rows.append(dict(window=wk, zones=zk, entry=en, buf=bf, tp=tp, n_a=a["n"], win_a=a["win"], avg_a=a["avg"], t_a=a["t"], n_b=b["n"], win_b=b["win"], avg_b=b["avg"], t_b=b["t"]))
        pos = [g for g in G if g[3]["n"] >= 80 and g[3]["avg"] > 0]
        say(f"  {len(pos)} of {len(G)} variants positive on 2023-24 (n >= 80); {sum(g[4]['avg'] > 0 for g in pos)} of them stay positive on 2025-26 (noise ~50 %)")
        say("  top 8 by t on 2023-24:")
        for g in sorted([g for g in G if g[3]["n"] >= 80], key=lambda g: -(g[3]["t"] if g[3]["t"] == g[3]["t"] else -9))[:8]:
            say(f"    {g[0]:4} stop +{g[1]:2d} target {g[2]:2d} (median stop {g[5]:.0f}): 23-24 win {g[3]['win']:.0f}% avg {g[3]['avg']:+.2f} t {g[3]['t']:+.2f} | 25-26 win {g[4]['win']:.0f}% avg {g[4]['avg']:+.2f} t {g[4]['t']:+.2f}")
        ok = [g for g in G if g[3]["n"] >= 80]
        if not ok: say("  fewer than 80 trades on 2023-24 -> nothing to judge\n"); continue
        en, bf, tp = max(ok, key=lambda g: g[3]["t"] if g[3]["t"] == g[3]["t"] else -9)[:3]
        Bk = book(S, ZS, P["25-26"], wk, zk, en, bf, tp); C = book(S, ZS, P["20-22"], wk, zk, en, bf, tp); sb = st(Bk[:, 1])
        rr = np.random.default_rng(2); tw = [st(book(S, ZS, P["25-26"], wk, zk, en, bf, tp, side_rng=rr)[:, 1])["avg"] for _ in range(200)]
        p95 = np.nanpercentile(tw, 95); allp = P["23-24"] + P["25-26"]; real = st(book(S, ZS, allp, wk, zk, en, bf, tp)[:, 1])["avg"]
        rz = np.random.default_rng(3); pl = np.array([st(book(S, ZS, allp, wk, zk, en, bf, tp, shift_rng=rz)[:, 1])["avg"] for _ in range(30)])
        beat = np.mean(real > pl)
        gate = sb["n"] >= 40 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95 and beat >= 0.9
        say(f"  CHOSEN on 2023-24: entry {en}, stop {bf} beyond the zone, target {tp}")
        say(f"    2023-24: {fm(st(book(S, ZS, P['23-24'], wk, zk, en, bf, tp)[:, 1]))}")
        say(f"    2025-26 JUDGE: {fm(sb)} | random side 95th {p95:+.2f}")
        say(f"    2020-22 second judge: {fm(st(C[:, 1]))}")
        say(f"    moved zones (30 runs, 2023-26): real {real:+.2f} beats {beat:.0%} of them (mean {np.nanmean(pl):+.2f})")
        say(f"    GATE -> {'PASS' if gate else 'FAIL'}   | trades per year ~{sb['n'] / 1.9:.0f}\n")
    pd.DataFrame(rows).to_csv(os.path.join(H, "avp1100_grid.csv"), index=False)
    open(os.path.join(H, "avp1100_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
