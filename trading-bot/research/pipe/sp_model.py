"""SP MODEL - a scenario + confluence engine, the way a level-and-box trader reads the chart (value areas, Fibonacci,
liquidity, scenarios) plus four NEW boxes invented here. Everything is fixed BEFORE the run; the judge is the same as run.py.
LEVEL FAMILIES (all known before they are traded):
  VA    yesterday's RTH volume profile: VAH, VAL (70 % of volume) and POC
  FIB   0.5 / 0.618 / 0.705 / 0.786 retracements of yesterday's RTH range and of the overnight (18:00-09:29) range
  LIQ   PDH PDL ONH ONL, equal highs / lows (two 5-min swing points within 2 % of yesterday's range, last 5 hours),
        round numbers (NQ 100, gold 10)
  BOX   four new boxes:
        ABS  absorption: a 1-min bar with >= 2.5x the hour's average volume, a body <= 30 % of its range and a range
             >= the hour's average; it counts once price displaces out of it (a close beyond by half its height within
             5 bars); the box is the bar's range
        CMP  compression: 6 bars in a row, each < half the hour's average range, then a bar >= 2x the average range that
             closes outside; the box is the 6 bars' range
        VAC  vacuum: 3 bars that move >= 3x the average range on BELOW-average volume (a thin zone); the box is the
             zone - price back at it should travel through it (the trade goes INTO the box, target its far edge)
        OVL  session overlap: where the Asia (18:00-02:59) and London (03:00-08:29) value areas overlap
CANDIDATES: the first touch of each level / box edge in the session (boxes: the first retest after they form), and every
  SWEEP (price trades beyond a LIQ level and closes back inside within 15 min -> trade back into the range).
  Each candidate has a NATURAL side: bounce off a level, with the displacement at ABS / CMP, through the box at VAC,
  back into the range after a sweep.
SCORE: 1 + how many OTHER families have a level within tol x yesterday's range of the candidate's price (max 4).
SCENARIO at the candidate's minute: trend up / down (two 30-min closes in a row above VAH / below VAL since 09:30), else
  rotation (London: always rotation - the overnight range is not finished yet).
VARIANTS (1,080 per market): logic natural | scenario (trend: only the trend side; reversal: only the reversal side;
  rotation: all) | contra (the opposite of natural) x kind VA | FIB | LIQ | BOX | ANY x min score 1 | 2 | 3 x window London
  03:00-08:29 | NY AM 09:30-11:59 | NY PM 12:00-15:30 | all x target 2R | POC | next liquidity x stop 0.05 | 0.10 x
  yesterday's range (boxes: their far edge if that is wider). Max 3 trades a day, 30 min apart; flat 15:55.
Fills: every entry is a market order at the CLOSE of the signal minute + slippage (touches and sweeps alike); stop and
  target keep their distance from the level; stop and target in the same minute = stop. Checked on random-walk data:
  a limit AT the level faked an edge there (the touch bar closes on the bounce side), and levels drawn from the overnight
  range before 09:30 were look-ahead - both removed.
JUDGE (as run.py): choose 2018-2023 (n >= 30, net > 0, t above the 95th pct of the best variant with random sides),
  then 2024-2025 (net > 0, t >= 1, costs x2 > 0, >= 2/3 grid neighbours > 0), then the Chrysos year and LucidFlex.
    python pipe\\sp_model.py [NQ|GOLD]      -> pipe\\out\\sp_model_<market>.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK
from blocks import path
from prop import simulate, meets_bar, meets_bar_no_time
T0, T1, FLAT = hm("09:30"), hm("16:00"), hm("15:55")
WIN = dict(LDN=(hm("03:00"), hm("08:29")), AM=(hm("09:30"), hm("11:59")), PM=(hm("12:00"), hm("15:30")), ALL=(hm("03:00"), hm("15:30")))
RECENT = "--recent" in sys.argv          # both ways, as agreed: 2018 on, and new years only (choose 2022 - mid 2024, judge mid 2024 - 2025)
PER = (dict(H1=("2022-01-01", "2024-06-30"), H2=("2024-07-01", "2025-12-11"), CY=("2025-12-12", "2026-12-31")) if RECENT else
       dict(H1=("2018-01-01", "2023-12-31"), H2=("2024-01-01", "2025-12-11"), CY=("2025-12-12", "2026-12-31")))
ROUND = dict(NQ=100.0, GOLD=10.0); TOL = 0.02; FAM = ("VA", "FIB", "LIQ", "BOX")
GRID = dict(logic=["natural", "scenario", "contra"], kind=["VA", "FIB", "LIQ", "BOX", "ANY"], score=[1, 2, 3],
            window=["LDN", "AM", "PM", "ALL"], target=["2R", "POC", "LIQ"], stop=[0.05, 0.10])
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def value_area(s, a, b, binw):
    tp = (s["h"][a:b] + s["l"][a:b] + s["c"][a:b]) / 3; v = s["v"][a:b].astype(float)
    if v.sum() <= 0: v = np.ones_like(tp)
    lo = np.floor(tp.min() / binw) * binw; idx = ((tp - lo) / binw).astype(int); hist = np.bincount(idx, v)
    poc = int(np.argmax(hist)); i0 = i1 = poc; tot = hist.sum(); acc = hist[poc]
    while acc < 0.7 * tot and (i0 > 0 or i1 < len(hist) - 1):
        up = hist[i1 + 1] if i1 < len(hist) - 1 else -1; dn = hist[i0 - 1] if i0 > 0 else -1
        if up >= dn: i1 += 1; acc += up
        else: i0 -= 1; acc += dn
    return lo + (i0) * binw, lo + (i1 + 1) * binw, lo + (poc + 0.5) * binw          # VAL, VAH, POC


def swings(h, l, step=5, k=3):
    """5-min swing highs / lows (local extreme over +-k bars) from 1-min arrays -> lists of (minute, price)."""
    n = len(h) // step; H5 = h[:n * step].reshape(n, step).max(1); L5 = l[:n * step].reshape(n, step).min(1); sh, sl = [], []
    for j in range(k, n - k):
        if H5[j] == H5[j - k:j + k + 1].max(): sh.append(((j + 1) * step, H5[j]))
        if L5[j] == L5[j - k:j + k + 1].min(): sl.append(((j + 1) * step, L5[j]))
    return sh, sl


def day_candidates(s, y, mk):
    """-> list of dict(m, L, fam, kind, nat, far) and the day's levels, for one session."""
    tk = MK[mk]["tick"]; yh, yl = y["h"][T0:T1].max(), y["l"][T0:T1].min(); rg = yh - yl
    if rg <= 0: return [], None
    binw = max(tk, round(s["o"][0] * 0.0002 / tk) * tk)
    VAL, VAH, POC = value_area(y, T0, T1, binw)
    onh, onl = s["h"][:T0].max(), s["l"][:T0].min()
    # every level carries the minute it becomes KNOWN: the overnight high / low, its Fibonacci levels and the overnight
    # equal highs / lows exist only at 09:30 (before that the overnight range is still being made - using it earlier is
    # look-ahead: price cannot trade above the night's final high before 09:30, so a "bounce" there is guaranteed)
    lv = dict(VA=[VAH, VAL, POC], FIB=[], LIQ=[yh, yl], BOX=[]); known = {}
    lv["LIQ"] += [onh, onl]; known.update({round(onh, 6): T0, round(onl, 6): T0})
    for hi, lo, k0 in ((yh, yl, 0), (onh, onl, T0)):
        r = hi - lo
        for f in (0.5, 0.618, 0.705, 0.786):
            for x in (hi - f * r, lo + f * r): lv["FIB"].append(x); known[round(x, 6)] = max(known.get(round(x, 6), 0), k0)
    base = np.floor(s["o"][0] / ROUND[mk]) * ROUND[mk]; lv["LIQ"] += [base - ROUND[mk], base, base + ROUND[mk], base + 2 * ROUND[mk]]
    sh, sl = swings(s["h"][:T0], s["l"][:T0])                    # equal highs / lows of the night: known at 09:30
    for pts, ext in ((sh, max), (sl, min)):
        for (m1, p1), (m2, p2) in itertools.combinations(pts[-12:], 2):
            if abs(p1 - p2) <= 0.02 * rg: x = ext(p1, p2); lv["LIQ"].append(x); known[round(x, 6)] = T0
    h, l, c, o, v = s["h"], s["l"], s["c"], s["o"], s["v"].astype(float)
    ar = pd.Series(h - l).rolling(60, min_periods=20).mean().values; av = pd.Series(v).rolling(60, min_periods=20).mean().values
    boxes = []                                                   # (ready minute, top, bottom, kind, natural side)
    for j in range(61, FLAT - 6):
        if np.isnan(ar[j]) or ar[j] <= 0: continue
        hr = h[j] - l[j]
        if av[j] > 0 and v[j] >= 2.5 * av[j] and abs(c[j] - o[j]) <= 0.3 * hr and hr >= ar[j]:      # ABS
            for u in range(j + 1, j + 6):
                if c[u] > h[j] + 0.5 * hr: boxes.append((u + 1, h[j], l[j], "ABS", 1)); break
                if c[u] < l[j] - 0.5 * hr: boxes.append((u + 1, h[j], l[j], "ABS", -1)); break
        if j >= 66 and all(h[u] - l[u] < 0.5 * ar[u] for u in range(j - 6, j)) and hr >= 2 * ar[j]:  # CMP
            top, bot = h[j - 6:j].max(), l[j - 6:j].min()
            if c[j] > top: boxes.append((j + 1, top, bot, "CMP", 1))
            elif c[j] < bot: boxes.append((j + 1, top, bot, "CMP", -1))
        if j >= 3 and abs(c[j] - c[j - 3]) >= 3 * ar[j] and av[j] > 0 and v[j - 2:j + 1].mean() < av[j]:  # VAC
            top, bot = max(h[j - 2:j + 1]), min(l[j - 2:j + 1]); boxes.append((j + 1, top, bot, "VAC", int(np.sign(c[j] - c[j - 3]))))
    a_lo, a_hi, _ = (lambda r: r)(value_area(s, 0, hm("03:00"), binw)); l_lo, l_hi, _ = value_area(s, hm("03:00"), hm("08:30"), binw)
    ot, ob = min(a_hi, l_hi), max(a_lo, l_lo)
    if ot > ob: boxes.append((hm("08:30"), ot, ob, "OVL", 0))
    for bx in boxes: lv["BOX"] += [bx[1], bx[2]]
    cands = []

    def first_touch(L, a0, a1):
        for m in range(max(a0, 1), a1):
            if l[m] <= L <= h[m] and c[m - 1] != L: return m, (1 if c[m - 1] < L else -1)
        return None
    for fam in ("VA", "FIB", "LIQ"):
        for L in set(np.round(lv[fam], 6)):
            ft = first_touch(L, max(hm("03:00"), known.get(L, 0) + 1), hm("15:31"))
            if ft: cands.append(dict(m=ft[0], L=L, fam=fam, kind=fam, nat=-ft[1], far=None, mkt=False, come=ft[1]))
    for (r0, top, bot, kind, sd) in boxes:
        if kind == "VAC":                                        # back at the thin zone -> through it
            for m in range(r0 + 1, hm("15:31")):
                if l[m] <= top and h[m] >= bot:
                    come = 1 if c[m - 1] > top else -1 if c[m - 1] < bot else 0
                    if come == 0: break
                    L = top if come == 1 else bot; cands.append(dict(m=m, L=L, fam="BOX", kind=kind, nat=-come, far=bot if come == 1 else top, mkt=False, come=-come)); break
        elif kind == "OVL":
            ftt, ftb = first_touch(top, r0, hm("15:31")), first_touch(bot, r0, hm("15:31"))
            pick = min([x for x in ((ftt, top, bot), (ftb, bot, top)) if x[0]], key=lambda x: x[0][0], default=None)
            if pick: (fm, fc), L, far = pick; cands.append(dict(m=fm, L=L, fam="BOX", kind=kind, nat=-fc, far=far, mkt=False, come=fc))
        else:                                                    # ABS / CMP: first retest of the near edge, with the displacement
            near, far = (top, bot) if sd == 1 else (bot, top)
            for m in range(r0, hm("15:31")):
                if (l[m] <= near) if sd == 1 else (h[m] >= near):
                    cands.append(dict(m=m, L=near, fam="BOX", kind=kind, nat=sd, far=far, mkt=False, come=-sd)); break
    for L in set(np.round([yh, yl, onh, onl] + lv["LIQ"][8:], 6)):            # sweeps: beyond, then a close back inside within 15 min
        for m in range(max(hm("03:00"), known.get(L, 0) + 1), hm("15:15")):
            above = h[m] > L + tk and c[m - 1] <= L; below = l[m] < L - tk and c[m - 1] >= L
            if not (above or below): continue
            for u in range(m, m + 15):
                if (c[u] < L) if above else (c[u] > L):
                    cands.append(dict(m=u + 1, L=c[u], fam="LIQ", kind="SWEEP", nat=-1 if above else 1, far=h[m:u + 1].max() if above else l[m:u + 1].min(), mkt=True, come=0)); break
            break
    allv = [(f, x, known.get(round(x, 6), 0)) for f in FAM for x in lv[f] if f != "BOX"] + [(  "BOX", x, r0) for (r0, top, bot, k, sd) in boxes for x in (top, bot)]
    for cd in cands:
        cd["score"] = 1 + len({f for f, x, k0 in allv if f != cd["fam"] and k0 <= cd["m"] and abs(x - cd["L"]) <= TOL * rg})
    return sorted(cands, key=lambda d: d["m"]), dict(rg=rg, POC=POC, VAH=VAH, VAL=VAL, liq=sorted(set(lv["LIQ"])), onh=onh, onl=onl, known=known)


