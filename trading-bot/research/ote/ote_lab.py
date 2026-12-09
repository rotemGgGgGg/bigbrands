"""OTE LAB - the "Golden OTE 3-step" model (YouTube, $300K-in-5-months prop trader) and the CONG chart (user, 02.12.2026),
made mechanical and judged by the RDM standard (loop/battery.py). Everything below is fixed BEFORE the run.

THE MODEL AS HE STATES IT
  1 BIAS / DRAW   trade with the higher-time-frame flow ("if we're dumping on the daily, why look for longs").
  2 VALID RANGE   a swing leg whose origin rejected something important (swept liquidity / a key level / key time).
  3 PDA IN THE OTE an UNMITIGATED PD array (15m / 1h fair value gap, 15m order block) sits on the 0.62 / 0.705 / 0.79 of
                  that leg. Entry = a limit AT the fib level (never at the PDA), stop at the leg's origin, fixed 3-5R or the
                  leg's end ("internal high"). Max 3 trades a day, stop after a win. Mostly Asia, also London / NY.
MECHANICAL VERSION (NQ, 1-minute data, 5-minute swings)
  swings      5-min pivot: high (low) is the max (min) of 3 bars each side; usable only once confirmed (no look-ahead).
  leg (long)  a confirmed pivot low L, then a confirmed pivot high H after it, no lower low in between,
              H - L >= 0.15 x the 20-day average session range. Shorts mirror everything.
  bias        LONG only if yesterday's RTH close > its 20-day average (SHORT only if below).
  valid       L swept liquidity: below the previous pivot low of the session, yesterday's session low, or (after 03:00)
              the Asia (18:00-03:00) low.
  PDA (grid)  FVG15 | FVG60 | OB15 | ANY of the three; a fib level is ALIGNED if it lies inside a PDA zone (+-1 pt) that
              formed inside the leg and was not traded back into before the leg high. Several aligned -> the one nearest
              0.705. None aligned -> no trade (that is step 3).
  entry       limit at the aligned level, live from the leg's confirmation until a new high above H, a break of L or the
              session end; filled only when a 1-min low trades 1 tick THROUGH it.
  stop        1 tick beyond L (his "stop at this low"); skipped if the stop is < 0.1 % of price (round 49).
  target      (grid) 3R | 4R | H (the leg's end, his internal high).  End: 16:55 NY close.
  stop/target in the same minute -> stop; in the fill minute only the stop counts. One position at a time,
  max 3 trades a day, no new trade after a winning one that day. Cost 1.0 pt NQ (0.5 ES) per round trip.
CHOICE on 2012-19 among the 12 cells (PDA x target), session ALL. Then the battery on 2012-26 with:
  control (T4) = the same legs traded at the 0.705 when NO PDA is aligned (is step 3 worth anything?),
  late (T6)    = market entry at the open of the minute after the touch, sister = ES.
Also printed: by session (Asia 18-03 / London 03-08 / NY 08-16:55), no-bias and no-validity versions (what each step adds),
his numbers (win %, average R, R per year) next to ours.

CONG BLOCK (the user's chart): the same legs and fibs, but the PDA = a CONFLUENCE of levels within 6 pts of the fib:
yesterday's RTH POC, the session VWAP (from 18:00), yesterday's high / low. >= 2 levels at the fib -> aligned.
(GEX call wall: no 15-year history, left out.) Targets 3R | H | 2R, chosen on 2012-19; control = no level at the fib.
    python ote\\ote_lab.py      (~10-30 min) -> ote\\ote_lab_results.txt + ote\\ote_trades_golden.csv / _cong.csv (every trade)
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "loop"))
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1600, END, LDN, NYS = J(9, 30), J(16, 0), J(16, 55), J(3, 0), J(8, 0)
TICK, K = 0.25, 3
FIBS = (0.62, 0.705, 0.79)


def bars(s, m):
    n = 1380 // m; o = s["o"][: n * m].reshape(n, m)[:, 0]; c = s["c"][: n * m].reshape(n, m)[:, -1]
    return o, s["h"][: n * m].reshape(n, m).max(1), s["l"][: n * m].reshape(n, m).min(1), c


def fvgs(s, m, side):
    """fair value gaps on m-minute bars: (zone lo, zone hi, minute the gap is complete)"""
    o, h, l, c = bars(s, m); out = []
    for i in range(2, len(o)):
        if side == 1 and l[i] > h[i - 2]: out.append((h[i - 2], l[i], (i + 1) * m))
        if side == -1 and h[i] < l[i - 2]: out.append((h[i], l[i - 2], (i + 1) * m))
    return out


def obs(s, m, side):
    """order block: the last opposite candle before a candle that closes beyond its far side"""
    o, h, l, c = bars(s, m); out = []
    for i in range(1, len(o)):
        j = i - 1
        if side == 1 and c[j] < o[j] and c[i] > h[j]: out.append((l[j], h[j], (i + 1) * m))
        if side == -1 and c[j] > o[j] and c[i] < l[j]: out.append((l[j], h[j], (i + 1) * m))
    return out


def day_info(S):
    """per session: bias (+1/-1), 20-day avg range, prev session low/high, prev RTH POC, session VWAP path"""
    info = []
    for i, s in enumerate(S):
        if i < 21: info.append(None); continue
        rth = [float(S[j]["c"][C1600 - 1]) for j in range(i - 21, i)]; bias = 1 if rth[-1] > np.mean(rth[:-1]) else -1
        rng = np.mean([float(S[j]["h"].max() - S[j]["l"].min()) for j in range(i - 20, i)])
        p = S[i - 1]; ph, pl = float(p["h"].max()), float(p["l"].min())
        seg = slice(O930, C1600); px = np.round(p["c"][seg] * 4) / 4; vv = p["v"][seg] if p["v"][seg].sum() > 0 else np.ones(C1600 - O930)
        u, inv = np.unique(px, return_inverse=True); poc = float(u[np.argmax(np.bincount(inv, weights=vv))])
        tp = (s["h"] + s["l"] + s["c"]) / 3; v = s["v"] if s["v"].sum() > 0 else np.ones(1380)
        vwap = np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1e-9)
        info.append(dict(bias=bias, rng=rng, ph=ph, pl=pl, poc=poc, vwap=vwap))
    return info


def legs(s, side, minleg):
    """confirmed 5-min legs for one side: (L, H, iL, iH, confirm minute, valid)"""
    o, h, l, c = bars(s, 5); n = len(o); out = []; lastp = None
    asia_lo, asia_hi = float(s["l"][:LDN].min()), float(s["h"][:LDN].max())
    piv_lo = [i for i in range(K, n - K) if l[i] == l[i - K:i + K + 1].min()]
    piv_hi = [i for i in range(K, n - K) if h[i] == h[i - K:i + K + 1].max()]
    A, Bp = (piv_lo, piv_hi) if side == 1 else (piv_hi, piv_lo)
    for a in A:
        nxt = [b for b in Bp if b > a]
        if not nxt: continue
        b = nxt[0]
        if side == 1 and l[a:b + 1].min() < l[a]: continue
        if side == -1 and h[a:b + 1].max() > h[a]: continue
        Lp, Hp = (float(l[a]), float(h[b])) if side == 1 else (float(h[a]), float(l[b]))
        if abs(Hp - Lp) < minleg: continue
        prevs = [x for x in A if x < a]
        prev = (l[prevs[-1]] if side == 1 else h[prevs[-1]]) if prevs else None
        out.append(dict(L=Lp, H=Hp, iL=a * 5, iH=b * 5, conf=(b + K + 1) * 5, prev=prev,
                        aside=(asia_lo if side == 1 else asia_hi) if a * 5 >= LDN else None))
    return out


def run(S, info, pda, tgt, cost, late=0, control=False, use_bias=True, use_valid=True, conf_mode=False):
    """-> trades (date, gross return, cost return, R, session tag)"""
    T = []
    for i, s in enumerate(S):
        I = info[i]
        if I is None: continue
        day_n, won, busy_until = 0, False, -1
        cand = []
        for side in ((I["bias"],) if use_bias else (1, -1)):
            Z = {"FVG15": fvgs(s, 15, side), "FVG60": fvgs(s, 60, side), "OB15": obs(s, 15, side)}
            for g in legs(s, side, 0.15 * I["rng"]):
                cand.append((g["conf"], side, g, Z))
        cand.sort(key=lambda x: x[0])
        for conf, side, g, Z in cand:
            if day_n >= 3 or won or conf <= busy_until or conf >= END: continue
            L, Hh = g["L"], g["H"]
            if use_valid:
                swept = [x for x in (g["prev"], I["pl"] if side == 1 else I["ph"], g["aside"]) if x is not None]
                if not any((L < x) if side == 1 else (L > x) for x in swept): continue
            lev = {f: Hh - side * f * abs(Hh - L) for f in FIBS}
            if conf_mode:
                refs = [I["poc"], float(I["vwap"][max(0, conf - 1)]), I["ph"], I["pl"]]
                al = [f for f in FIBS if sum(abs(lev[f] - r) <= 0.015 * I["rng"] for r in refs) >= 2]   # 6 pts at a ~400-pt 2026 range, scaled
            else:
                zones = [z for k in (("FVG15", "FVG60", "OB15") if pda == "ANY" else (pda,)) for z in Z[k]
                         if g["iL"] <= z[2] <= g["iH"] + 5]
                fresh = []
                for lo, hi, t0 in zones:                      # unmitigated: not traded back into before the leg high
                    seg = s["l"][t0:g["iH"] + 5] if side == 1 else s["h"][t0:g["iH"] + 5]
                    touched = len(seg) and ((seg.min() <= hi) if side == 1 else (seg.max() >= lo))
                    if not touched: fresh.append((lo, hi))
                al = [f for f in FIBS if any(lo - 1 <= lev[f] <= hi + 1 for lo, hi in fresh)]
            if control:
                if al: continue
                f = 0.705
            else:
                if not al: continue
                f = min(al, key=lambda x: abs(x - 0.705))
            px, stop = lev[f], L - side * TICK
            risk = abs(px - stop)
            if risk < 0.001 * px: continue
            target = {"3R": px + side * 3 * risk, "4R": px + side * 4 * risk, "2R": px + side * 2 * risk, "H": Hh}[tgt]
            fill = None
            for m in range(conf, END):
                if (s["h"][m] > Hh) if side == 1 else (s["l"][m] < Hh): break
                if (s["l"][m] < L) if side == 1 else (s["h"][m] > L): break
                if (s["l"][m] <= px - TICK) if side == 1 else (s["h"][m] >= px + TICK): fill = m; break
            if fill is None: continue
            e = px
            if late:
                if fill + 1 >= END: continue
                e = float(s["o"][fill + 1]); fill += 1
                if (e <= stop) if side == 1 else (e >= stop): continue
            res, xm = None, END
            for m in range(fill, END):
                if (s["l"][m] <= stop) if side == 1 else (s["h"][m] >= stop): res, xm = stop - e if side == 1 else e - stop, m; break
                if m > fill and ((s["h"][m] >= target) if side == 1 else (s["l"][m] <= target)): res, xm = abs(target - e), m; break
            if res is None: res = (float(s["c"][END]) - e) * side
            tag = "Asia" if fill < LDN else "London" if fill < NYS else "NY"
            T.append((s["d"], res / e, cost / e, res / risk, tag, cost / risk, fill, side, f, e, stop, target))
            day_n += 1; won = won or res > 0; busy_until = xm
    return T


def st(T, a=2012, b=2026):
    x = [t for t in T if a <= t[0].year <= b]
    if len(x) < 2: return dict(n=len(x), win=np.nan, R=np.nan, bp=np.nan, t=np.nan, Ry=np.nan)
    net = np.array([t[1] - t[2] for t in x]); Rn = np.array([t[3] - t[5] for t in x])
    yrs = max(1, b - a + 1)
    return dict(n=len(x), win=100 * np.mean(net > 0), R=Rn.mean(), bp=1e4 * net.mean(), t=net.mean() / net.std(ddof=1) * np.sqrt(len(net)), Ry=Rn.sum() / yrs)


def line(nm, x): return f"  {nm:26} n {x['n']:5d} | win {x['win']:4.1f}% | avg {x['R']:+.3f}R ({x['bp']:+5.1f} bp) | {x['Ry']:+6.1f} R/yr | t {x['t']:+5.2f}"


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); I = day_info(S)
    dfr_zones.SYMBOL = "ES"
    try: SE = dfr_zones.load(); IE = day_info(SE)
    except Exception as ex: SE, IE = None, None; say(f"(ES not available: {type(ex).__name__})")
    dfr_zones.SYMBOL = "NQ"
    say(f"OTE LAB - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | 'Golden OTE 3-step' made mechanical | cost 1 pt\n")
    for block, conf_mode, pdas, tgts in (("GOLDEN OTE 3-STEP", False, ("FVG15", "FVG60", "OB15", "ANY"), ("3R", "4R", "H")),
                                         ("CONG CONFLUENCE (POC / VWAP / PDH / PDL at the fib)", True, ("LVL",), ("3R", "H", "2R"))):
        say(f"=== {block} ===")
        say("CHOICE on 2012-19 (highest t, n >= 100):")
        cells = {}
        for pda in pdas:
            for tg in tgts:
                T = run(S, I, pda, tg, 1.0, conf_mode=conf_mode); x = st(T, 2012, 2019); cells[(pda, tg)] = (x, T)
                say(line(f"{pda} / {tg}", x))
        ok = {k: v for k, v in cells.items() if v[0]["n"] >= 100 and np.isfinite(v[0]["t"])}
        if not ok: say("  no cell with 100 trades in 2012-19 -> DEAD\n"); continue
        pick = max(ok, key=lambda k: ok[k][0]["t"]); pda, tg = pick; T = cells[pick][1]
        say(f"\nCHOSEN: {pda} / {tg}")
        hm = lambda m: f"{(m + 18 * 60) // 60 % 24:02d}:{m % 60:02d}"
        with open(os.path.join(H, f"ote_trades_{'cong' if conf_mode else 'golden'}.csv"), "w", encoding="utf-8") as fh:
            fh.write("session_date,fill_time_NY,side,fib,entry,stop,target,R_after_cost,session\n")
            for t in T: fh.write(f"{t[0].date()},{hm(t[6])},{'long' if t[7] == 1 else 'short'},{t[8]},{t[9]:.2f},{t[10]:.2f},{t[11]:.2f},{t[3] - t[5]:+.3f},{t[4]}\n")
        say(line("2012-19 (choice)", st(T, 2012, 2019))); say(line("2020-26 (judge)", st(T, 2020, 2026))); say(line("2012-26", st(T)))
        for y0, y1 in ((2024, 2024), (2025, 2025), (2026, 2026)): say(line(f"{y0}", st(T, y0, y1)))
        for tag in ("Asia", "London", "NY"): say(line(f"session {tag}", st([t for t in T if t[4] == tag])))
        say(line("without the bias step", st(run(S, I, pda, tg, 1.0, use_bias=False, conf_mode=conf_mode))))
        say(line("without the valid-range step", st(run(S, I, pda, tg, 1.0, use_valid=False, conf_mode=conf_mode))))
        say(line("step 3 missing (0.705, no PDA)", st(run(S, I, pda, tg, 1.0, control=True, conf_mode=conf_mode))))
        def make(data="main", cost_mult=1.0, late=0, control=False):
            SS, II, c = (S, I, 1.0) if data == "main" else (SE, IE, 0.5)
            if SS is None: return []
            return [(t[0], t[1], t[2]) for t in run(SS, II, pda, tg, c * cost_mult, late=late, control=control, conf_mode=conf_mode)]
        say("\nBATTERY (the RDM standard):")
        B.run(f"{block} {pda}/{tg}", make, sister=SE is not None, say=say); say("")
    open(os.path.join(H, "ote_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
