"""ICT QUARTERLY THEORY / INTER-MARKET DIVERGENCE - the user's spec (02-strategy-spec.md, 4 videos, Tal Yitzhak + Georgi),
run as its own section 11 protocol. Everything here is fixed BEFORE the run. Markets: NQ + ES only (no 1-min YM), so
'PSP strict' vs 'PSP loose' (spec 8.2) collapse into one: a 5-min candle where NQ and ES close in opposite colours.
Undefined items (spec 9) are NOT filled from memory - each gets two labelled options and both are reported:
  True Day Open   TDO_A = 18:00 session open | TDO_B = 00:00 open
  True Week Open  TWO_A = the week's first session open (Sun 18:00) | TWO_B = Monday 00:00 open
  Sequence        90 min (18 x 5-min, spec 9.1 likely) | 180 min ; day starts 18:00 (spec 3.1)
  Friday          counted as a normal day (spec 9.2; the weekly test is also shown Mon-Thu only)
STAGE 1  H-02 'True Week Open forces >= 1 inter-day SMT a week': share of weeks with an inter-day SMT (a day makes a
         higher high / lower low than the day before in one market but not the other, on closes and on wicks) above
         (bearish) / below (bullish) the TWO. DEAD if < 90 % (the spec's rule). CONTROL: ES days shuffled at random -
         on random data the share is ~99 %, so H-02 means something only if the real share beats the control by > 5 pts.
BASE SIGNAL (R-04 closes, R-05 strong asset): at a 5-min close between 06:00 and 15:00 ET, one market closes beyond its
  PREVIOUS SEQUENCE's extreme close and the other does not -> trade AGAINST the break in the market that failed (the
  strong one), at the next 5-min open. One signal per sequence per side. Stop: 1 tick beyond the strong market's extreme
  since the previous sequence began (R-08, structural). Target 3R (fixed, for the filter tests). Flat 15:55 (G-06).
  Cost NQ 0.5 / ES 0.25 pt. Results in R.
TAGS on every signal: htf  = previous day's high (short) / low (long) already taken today (G-01, R-01/02)
                      sess = the previous 6-h session's high / low already taken in the current session (spec 8.1)
                      tgt  = an untaken level (prev day / prev session / prev sequence extreme) >= 1R away in the trade
                             direction (G-02, R-07)
                      door90 / door180 = signal candle is the first or last of its sequence (R-11)
                      compA / compB = long below TDO and TWO (short above both), options A / B (R-10)
                      psp  = the signal candle is a PSP (R-03 flavour)
                      cap  = stop <= 0.25 % of price (R-08 ceiling)
STAGE 2  the 4 cells htf x sess (spec 8.1).   STAGE 3/4  each tag as a filter vs the baseline.
STAGE 5  H-01 '2 closes below 1 -> candle 3 expands': after candle 1 takes the previous sequence's low (high), candle 2
         closes below (above) candle 1 in BOTH markets -> candle 3's move in that direction vs all candles 3.
STAGE 6  liquidity-target version (R-09): target = nearest untaken level >= 1R away, no trade if none (R-07), with the
         filters that passed.
RULES OF EVIDENCE (same as every round): CHOOSE on 2023-24, JUDGE on 2025-26; 2012-22 = information. A filter PASSES if it
  improves avg R on 2023-24 AND on 2025-26. NULL = the same pipeline with ES taken from a random other day (10 runs):
  the final book is ALIVE only if 2025-26 avg R > 0 with t >= 2 AND it beats >= 95 % of the null runs.
    python qt\\ictq.py     (~20-60 min)  -> qt\\ictq_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "prop"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
B5 = 276                                                         # 5-min bars from 18:00 (0) to 17:00
b5 = lambda hh, mm: ((hh * 60 + mm - 18 * 60) % 1440) // 5
W0, W1, FLAT1 = b5(6, 0), b5(15, 0), (15 * 60 + 55 - 18 * 60) % 1440
COST = {"NQ": 0.5, "ES": 0.25}; TICK = 0.25
PER = [("2012-22", 2012, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]


def five(s):
    return (s["o"][0::5].astype(float), s["h"].reshape(B5, 5).max(1).astype(float), s["l"].reshape(B5, 5).min(1).astype(float), s["c"][4::5].astype(float))


def colour(o, c): body = c - o; return np.where(np.abs(body) >= 1e-4 * np.abs(c), np.sign(body), 0.0)


def exit_r(s, side, e, stp, tgt, m0, cost):
    """1-min path from minute m0: stop first, then target (not in the entry minute), flat 15:55 -> R"""
    h, l, c = s["h"], s["l"], s["c"]; risk = abs(e - stp)
    for m in range(m0, FLAT1):
        if (l[m] <= stp) if side == 1 else (h[m] >= stp): return (-risk - cost) / risk
        if m > m0 and ((h[m] >= tgt) if side == 1 else (l[m] <= tgt)): return (abs(tgt - e) - cost) / risk
    return ((c[FLAT1 - 1] - e) * side - cost) / risk


def day_signals(sn, se, pn, pe, wk, seq=18, liq=False):
    """sn/se = today's NQ / ES sessions, pn/pe = yesterday's, wk = dict(TWO_A, TWO_B) for NQ and ES -> list of dicts"""
    M = {"NQ": (sn, pn, five(sn)), "ES": (se, pe, five(se))}
    cN, cE = M["NQ"][2][3], M["ES"][2][3]
    psp = (colour(M["NQ"][2][0], cN) * colour(M["ES"][2][0], cE)) < 0
    out = []; done = set()
    for b in range(max(W0, seq), W1):
        q0 = (b // seq) * seq; p0 = q0 - seq
        if p0 < 0: continue
        for side in (1, -1):                                      # side = trade direction
            if (q0, side) in done: continue
            if side == -1:   brk = {k: M[k][2][3][b] > M[k][2][3][p0:q0].max() for k in M}
            else:            brk = {k: M[k][2][3][b] < M[k][2][3][p0:q0].min() for k in M}
            if brk["NQ"] == brk["ES"]: continue
            strong = "ES" if brk["NQ"] else "NQ"; s, prev, (O, Hh, Ll, C) = M[strong]
            if b + 1 >= B5: continue
            e = O[b + 1]; ext = Hh[p0:b + 1].max() + TICK if side == -1 else Ll[p0:b + 1].min() - TICK
            risk = (ext - e) * -side
            if risk <= 0.0002 * e: continue
            done.add((q0, side))
            hi_t, lo_t = s["h"][:5 * (b + 1)].max(), s["l"][:5 * (b + 1)].min()       # today (from 18:00) so far
            pdh, pdl = float(prev["h"].max()), float(prev["l"].min())
            ss0 = (b // 72) * 72; ps0 = ss0 - 72
            psh = Hh[ps0:ss0].max() if ps0 >= 0 else np.nan; psl = Ll[ps0:ss0].min() if ps0 >= 0 else np.nan
            csh, csl = Hh[ss0:b + 1].max(), Ll[ss0:b + 1].min()
            htf = hi_t > pdh if side == -1 else lo_t < pdl
            sess = (csh > psh) if side == -1 else (csl < psl)
            qlo, qhi = Ll[q0:b + 1].min(), Hh[q0:b + 1].max()        # current sequence so far
            if side == -1: levels = [(pdl, lo_t > pdl), (psl, csl > psl), (Ll[p0:q0].min(), qlo > Ll[p0:q0].min())]
            else:          levels = [(pdh, hi_t < pdh), (psh, csh < psh), (Hh[p0:q0].max(), qhi < Hh[p0:q0].max())]
            far = [x for x, ok in levels if ok and np.isfinite(x) and ((x < e) if side == -1 else (x > e)) and abs(x - e) >= risk]
            tgt_lv = (max(far) if side == -1 else min(far)) if far else None
            m0 = 5 * (b + 1); P = s["c"][m0 - 1]
            tdoA, tdoB = float(s["o"][0]), float(s["o"][360])
            twA, twB = wk[strong]
            compA = (P < tdoA and P < twA) if side == 1 else (P > tdoA and P > twA)
            compB = (P < tdoB and P < twB) if side == 1 else (P > tdoB and P > twB) if np.isfinite(twB) else False
            pos = b - q0
            r3 = exit_r(s, side, e, ext, e + side * 3 * risk, m0, COST[strong])
            rl = exit_r(s, side, e, ext, tgt_lv, m0, COST[strong]) if tgt_lv is not None else np.nan
            out.append(dict(b=b, side=side, mkt=strong, R=r3, RL=rl, htf=htf, sess=bool(sess), tgt=tgt_lv is not None,
                            door=pos in (0, seq - 1), compA=compA, compB=compB, psp=bool(psp[b]), cap=risk <= 0.0025 * e))
    return out


def h01(sn, se):
    """H-01 events: (candle-3 move in the expected direction / price, all-candle-3 baseline move)"""
    ev, base = [], []
    N, E = five(sn), five(se)
    for b in range(max(W0, 19), W1 - 2):
        q0 = (b // 18) * 18; p0 = q0 - 18
        if p0 < 0: continue
        for side in (1, -1):                                       # side = expected expansion direction
            took = (N[2][b] < N[2][p0:q0].min()) if side == -1 else (N[1][b] > N[1][p0:q0].max())
            if not took: continue
            two = all(((X[3][b + 1] < X[3][b]) if side == -1 else (X[3][b + 1] > X[3][b])) for X in (N, E))
            mv = (N[3][b + 2] - N[3][b + 1]) * side / N[3][b + 1]
            base.append(mv)
            if two: ev.append(mv)
    return ev, base


def weeks_h02(days, NQ, ES):
    """share of weeks with >= 1 inter-day SMT above (bearish) / below (bullish) the TWO -> dict"""
    res = {}
    for mode in ("close", "wick"):
        for two in ("A", "B"):
            for skipfri in (False, True):
                wk = {}
                for i in range(1, len(days)):
                    d, dp = days[i], days[i - 1]
                    if skipfri and d.weekday() == 4: continue
                    key = (d - pd.Timedelta(days=d.weekday())).strftime("%Y-%m-%d")
                    n, ne, pn, pe = NQ[d], ES[d], NQ[dp], ES[dp]
                    if (d - dp).days > 4: continue
                    first = TW[key]
                    twn = first[0] if two == "A" else first[1]
                    if not np.isfinite(twn): continue
                    f = (lambda s: (s["c"].max(), s["c"].min())) if mode == "close" else (lambda s: (s["h"].max(), s["l"].min()))
                    (hn, ln), (hpn, lpn), (he, le), (hpe, lpe) = f(n), f(pn), f(ne), f(pe)
                    bear = ((hn > hpn) != (he > hpe)) and max(hn, hpn) > twn
                    bull = ((ln < lpn) != (le < lpe)) and min(ln, lpn) < twn
                    wk.setdefault(key, False); wk[key] |= bool(bear or bull)
                res[(mode, two, skipfri)] = (np.mean(list(wk.values())), len(wk))
    return res


def stt(x):
    x = np.asarray([v for v in x if np.isfinite(v)])
    if len(x) < 15: return None
    return dict(n=len(x), win=np.mean(x > 0), R=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12))


def cell(d): return f"{d['n']:5d} {d['win']:4.0%} {d['R']:+.3f}R t{d['t']:+5.1f}" if d else f"{'-':>27}"


def row(nm, T, col="R"): return f"{nm:34} | " + " | ".join(cell(stt(T[(T.year >= a) & (T.year <= b)][col])) for _, a, b in PER)


def run(days, NQ, ES, seq=18, shuffle=None):
    rows = []; rng = np.random.default_rng(shuffle) if shuffle is not None else None
    for i in range(1, len(days)):
        d, dp = days[i], days[i - 1]
        if (d - dp).days > 4: continue
        se = ES[d]
        if rng is not None:                                        # null: ES from a random other day, moved to today's level
            j = days[rng.integers(1, len(days))]; x = ES[j]; k = float(ES[d]["o"][0]) / float(x["o"][0])
            se = {key: (x[key] * k if key in "ohlc" else x[key]) for key in x}
        key = (d - pd.Timedelta(days=d.weekday())).strftime("%Y-%m-%d"); f = TW[key]; fe = TWE[key]
        for r in day_signals(NQ[d], se, NQ[dp], ES[dp], {"NQ": f, "ES": fe}, seq):
            r.update(year=d.year, date=d); rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import avp_engine2 as E2
    SN, SE = E2.load("NQ"), E2.load("ES")
    NQ = {s["d"].normalize(): s for s in SN}; ES = {s["d"].normalize(): s for s in SE}
    days = sorted(set(NQ) & set(ES))
    # true week opens per week (Monday-keyed): A = first session open of the week, B = Monday 00:00 open
    TW, TWE = {}, {}
    for d in days:
        key = (d - pd.Timedelta(days=d.weekday())).strftime("%Y-%m-%d")
        for T, M in ((TW, NQ), (TWE, ES)):
            if key not in T: T[key] = [float(M[d]["o"][0]), np.nan]
            if d.weekday() == 0: T[key][1] = float(M[d]["o"][360])
    say(f"ICT QUARTERLY THEORY - NQ + ES, {days[0]:%Y-%m-%d} .. {days[-1]:%Y-%m-%d} ({len(days)} days). Cells: n, win, avg R, t.")

    say("\n## STAGE 1  H-02: weeks with >= 1 inter-day SMT beyond the True Week Open (DEAD if < 90 %)")
    h = weeks_h02(days, NQ, ES)
    rng = np.random.default_rng(77); perm = list(rng.permutation(days)); ESx = {d: ES[x] for d, x in zip(days, perm)}
    hn = weeks_h02(days, NQ, ESx)
    for k, (p, n) in h.items():
        mode, two, sf = k; say(f"   {mode:5} TWO_{two} {'Mon-Thu' if sf else 'Mon-Fri'}: real {p:5.1%} of {n} weeks | control (ES from random days) {hn[k][0]:5.1%}")
    surv = max(p for p, _ in h.values()) >= 0.90; info = any(h[k][0] > hn[k][0] + 0.05 for k in h)
    say(f"   -> H-02 {'reaches 90 %' if surv else 'DEAD (no definition reaches 90 %)'}; "
        f"{'more often than chance' if info else 'but NO more often than unrelated markets -> carries no information'}")

    for seq, nm in ((18, "90-min sequences"), (36, "180-min sequences")):
        T = run(days, NQ, ES, seq)
        say(f"\n######## {nm}: {len(T)} signals")
        say(f"{'':34} | " + " | ".join(f"{p:^27}" for p, _, _ in PER))
        say(row("BASELINE (close SMT, strong mkt, 3R)", T))
        say("## STAGE 2  htf x sess (spec 8.1)")
        for a in (True, False):
            for b in (True, False): say(row(f"htf {'swept' if a else 'unswept':8} sess {'swept' if b else 'unswept'}", T[(T.htf == a) & (T.sess == b)]))
        say("## STAGE 3/4  filters vs baseline (PASS = better on 2023-24 AND 2025-26)")
        base = {p: (stt(T[(T.year >= a) & (T.year <= b)].R) or {"R": np.nan})["R"] for p, a, b in PER}
        passed = []
        for f, lab in (("htf", "G-01 HTF DOL swept"), ("tgt", "G-02 target exists"), ("door", "R-11 door"), ("compA", "R-10 compass A"),
                       ("compB", "R-10 compass B"), ("psp", "R-03 PSP candle"), ("cap", "R-08 stop cap 0.25%")):
            X = T[T[f]]; r = {p: (stt(X[(X.year >= a) & (X.year <= b)].R) or {"R": np.nan})["R"] for p, a, b in PER}
            ok = r["2023-24"] > base["2023-24"] and r["2025-26"] > base["2025-26"]
            if ok: passed.append(f)
            say(row(lab, X) + ("   PASS" if ok else ""))
        say("## STAGE 6  liquidity target (R-09, R-07 veto) + passed filters: " + (", ".join(passed) or "none"))
        F = T[np.logical_and.reduce([T[f] for f in passed])] if passed else T
        say(row("FINAL (liquidity target)", F, "RL")); say(row("FINAL (3R target)", F, "R"))
        fin = stt(F[F.year >= 2025].RL)
        nulls = []
        for k in range(10):
            Tn = run(days, NQ, ES, seq, shuffle=300 + k)
            Fn = Tn[np.logical_and.reduce([Tn[f] for f in passed])] if passed and len(Tn) else Tn
            nulls.append((stt(Fn[Fn.year >= 2025].RL) or {"R": np.nan})["R"] if len(Fn) else np.nan)
        nulls = np.array(nulls); beat = float(np.mean(fin["R"] > nulls)) if fin else 0.0
        say(f"NULL (ES from a random day, 10 runs) 2025-26: mean {np.nanmean(nulls):+.3f}R, max {np.nanmax(nulls):+.3f}R -> real beats {beat:.0%}")
        alive = bool(fin and fin["R"] > 0 and fin["t"] >= 2 and beat >= 0.95)
        say(f"VERDICT ({nm}): {'ALIVE' if alive else 'NOT ALIVE'}")

    say("\n## STAGE 5  H-01 (2 closes below 1 -> candle 3 expansion), NQ, by period: event vs all candles 3 (bp)")
    for p, a, b in PER:
        ev, bs = [], []
        for i in range(1, len(days)):
            if a <= days[i].year <= b: e1, b1 = h01(NQ[days[i]], ES[days[i]]); ev += e1; bs += b1
        ev, bs = np.array(ev) * 1e4, np.array(bs) * 1e4
        t = (ev.mean() - bs.mean()) / (ev.std(ddof=1) / np.sqrt(len(ev)) + 1e-12) if len(ev) > 10 else np.nan
        say(f"   {p}: events {len(ev)} mean {ev.mean() if len(ev) else np.nan:+.2f} bp | baseline {len(bs)} mean {bs.mean() if len(bs) else np.nan:+.2f} bp | t {t:+.1f}")
    open(os.path.join(H, "ictq_results.txt"), "w").write("\n".join(OUT) + "\n")