def scenario(s, m, D):
    """trend +-1 / reversal +-2 / rotation 0 at minute m (only what happened before m)."""
    c = s["c"]
    if m > T0 + 60:
        k = [c[x - 1] for x in range(T0 + 30, m, 30)]
        if len(k) >= 2 and k[-1] > D["VAH"] and k[-2] > D["VAH"]: return 1
        if len(k) >= 2 and k[-1] < D["VAL"] and k[-2] < D["VAL"]: return -1
    return 0


def outcome(s, cd, side, D, target, stop, mk):
    tk = MK[mk]["tick"]; m = cd["m"]; e = cd["L"]
    if m >= FLAT: return None
    dist = stop * D["rg"]
    if cd["far"] is not None and cd["kind"] in ("ABS", "CMP", "OVL", "SWEEP"): dist = max(dist, abs(e - cd["far"]) + tk)
    if dist <= 0: return None
    stp = e - side * dist
    if target == "POC" and (D["POC"] - e) * side >= 0.5 * dist: tg = D["POC"]
    elif target == "LIQ":
        cand = [x for x in D["liq"] if (x - e) * side >= 0.5 * dist and D["known"].get(round(x, 6), 0) <= m]
        tg = (min(cand, key=lambda x: abs(x - e)) if cand else e + side * 2 * dist)
    elif cd["kind"] == "VAC" and cd["far"] is not None and target != "2R": tg = cd["far"]
    else: tg = e + side * 2 * dist
    if cd["mkt"]: return path(s, m, FLAT, side, e, stp, tg)        # market entry at the start of minute m
    # touch candidates: enter at the CLOSE of the touch minute (market), for both sides alike. A limit at the level looked
    # better on 1-minute bars even on random-walk data (the touch bar's close sits on the "bounce" side of the level, so
    # fading it gained ~1.2 points a trade out of nothing); the close entry has no such tilt. Ticks can refine it later.
    if m + 1 >= FLAT: return None
    e2 = s["c"][m]; stp2 = e2 - side * dist
    tg2 = e2 + (tg - e) if tg is not None else None
    if tg2 is not None and (tg2 - e2) * side <= 0: tg2 = e2 + side * 2 * dist
    return path(s, m + 1, FLAT, side, e2, stp2, tg2)


