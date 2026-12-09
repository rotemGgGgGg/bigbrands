"""OTE SEARCH - every combination of the OTE model's knobs (~100,000 versions), with the one guard that makes a big search
honest: versions are RANKED on 2012-19 only, and the top ones are then JUDGED on 2020-26, which no choice ever saw.

KNOBS (all from the transcripts, notes/RULES.md)
  range tf    5-min | 15-min swings (2 bars each side)
  leg size    >= 5 | 10 | 15 | 25 % of the 20-day average range
  bias        none | last-3-candles | last-3-candles REVERSED | 20-day trend (v1) | yesterday's candle colour
  valid       any leg | origin swept liquidity (prev pivot, yesterday's high/low, Asia extreme)
  PDA         none | untouched FVG 5/15/60 | order block 15/60 | either
  entry fib   0.5 | 0.62 | 0.705 | 0.79 | 0.882 | ALN (the level inside the PDA nearest 0.705)
  stop        leg origin | fixed 3 / 5 / 8 % of the 20-day range from the entry
  target      1R | 2R | 3R | 4R | the leg end
  time        fill in Asia 19-23 | London 03-05 | NY AM 9:30-12 | NY PM 12-15 | any of these
  per day     the first qualifying trade only (no overlap)
Cost 1 pt (ES 0.5). Fill = 1 tick through the limit, live from the leg's confirmation until a new leg extreme or a break of
the origin; stop and target in one minute -> stop.

REPORT: how many versions; the top 25 on 2012-19 (t, n >= 100) next to what each did on 2020-26; how many of the top 100
held up out of sample (positive, t >= 1.75); the rank correlation in-sample vs out-of-sample (near 0 = the ranking is luck).
Then the #1 version through the full RDM battery (control = the same version with its PDA / bias / validity condition
flipped; late = next-minute open; sister = ES).
    python ote\\ote_search.py      (~5-20 min) -> ote\\ote_search_results.txt + ote\\ote_search_top.csv
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "loop"))
import battery as B
from ote_lab2 import J, bars, fvgs, obs, swing_legs, TICK, LDN, END
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
FIBS = (0.5, 0.62, 0.705, 0.79, 0.882)
STOPS = ("LOW", 0.03, 0.05, 0.08)
TGTS = (1, 2, 3, 4, "H")
WINS = {"ASIA": (J(19, 0), J(23, 0)), "LDN": (J(3, 0), J(5, 0)), "NYAM": (J(9, 30), J(12, 0)), "NYPM": (J(12, 0), J(15, 0))}


def wtag(m):
    for k, (a, b) in WINS.items():
        if a <= m < b: return k
    return None


def info(S):
    out = []
    for i, s in enumerate(S):
        if i < 21: out.append(None); continue
        rng = float(np.mean([S[j]["h"].max() - S[j]["l"].min() for j in range(i - 20, i)]))
        col = [np.sign(float(S[j]["c"][-1]) - float(S[j]["o"][0])) for j in range(i - 3, i)]
        b3 = int(col[0]) if col[0] != 0 and all(x == col[0] for x in col) else 0
        rth = [float(S[j]["c"][J(16, 0) - 1]) for j in range(i - 21, i)]
        out.append(dict(rng=rng, b3=b3, y1=int(col[-1]), tr=1 if rth[-1] > np.mean(rth[:-1]) else -1,
                        ph=float(S[i - 1]["h"].max()), pl=float(S[i - 1]["l"].min())))
    return out


def build(S, I, cost, late=0):
    """one row per (leg, fib, stop, target) that FILLS. Columns as numpy arrays."""
    COLS = ("day", "yr", "side", "tf", "size", "valid", "b3", "y1", "tr", "pF", "pO", "fib", "stop", "tgt", "win", "fill", "g", "c", "R")
    CH = {k: [] for k in COLS}
    for i, s in enumerate(S):
        x = I[i]
        if x is None: continue
        R = {k: [] for k in COLS}
        h, l, o, c = s["h"], s["l"], s["o"], s["c"]; asia = (float(l[:LDN].min()), float(h[:LDN].max())); tol = max(TICK, 0.0025 * x["rng"])
        for side in (1, -1):
            ZF = [z for m in (5, 15, 60) for z in fvgs(s, m, side)]; ZO = [z for m in (15, 60) for z in obs(s, m, side)]
            for tf in (5, 15):
                for g in swing_legs(s, tf, 2, side, 0, END, 0.05 * x["rng"]):
                    Lp, Hp, conf = g["L"], g["H"], g["conf"]
                    sw = [v for v in (g["prev"], x["pl"] if side == 1 else x["ph"], (asia[0] if side == 1 else asia[1]) if g["iL"] >= LDN else None) if v is not None]
                    valid = any((Lp < v) if side == 1 else (Lp > v) for v in sw)
                    seg_h, seg_l = h[conf:END], l[conf:END]
                    if not len(seg_h): continue
                    inv = np.flatnonzero((seg_h > Hp) | (seg_l < Lp)) if side == 1 else np.flatnonzero((seg_l < Hp) | (seg_h > Lp))
                    inv0 = inv[0] if len(inv) else len(seg_h)
                    for f in FIBS:
                        px = Hp - side * f * abs(Hp - Lp)
                        pF = any(lo - tol <= px <= hi + tol and t0 <= conf and not (len(l[t0:conf]) and ((l[t0:conf].min() <= hi) if side == 1 else (h[t0:conf].max() >= lo))) for lo, hi, t0 in ZF)
                        pO = any(lo - tol <= px <= hi + tol and t0 <= conf for lo, hi, t0 in ZO)
                        hit = np.flatnonzero(seg_l[:inv0] <= px - TICK) if side == 1 else np.flatnonzero(seg_h[:inv0] >= px + TICK)
                        if not len(hit): continue
                        fill = conf + int(hit[0]); e = px
                        if late:
                            if fill + 1 >= END: continue
                            fill += 1; e = float(o[fill])
                        w = wtag(fill)
                        if w is None: continue
                        hh, ll = h[fill:END + 1], l[fill:END + 1]
                        for sm in STOPS:
                            stop = Lp - side * TICK if sm == "LOW" else px - side * sm * x["rng"]
                            risk = (e - stop) * side
                            if risk < 0.0005 * e: continue
                            sh = np.flatnonzero(ll <= stop) if side == 1 else np.flatnonzero(hh >= stop)
                            s0 = sh[0] if len(sh) else 10 ** 9
                            for tg in TGTS:
                                tgt = Hp if tg == "H" else e + side * tg * risk
                                if (tgt - e) * side <= 0: continue
                                th = np.flatnonzero(hh[1:] >= tgt) + 1 if side == 1 else np.flatnonzero(ll[1:] <= tgt) + 1
                                t0_ = th[0] if len(th) else 10 ** 9
                                if s0 <= t0_ and s0 < 10 ** 9: res = (stop - e) * side
                                elif t0_ < 10 ** 9: res = (tgt - e) * side
                                else: res = (float(c[END]) - e) * side
                                for k, v in (("day", i), ("yr", s["d"].year), ("side", side), ("tf", tf), ("size", abs(Hp - Lp) / x["rng"]),
                                             ("valid", valid), ("b3", x["b3"] * side), ("y1", x["y1"] * side), ("tr", x["tr"] * side), ("pF", pF), ("pO", pO),
                                             ("fib", f), ("stop", STOPS.index(sm)), ("tgt", TGTS.index(tg)), ("win", list(WINS).index(w)), ("fill", fill),
                                             ("g", res / e), ("c", cost / e), ("R", (res - cost) / risk)):
                                    R[k].append(v)
        for k in COLS:
            if R[k]: CH[k].append(np.array(R[k], dtype=np.float32 if k in ("size", "fib") else None))
    E = {k: (np.concatenate(v) if v else np.array([])) for k, v in CH.items()}
    E["fib"] = np.round(E["fib"].astype(float), 3)
    return E


PART = {}
def part(E, key):
    """rows of one (tf, stop, target, fib) slice - cached; fib 'ALN' = all fibs"""
    ck = (id(E), key)
    if ck not in PART:
        tf, sm, tg, fib = key
        m = (E["tf"] == tf) & (E["stop"] == sm) & (E["tgt"] == tg)
        if fib != "ALN": m &= E["fib"] == fib
        idx = np.flatnonzero(m); PART[ck] = {k: v[idx] for k, v in E.items()}
    return PART[ck]


def combos():
    for tf, sz, bias, valid, pda, fib, sm, tg, win in itertools.product((5, 15), (0.05, 0.10, 0.15, 0.25), ("none", "b3", "b3rev", "tr", "y1"),
                                                                     (False, True), ("none", "F", "O", "FO"), FIBS + ("ALN",), range(4), range(5), ("ASIA", "LDN", "NYAM", "NYPM", "ALL")):
        if fib == "ALN" and pda == "none": continue
        yield (tf, sz, bias, valid, pda, fib, sm, tg, win)


def select(E0, cb, flip=None):
    """-> (slice, indices into the slice) of the trades this version takes"""
    tf, sz, bias, valid, pda, fib, sm, tg, win = cb
    E = part(E0, (tf, sm, tg, fib))
    m = E["size"] >= sz
    if win != "ALL": m &= E["win"] == list(WINS).index(win)
    b = {"none": None, "b3": E["b3"] == 1, "b3rev": E["b3"] == -1, "tr": E["tr"] == 1, "y1": E["y1"] == 1}[bias]
    v = E["valid"] if valid else None
    p = {"none": None, "F": E["pF"], "O": E["pO"], "FO": E["pF"] | E["pO"]}[pda]
    if flip == "pda" and p is not None: p = ~p
    elif flip == "bias" and b is not None: b = ~b
    elif flip == "valid" and v is not None: v = ~v
    for z in (b, v): m &= z if z is not None else True
    if fib == "ALN":
        al = p if p is not None else np.ones(len(m), bool)
        m &= al
        idx = np.flatnonzero(m)
        if not len(idx): return E, idx
        key = E["day"][idx] * 100000 + E["fill"][idx]          # per leg the aligned fib nearest 0.705 -> approximate: keep the rows,
        d = np.abs(E["fib"][idx] - 0.705)                       # then one trade per day below picks the earliest fill
        order = np.lexsort((d, key)); idx = idx[order]
    else:
        if p is not None: m &= p
        idx = np.flatnonzero(m); idx = idx[np.lexsort((E["fill"][idx], E["day"][idx]))]
    _, first = np.unique(E["day"][idx], return_index=True)     # first qualifying trade of each day
    return E, idx[first]


def stat(sel, a, b):
    E, idx = sel
    k = idx[(E["yr"][idx] >= a) & (E["yr"][idx] <= b)]
    if len(k) < 3: return len(k), np.nan, np.nan, np.nan
    net = E["g"][k] - E["c"][k]; sd = net.std(ddof=1)
    return len(k), net.mean() / sd * np.sqrt(len(k)) if sd > 0 else 0.0, E["R"][k].mean(), 100 * np.mean(net > 0)


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); I = info(S)
    say(f"OTE SEARCH - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()}")
    E = build(S, I, 1.0); say(f"simulated rows: {len(E['g']):,}")
    rows = []
    for cb in combos():
        n, t, R, w = stat(select(E, cb), 2012, 2019)
        if n >= 100 and np.isfinite(t): rows.append((t, cb, n, R, w))
    say(f"versions tested: {sum(1 for _ in combos()):,} | with >= 100 trades in 2012-19: {len(rows):,}")
    rows.sort(key=lambda r: -r[0])
    nm = lambda cb: f"{cb[0]}m size{int(cb[1] * 100)} {cb[2]} {'valid' if cb[3] else 'any'} pda:{cb[4]} fib:{cb[5]} stop:{STOPS[cb[6]]} tgt:{TGTS[cb[7]]} {cb[8]}"
    say("\nTOP 25 ON 2012-19 (ranked)  ->  the same version on 2020-26 (never seen):")
    say(f"  {'version':78} | 2012-19 n / t / avgR / win  | 2020-26 n / t / avgR / win")
    oos = []
    for t, cb, n, R, w in rows[:100]:
        n2, t2, R2, w2 = stat(select(E, cb), 2020, 2026); oos.append((t, t2, R2))
    for (t, cb, n, R, w), (_, t2, R2) in zip(rows[:25], oos[:25]):
        n2, _, _, w2 = stat(select(E, cb), 2020, 2026)
        say(f"  {nm(cb):78} | {n:4d} / {t:+5.2f} / {R:+.3f} / {w:4.1f}% | {n2:4d} / {t2:+5.2f} / {R2:+.3f} / {w2:4.1f}%")
    held = sum(1 for _, t2, R2 in oos if np.isfinite(t2) and t2 >= 1.75)
    rk = lambda v: np.argsort(np.argsort(np.array(v)))
    spearman = lambda a, b: float(np.corrcoef(rk(a), rk(b))[0, 1])
    allo = [(r[0], stat(select(E, r[1]), 2020, 2026)[1]) for r in rows[:2000]]
    allo = [(a, b) for a, b in allo if np.isfinite(b)]
    rho = spearman([a for a, _ in allo], [b for _, b in allo]) if len(allo) > 10 else float("nan")
    say(f"\nof the top 100: {held} held up on 2020-26 (t >= 1.75)   | luck would give ~5 of 100 at that bar")
    say(f"rank correlation 2012-19 t vs 2020-26 t over the top 2,000: {rho:+.2f}   (near 0 or below = the ranking is luck)")
    with open(os.path.join(H, "ote_search_top.csv"), "w", encoding="utf-8") as fh:
        fh.write("rank,version,n_12_19,t_12_19,avgR_12_19,t_20_26,avgR_20_26\n")
        for k, ((t, cb, n, R, w), (_, t2, R2)) in enumerate(zip(rows[:100], oos), 1): fh.write(f"{k},{nm(cb)},{n},{t:.2f},{R:.3f},{t2:.2f},{R2:.3f}\n")
    best = rows[0][1]; say(f"\n#1 VERSION: {nm(best)}")
    flip = "pda" if best[4] != "none" else "bias" if best[2] != "none" else "valid" if best[3] else None
    SE = IE = EE = EL = None
    try:
        dfr_zones.SYMBOL = "ES"; SE = dfr_zones.load(); IE = info(SE); EE = build(SE, IE, 0.5)
    except Exception as ex: say(f"(ES not available: {type(ex).__name__})")
    dfr_zones.SYMBOL = "NQ"; EL = build(S, I, 1.0, late=1)
    def make(data="main", cost_mult=1.0, late=0, control=False):
        X = EE if data == "sister" else (EL if late else E)
        if X is None: return []
        if control and flip is None: return []
        P, idx = select(X, best, flip if control else None); SS = SE if data == "sister" else S
        return [(SS[int(P["day"][k])]["d"], P["g"][k], P["c"][k] * cost_mult) for k in idx]
    say("BATTERY (the RDM standard):")
    v = B.run("OTE SEARCH #1", make, sister=EE is not None, say=say)
    say(f"\nVERDICT: {v}  (and remember: #1 of {len(rows):,} versions - the 2020-26 column above is the real judge)")
    open(os.path.join(H, "ote_search_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
