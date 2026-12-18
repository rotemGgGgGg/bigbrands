"""rg_trades1 decoding, step 5: CONFLUENCE - his tools together, not one by one. Run once.
    python decode\\rg_confluence.py     -> decode\\rg_confluence.md

Base event (the soup), NQ 2011-2026, any time of day: price takes out the low (high) of the previous 60 minutes, and within
15 one-minute bars a bar closes back above (below) that level -> enter at that close, AGAINST the sweep. Stop = the sweep's
extreme +/- 2 ticks (skip under 3 points or over 0.5 ATR). Target 3R, time exit 120 minutes, cost 0.87 points.
One event per 15 minutes. Coin = the same trades with a fair-coin side (exact expectation).

Seven confluences are scored on every event (only data up to the entry minute):
  time    within 5 minutes of a Quarterly-Theory mark (every 45 minutes from 18:00: 18:00, 18:45 ... 03:00, 09:00, 09:45 ...)
  line    the sweep also broke a live killzone line (AS 20-00, LO 02-05, NYAM 09:30-11, NY lunch 12-13, NYPM 13:30-16)
  lunch   ... and that line was a NY-lunch line (reported as its own confluence because it was asked for)
  fvg     the entry price is inside a 1-minute fair value gap in the trade's direction formed in the last 15 minutes
  smt     NQ made the new 60-minute low (high) and ES did not, over the same minutes
  pd      long below the middle of yesterday's RTH range / short above it (discount / premium)
  target  a live killzone line or the true day open (00:00) lies 3R-8R away in the trade's direction (a draw on liquidity)
Score = how many of the seven are true.

PASS (fixed before the run): events with score >= 4 beat events with score <= 1 by >= 0.15R (Welch t >= 2.5), are
positive in all three periods (2011-19, 2020-22, 2023-26), and beat their coin side by >= 0.10R. The table of every pair
of confluences is reported so that a strong combination is visible - as a lead for a new pre-registered test, not a pass."""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "hodlod"))
import hodlod as S1

N = S1.N; TICK, COST, HOLD, RT = 0.25, 0.87, 120, 3.0
KZ = {"AS": (20 * 60, 24 * 60), "LO": (2 * 60, 5 * 60), "NYAM": (9 * 60 + 30, 11 * 60), "NYL": (12 * 60, 13 * 60), "NYPM": (13 * 60 + 30, 16 * 60)}
FEAT = ["time", "line", "lunch", "fvg", "smt", "pd", "target"]
PERS = [("2011-19", 2011, 2019), ("2020-22", 2020, 2022), ("2023-26", 2023, 2100)]
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def smin(clock): return (clock - 1080) % 1440


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