def run(mk):
    S = load(mk, since="2021-12-01" if RECENT else "2017-12-01"); m_ = MK[mk]; days, C, Dd = [], [], []
    for i in range(1, len(S)):
        cands, D = day_candidates(S[i], S[i - 1], mk)
        if D is None: continue
        for cd in cands:
            cd["scen"] = scenario(S[i], cd["m"], D)
            cd["out"] = {(sd, tg, st): outcome(S[i], cd, sd, D, tg, st, mk) for sd in (1, -1) for tg in GRID["target"] for st in GRID["stop"]}
        days.append(S[i]["d"]); C.append(cands); Dd.append(D)
        if i % 250 == 0: print(f"  {S[i]['d'].date()} {len(cands)} candidates", flush=True)
    keys = list(GRID); V = [dict(zip(keys, x)) for x in itertools.product(*GRID.values())]
    cost = lambda pts, k=1.0: (pts - m_["slip"] * k) * m_["pv"] - m_["comm"] * k
    def trades(v, k=1.0):
        out = []                                                 # (day index, $ this side, $ other side)
        a0, a1 = WIN[v["window"]]
        for di, cands in enumerate(C):
            taken, last = 0, -999
            for cd in cands:
                if not (a0 <= cd["m"] <= a1) or cd["m"] - last < 30 or taken >= 3: continue
                if v["kind"] != "ANY" and cd["fam"] != v["kind"]: continue
                if cd["score"] < v["score"]: continue
                n = cd["nat"]
                if n == 0: continue
                if v["logic"] == "contra": side = -n
                elif v["logic"] == "scenario":
                    sc = cd["scen"]; side = n
                    if sc in (1, -1) and n != sc: continue
                else: side = n
                a = cd["out"][(side, v["target"], v["stop"])]; b = cd["out"][(-side, v["target"], v["stop"])]
                if a is None or b is None: continue
                if cd["mkt"]: a -= m_["tick"]; b -= m_["tick"]
                out.append((di, cost(a, k), cost(b, k))); taken += 1; last = cd["m"]
        return out
    dd = pd.DatetimeIndex(days)
    inP = {p: np.asarray((dd >= a) & (dd <= b)) for p, (a, b) in PER.items()}
    def st(x):
        x = np.asarray(x, float)
        if len(x) < 3 or x.std() == 0: return dict(n=len(x), net=float(x.sum()), t=0.0, win=float((x > 0).mean()) if len(x) else 0.0)
        return dict(n=len(x), net=float(x.sum()), t=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), win=float((x > 0).mean()))
    R = []
    for v in V:
        T = np.array(trades(v), float).reshape(-1, 3); r = dict(v=v, T=T)
        for p in PER: r[p] = st(T[inP[p][T[:, 0].astype(int)], 1]) if len(T) else st([])
        R.append(r)
    rng = np.random.default_rng(9); nullmax = []
    for _ in range(200):
        ts = []
        for r in R:
            ab = r["T"][inP["H1"][r["T"][:, 0].astype(int)], 1:] if len(r["T"]) else np.zeros((0, 2))
            if len(ab) < 30: continue
            sd = rng.random(len(ab)) < 0.5; ts.append(st(np.where(sd, ab[:, 0], ab[:, 1]))["t"])
        if ts: nullmax.append(max(ts))
    bar = float(np.percentile(nullmax, 95)) if nullmax else 9.0
    for r in R: r["s1"] = r["H1"]["n"] >= 30 and r["H1"]["net"] > 0 and r["H1"]["t"] > bar
    idx = {tuple(r["v"].values()): r for r in R}
    for r in R:
        if not r["s1"]: continue
        T2 = np.array(trades(r["v"], 2.0), float).reshape(-1, 3); c2 = T2[inP["H1"][T2[:, 0].astype(int)] | inP["H2"][T2[:, 0].astype(int)], 1].sum() if len(T2) else 0
        nb = []
        for g, vals in GRID.items():
            j = vals.index(r["v"][g])
            for jj in (j - 1, j + 1):
                if 0 <= jj < len(vals):
                    w = dict(r["v"]); w[g] = vals[jj]; o = idx[tuple(w.values())]; nb.append(o["H1"]["net"] + o["H2"]["net"] > 0)
        r["s2d"] = dict(h2_net=round(r["H2"]["net"]), h2_t=round(r["H2"]["t"], 2), costs2=round(c2), neighbours=f"{sum(nb)}/{len(nb)}")
        r["s2"] = r["H2"]["net"] > 0 and r["H2"]["t"] >= 1 and c2 > 0 and (not nb or sum(nb) >= 2 * len(nb) / 3)
    n1 = sum(r["s1"] for r in R); n2 = sum(bool(r.get("s2")) for r in R)
    say(f"SP MODEL {mk} {'(new years: choose 2022-mid 2024, judge mid 2024-2025)' if RECENT else '(choose 2018-2023, judge 2024-2025)'} | {len(days)} sessions {days[0].date()} -> {days[-1].date()} | {len(V)} variants | candidates/day {np.mean([len(c) for c in C]):.1f}")
    say(f"stage-1 bar t > {bar:.2f} | passed: S1 {n1} -> S2 {n2}")
    def fmt(s): return f"n {s['n']:5d} net ${s['net']:>9,.0f} t {s['t']:+5.2f} win {100 * s['win']:3.0f}%"
    shown = sorted(R, key=lambda r: (-bool(r.get("s2")), -r["s1"], -r["H1"]["t"]))[:12]
    for r in shown:
        say(f"\n  {' '.join(f'{k}={x}' for k, x in r['v'].items())}")
        say(f"     choose  {fmt(r['H1'])} | judge {fmt(r['H2'])} | Chrysos yr {fmt(r['CY'])}")
        tag = "S2 PASS" if r.get("s2") else "S1 pass, S2 fail" if r["s1"] else "S1 fail"
        say(f"     -> {tag}" + (f" | {r['s2d']}" if "s2d" in r else ""))
        if r.get("s2"):
            daily = np.zeros(len(days)); np.add.at(daily, r["T"][:, 0].astype(int), r["T"][:, 1]); cy = daily[inP["CY"]]
            sh = cy.mean() / cy.std(ddof=1) * np.sqrt(252) if cy.std() > 0 else 0
            say(f"     Chrysos-year daily Sharpe {sh:+.2f}")
            for z in (1, 2, 4, 8):
                mm = simulate(cy, z, R=1000, seed=7)
                say(f"     LucidFlex {z} ct: pass {mm['pass_rate']:.0%} in {mm['median_days'] or 0:.0f} d | funded lost {mm['funded_lost']:.0%} | paid avg ${mm['avg_paid']:,.0f}"
                    f"{'  <- BAR' if meets_bar(mm) else '  <- bar without days' if meets_bar_no_time(mm) else ''}")
    say("\n## by family (best variant per kind x logic on the choose period, its judge period and Chrysos-year t)")
    for kd in GRID["kind"]:
        for lg in GRID["logic"]:
            g = [r for r in R if r["v"]["kind"] == kd and r["v"]["logic"] == lg and r["H1"]["n"] >= 30]
            if not g: continue
            b = max(g, key=lambda r: r["H1"]["t"])
            say(f"  {kd:4s} {lg:9s} best choose t {b["H1"]["t"]:+5.2f} (n {b["H1"]["n"]}) -> judge t {b['H2']['t']:+5.2f} -> Chrysos yr t {b['CY']['t']:+5.2f}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"sp_model_{mk}{'_recent' if RECENT else ''}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    run(next((a for a in sys.argv[1:] if not a.startswith("--")), "NQ"))
