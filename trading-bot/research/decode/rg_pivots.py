"""rg_trades1 decoding, step 4: the KILLZONE LINES (killzone high / low drawn as levels, extended until price breaks them -
the AS.H / LO.L / NYAM.L / NYL.H ... labels on his charts). Two parts, run once:
    python decode\\rg_pivots.py      -> decode\\rg_pivots.md

Killzones (New York time, the common indicator defaults): AS Asia 20:00-00:00 · LO London 02:00-05:00 ·
NYAM 09:30-11:00 · NYL NY lunch 12:00-13:00 · NYPM 13:30-16:00. Each one leaves a high and a low line when it ends;
a line is live until price trades through it (the sweep), for up to 24 hours.

A. HIS TRADES: for each dated trade (rg_trades.csv), which killzone line(s) were swept in the 30 minutes before his entry.
B. THE RULE, NQ 2011-2026, per killzone (high and low pooled), fixed before the run:
   the first sweep of a live line -> wait up to 15 one-minute bars for a close back on the other side of the line (the
   soup) -> enter at that close, against the sweep. Stop = the sweep's extreme +/- 2 ticks (skip if under 3 points or
   over 0.5 ATR). Target 3R and 5R, each reported; time exit 120 minutes. Cost 0.87 points.
   Controls: TWINS = the same engine on the same lines moved up and down by 0.25 ATR (a line that is not a killzone
   line); COIN = the same trades with the side chosen by a fair coin (exact expectation).
   PASS (judged on 5R): mean net R > 0 in all three periods (2011-19, 2020-22, 2023-26), t >= 2.5, and >= +0.10R above
   both the twins and the coin. Otherwise the line is not the edge."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "hodlod")); sys.path.insert(0, H)
import hodlod as S1

KZ = {"AS": (20 * 60, 24 * 60), "LO": (2 * 60, 5 * 60), "NYAM": (9 * 60 + 30, 11 * 60), "NYL": (12 * 60, 13 * 60), "NYPM": (13 * 60 + 30, 16 * 60)}
TICK, COST, HOLD, LIVE = 0.25, 0.87, 120, 1380
PERS = [("2011-19", 2011, 2019), ("2020-22", 2020, 2022), ("2023-26", 2023, 2100)]
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def smin(clock):
    return (clock - 1080) % 1440                                  # NY clock minute -> session minute (18:00 = 0)


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


# ------------------------------------------------------------------ A: his trades
def part_a():
    import rg_context as RC
    NQ = RC.load("NQ"); T = pd.read_csv(os.path.join(H, "rg_trades.csv")).rename(columns={"from": "t0"})
    say("## A. His trades: killzone lines swept in the 30 minutes before entry")
    say("| id | date | side | entry (rebuilt) | lines swept before entry (minutes before) |"); say("|---|---|---|---|---|")
    for r in T.itertuples():
        side = 1 if r.side == "long" else -1; day = pd.Timestamp(r.date)
        hm = lambda s: pd.Timedelta(hours=int(s[:2]), minutes=int(s[3:]))
        w = NQ[(NQ.index >= day + hm(r.t0)) & (NQ.index <= day + hm(r.to))]
        if not len(w): continue
        if pd.notna(r.entry):
            hit = w[(w.l <= r.entry) & (w.h >= r.entry)]; et = hit.index[0] if len(hit) else w.index[0]
        else:
            et = (w.l.idxmin() if side == 1 else w.h.idxmax()) + pd.Timedelta(minutes=1)
        found = []
        for back in range(0, 5):                                  # killzones that ended in the 4 days before entry (Friday's lines on Monday)
            base = (et - pd.Timedelta(days=back)).normalize()
            for k, (a, b) in KZ.items():
                st, en = base + pd.Timedelta(minutes=a), base + pd.Timedelta(minutes=b)
                if en > et or en < et - pd.Timedelta(days=4): continue      # a line lives until price breaks it
                z = NQ[(NQ.index >= st) & (NQ.index < en)]
                if len(z) < 10: continue
                for lab, lvl, up in ((f"{k}.H", z.h.max(), True), (f"{k}.L", z.l.min(), False)):
                    after = NQ[(NQ.index >= en) & (NQ.index <= et)]
                    br = after[(after.h > lvl) if up else (after.l < lvl)]
                    if len(br) and br.index[0] >= et - pd.Timedelta(minutes=30):
                        found.append(f"{lab}{' (' + base.strftime('%a') + ')' if base < day - pd.Timedelta(hours=6) else ''} {int((et - br.index[0]).total_seconds() // 60)}m")
        say(f"| {r.id} | {r.date} | {r.side} | {et:%H:%M} | {', '.join(found) or 'none'} |")
    say()


# ------------------------------------------------------------------ B: the rule over 15 years
def part_b():
    D = S1.load("NQ"); N = S1.N
    Hf, Lf, Cf = D["H"].ravel(), D["L"].ravel(), D["C"].ravel()
    res = {k: {"real": [], "twin": [], "coin": []} for k in KZ}

    def run(s, k, lvl, up, g_end, bucket, coin_bucket=None):
        stop_at = min(g_end + LIVE, len(Hf) - HOLD - 20)
        if g_end >= stop_at: return
        seg = Hf[g_end:stop_at] > lvl if up else Lf[g_end:stop_at] < lvl
        if not seg.any(): return
        j = g_end + int(seg.argmax()); sj = j // N
        if not D["valid"][sj] or not np.isfinite(D["atr"][sj]) or D["per"][sj] < 0: return
        side = -1 if up else 1
        for i in range(j, j + 15):                                # the close back on the other side (the soup)
            if (up and Cf[i] < lvl) or (not up and Cf[i] > lvl): break
        else: return
        ext = Hf[j:i + 1].max() if up else Lf[j:i + 1].min()
        e = Cf[i]; dist = abs(e - (ext - side * 2 * TICK))
        if dist < 3 or dist > 0.5 * D["atr"][sj]: return
        y = D["d"][sj].year; p = next(q for q, (_, a, b) in enumerate(PERS) if a <= y <= b)
        out = {}
        for sd in (side, -side):
            st = e - sd * dist
            for R_ in (3, 5):
                tg = e + sd * R_ * dist; r = None
                for t in range(i + 1, i + 1 + HOLD):
                    if (sd == 1 and Lf[t] <= st) or (sd == -1 and Hf[t] >= st): r = -1.0; break
                    if (sd == 1 and Hf[t] >= tg) or (sd == -1 and Lf[t] <= tg): r = float(R_); break
                if r is None: r = sd * (Cf[i + HOLD] - e) / dist
                out[(sd == side, R_)] = r - COST / dist
        bucket.append((p, out[(True, 3)], out[(True, 5)]))
        if coin_bucket is not None:
            coin_bucket.append((p, (out[(True, 3)] + out[(False, 3)]) / 2, (out[(True, 5)] + out[(False, 5)]) / 2))

    days = [s for s in range(1, len(D["C"])) if D["d"][s].year >= 2011]
    for s in days:
        atr = D["atr"][s]
        if not np.isfinite(atr): continue
        for k, (a, b) in KZ.items():
            ga, gb = s * N + smin(a), s * N + (smin(b - 1) + 1)
            if gb <= ga or smin(a) >= N or smin(b - 1) >= N: continue
            hi, lo = Hf[ga:gb].max(), Lf[ga:gb].min()
            run(s, k, hi, True, gb, res[k]["real"], res[k]["coin"]); run(s, k, lo, False, gb, res[k]["real"], res[k]["coin"])
            for sh in (-0.25, 0.25):
                run(s, k, hi + sh * atr, True, gb, res[k]["twin"]); run(s, k, lo + sh * atr, False, gb, res[k]["twin"])
    say("## B. Sweep of a killzone line + close back -> trade against the sweep (NQ 2011-2026, net R, 5R judged)")
    verdict = []
    for k in KZ:
        A = {n: np.array(v, float).reshape(-1, 3) for n, v in res[k].items()}
        a, t_, c = A["real"], A["twin"], A["coin"]
        say(f"**{k} lines** ({KZ[k][0] // 60:02d}:{KZ[k][0] % 60:02d}-{KZ[k][1] // 60 % 24:02d}:{KZ[k][1] % 60:02d})")
        say("| | trades | 3R mean | 5R mean | 5R t | 5R " + " | 5R ".join(p for p, _, _ in PERS) + " |"); say("|---|---|---|---|---|---|---|---|")
        for nm, x in (("killzone line", a), ("twins (line +-0.25 ATR)", t_), ("coin side", c)):
            if not len(x): say(f"| {nm} | 0 | | | | | | |"); continue
            say(f"| {nm} | {len(x)} | {x[:, 1].mean():+.3f} | {x[:, 2].mean():+.3f} | {tstat(x[:, 2]):+.2f} | " +
                " | ".join(f"{x[x[:, 0] == p, 2].mean():+.3f}" if (x[:, 0] == p).any() else "-" for p in range(3)) + " |")
        ok = (len(a) > 0 and all((a[:, 0] == p).any() and a[a[:, 0] == p, 2].mean() > 0 for p in range(3)) and tstat(a[:, 2]) >= 2.5
              and a[:, 2].mean() - t_[:, 2].mean() >= 0.10 and a[:, 2].mean() - c[:, 2].mean() >= 0.10)
        verdict.append((k, ok)); say(f"\n**{k}: {'PASS' if ok else 'FAIL'}**"); say()
    say("## סיכום")
    for k, ok in verdict: say(f"- קווי {k}: {'עבר: סוויפ של הקו והיפוך נותן יתרון מעל קו מוזז ומעל מטבע' if ok else 'נכשל: הקו לא נותן יתרון מעל קו מוזז או מטבע'}")


if __name__ == "__main__":
    say("# rg_trades1 step 4 — killzone lines (run once; rules in the docstring)"); say()
    part_a(); part_b()
    open(os.path.join(H, "rg_pivots.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