def main():
    D = S1.load("NQ")
    try: E = S1.load("ES")
    except FileNotFoundError: E = None
    Hf, Lf, Cf, Of = (D[k].ravel() for k in ("H", "L", "C", "O")); NS = len(D["C"])
    if E is not None:
        eidx = {d: s for s, d in enumerate(E["d"])}
        EH = np.full_like(Hf, np.nan); EL = np.full_like(Lf, np.nan)
        for s, d in enumerate(D["d"]):
            if d in eidx: EH[s * N:(s + 1) * N] = E["H"][eidx[d]]; EL[s * N:(s + 1) * N] = E["L"][eidx[d]]
    # ---- killzone lines and the true day open, with the minute each is broken
    lines = []                                                       # (start, level, is_high, kind, broken_at)
    for s in range(NS):
        for k, (a, b) in KZ.items():
            ga, gb = s * N + smin(a), s * N + smin(b - 1) + 1
            if gb <= ga: continue
            for lvl, up in ((Hf[ga:gb].max(), True), (Lf[ga:gb].min(), False)):
                seg = Hf[gb:gb + 4 * N] > lvl if up else Lf[gb:gb + 4 * N] < lvl
                lines.append((gb, lvl, up, k, gb + int(seg.argmax()) if seg.any() else 10 ** 12))
        g0 = s * N + 360; tdo = Of[g0]                               # 00:00 true day open: a target level from 00:01
        segu = Hf[g0 + 1:g0 + N] >= tdo; segd = Lf[g0 + 1:g0 + N] <= tdo
        lines.append((g0 + 1, tdo, True, "TDO", g0 + 1 + int(segu.argmax()) if segu.any() else 10 ** 12))
        lines.append((g0 + 1, tdo, False, "TDO", g0 + 1 + int(segd.argmax()) if segd.any() else 10 ** 12))
    L_ = pd.DataFrame(lines, columns=["start", "lvl", "up", "kind", "brk"]).sort_values("start").reset_index(drop=True)
    Ls = L_.start.values
    lo60 = pd.Series(Lf).rolling(60).min().shift(1).values; hi60 = pd.Series(Hf).rolling(60).max().shift(1).values
    if E is not None:
        elo60 = pd.Series(EL).rolling(60).min().shift(1).values; ehi60 = pd.Series(EH).rolling(60).max().shift(1).values
    rows = []; nxt = 0
    cand = np.flatnonzero((Lf < lo60) | (Hf > hi60))
    for g in cand:
        if g < nxt: continue
        s = g // N; m = g % N
        if s < 2 or not D["valid"][s] or not np.isfinite(D["atr"][s]) or D["d"][s].year < 2011 or m > N - HOLD - 20: continue
        for up in ((Hf[g] > hi60[g],) if not (Lf[g] < lo60[g]) else (False,)):
            lvl = hi60[g] if up else lo60[g]; side = -1 if up else 1
            i = None
            for k in range(g, g + 15):
                if (up and Cf[k] < lvl) or (not up and Cf[k] > lvl): i = k; break
            if i is None: continue
            ext = Hf[g:i + 1].max() if up else Lf[g:i + 1].min()
            e = Cf[i]; dist = abs(e - (ext - side * 2 * TICK))
            if dist < 3 or dist > 0.5 * D["atr"][s]: continue
            nxt = i + 15
            out = {}
            for sd in (side, -side):
                st, tg = e - sd * dist, e + sd * RT * dist; r = None
                for t in range(i + 1, i + 1 + HOLD):
                    if (sd == 1 and Lf[t] <= st) or (sd == -1 and Hf[t] >= st): r = -1.0; break
                    if (sd == 1 and Hf[t] >= tg) or (sd == -1 and Lf[t] <= tg): r = RT; break
                if r is None: r = sd * (Cf[i + HOLD] - e) / dist
                out[sd == side] = r - COST / dist
            mi = i % N
            f = {}
            f["time"] = min(mi % 45, 45 - mi % 45) <= 5
            a0, a1 = np.searchsorted(Ls, g - 4 * N), np.searchsorted(Ls, i, side="right")
            W = L_.iloc[a0:a1]; W = W[W.kind != "TDO"]
            hit = W[(W.up == up) & (W.brk >= g) & (W.brk <= i)]
            f["line"] = len(hit) > 0; f["lunch"] = bool((hit.kind == "NYL").any())
            gap = False
            for k in range(max(i - 15, 2), i + 1):
                if side == 1 and Lf[k] > Hf[k - 2] and Hf[k - 2] - 0.5 <= e <= Lf[k] + 0.5: gap = True; break
                if side == -1 and Hf[k] < Lf[k - 2] and Hf[k] - 0.5 <= e <= Lf[k - 2] + 0.5: gap = True; break
            f["fvg"] = gap
            if E is not None and np.isfinite(EL[g]) and np.isfinite(elo60[g]):
                f["smt"] = bool((not up and EL[g:i + 1].min() >= elo60[g]) or (up and EH[g:i + 1].max() <= ehi60[g]))
            else: f["smt"] = False
            mid = (D["rhi"][s - 1] + D["rlo"][s - 1]) / 2; f["pd"] = (side == 1 and e < mid) or (side == -1 and e > mid)
            T_ = L_.iloc[np.searchsorted(Ls, g - 4 * N):np.searchsorted(Ls, i, side="right")]
            live = T_[(T_.brk > i) & (T_.up == (side == 1))]
            d_ = (live.lvl.values - e) * side
            f["target"] = bool(((d_ >= 3 * dist) & (d_ <= 8 * dist)).any())
            y = D["d"][s].year; p = next(q for q, (_, a, b) in enumerate(PERS) if a <= y <= b)
            rows.append(dict(p=p, R=out[True], coin=(out[True] + out[False]) / 2, **{k: int(v) for k, v in f.items()}))
    T = pd.DataFrame(rows); T["score"] = T[FEAT].sum(axis=1)
    say("# rg_trades1 step 5 — confluence: his tools together (run once; rules in the docstring)")
    say(f"{len(T):,} soup events on NQ 2011-2026. 3R target, net R per trade; coin = the same trades with a random side.")
    say()
    say("## How often each confluence is present, and the trade with / without it")
    say("| confluence | % of events | mean R with | mean R without | coin with |"); say("|---|---|---|---|---|")
    for k in FEAT:
        w, wo = T[T[k] == 1], T[T[k] == 0]
        say(f"| {k} | {100 * T[k].mean():.1f} | {w.R.mean():+.3f} (n {len(w)}) | {wo.R.mean():+.3f} | {w.coin.mean():+.3f} |")
    say()
    say("## By score (how many confluences at once) — the dose test")
    say("| score | trades | mean R | t | coin | " + " | ".join(p for p, _, _ in PERS) + " |"); say("|---|---|---|---|---|---|---|---|")
    for sc in range(0, 8):
        g = T[T.score == sc]
        if not len(g): continue
        say(f"| {sc} | {len(g)} | {g.R.mean():+.3f} | {tstat(g.R):+.2f} | {g.coin.mean():+.3f} | " +
            " | ".join(f"{g[g.p == p].R.mean():+.3f}" if (g.p == p).any() else "-" for p in range(3)) + " |")
    say()
    say("## Every pair of confluences (both present) — leads only, 21 pairs, so ~1 looks good by luck")
    say("| pair | trades | mean R | t | coin | above coin |"); say("|---|---|---|---|---|---|")
    pr = []
    for a, b in itertools.combinations(FEAT, 2):
        g = T[(T[a] == 1) & (T[b] == 1)]
        if len(g) >= 30: pr.append((tstat(g.R), a, b, len(g), g.R.mean(), g.coin.mean()))
    for t_, a, b, n, m_, c_ in sorted(pr, reverse=True): say(f"| {a} + {b} | {n} | {m_:+.3f} | {t_:+.2f} | {c_:+.3f} | {m_ - c_:+.3f} |")
    say()
    hi, lo = T[T.score >= 4], T[T.score <= 1]
    diff = hi.R.mean() - lo.R.mean() if len(hi) and len(lo) else np.nan
    tw = diff / np.sqrt(hi.R.var(ddof=1) / len(hi) + lo.R.var(ddof=1) / len(lo)) if len(hi) > 1 and len(lo) > 1 else 0.0
    ok = (len(hi) > 0 and diff >= 0.15 and tw >= 2.5 and all((hi.p == p).any() and hi[hi.p == p].R.mean() > 0 for p in range(3))
          and hi.R.mean() - hi.coin.mean() >= 0.10)
    say(f"**Dose test: score >= 4 ({len(hi)} trades, {hi.R.mean():+.3f}R) vs score <= 1 ({len(lo)} trades, {lo.R.mean():+.3f}R): "
        f"difference {diff:+.3f}R, t {tw:+.2f} -> {'PASS' if ok else 'FAIL'}**")
    say()
    say("## סיכום")
    say("- " + ("ככל שיש יותר חיבורים ביחד, העסקה טובה יותר באופן מובהק ועקבי: החיבור שלו אמיתי." if ok else
                "גם כשהכלים מחוברים יחד, יותר חיבורים לא נותנים תוצאה טובה יותר באופן עקבי: החיבור לא מייצר יתרון."))
    open(os.path.join(H, "rg_confluence.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
