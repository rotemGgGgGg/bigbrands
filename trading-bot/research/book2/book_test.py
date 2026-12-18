"""BOOK 2 - does the book get better with the two survivors? Run once:   python book2\\book_test.py  -> book2\\BOOK_TEST.md
The current book = The Algo v2, 8 legs (prop/algo_book.py BOOK), built exactly as prop/algo5.combine does it: equal risk
(each leg weighted by 1 / its 2012-19 daily std), book scaled to 10 % a year on its previous-60-day volatility.
New legs (book2/strange7.py, unchanged rules): DIP = NQ daily dip buyer (R spread over its 3 holding days), NYM = NY opening
momentum. Books compared: CURRENT, +DIP, +NYM, +BOTH. Costs x2 = the same with every leg's cost doubled.
PASS for a new leg (fixed before the run): the book with it has a higher Sharpe over 2012-26 AND over 2023-26, a max
drawdown no deeper than CURRENT's, and a costs-x2 Sharpe no lower than CURRENT's costs-x2."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..", "prop")
sys.path.insert(0, H); sys.path.insert(0, P)
import strange7 as S
import algo5 as A5
import algo_book as AB
A3 = A5.A3
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def series(tr, idx):
    """Daily R on the book's calendar. A trade held n days books R/n on each of its n days (entry day first)."""
    out = pd.Series(0.0, index=idx); pos = idx.searchsorted([pd.Timestamp(x["t"]).normalize() for x in tr])
    for x, p in zip(tr, pos):
        n = max(1, int(x["held"]))
        for k in range(n):
            if p + k < len(idx): out.iloc[p + k] += x["R"] / n
    return out


def dd(r):
    eq = (1 + r).cumprod(); return float((eq / eq.cummax() - 1).min())


def main():
    import dfr_zones
    print("building the current legs (several minutes) ...", flush=True)
    Sx = dfr_zones.load(); D = A5.NI.prep(Sx)
    F1 = A3.frame(A5.legs(Sx, D, 1.0)); F2 = A3.frame(A5.legs(Sx, D, 2.0))
    nq = S.load("NQ")
    new1 = {"DIP": series(S.s_dip(nq), F1.index), "NYM": series(S.s_ny_momentum(nq), F1.index)}
    S.COST["NQ"] *= 2
    new2 = {"DIP": series(S.s_dip(nq), F2.index), "NYM": series(S.s_ny_momentum(nq), F2.index)}
    S.COST["NQ"] /= 2
    for k in new1: F1[k] = new1[k]; F2[k] = new2[k]
    BOOK = AB.BOOK
    books = {"CURRENT (8 legs)": BOOK, "+DIP": BOOK + ["DIP"], "+NYM": BOOK + ["NYM"], "+BOTH": BOOK + ["DIP", "NYM"]}
    say("# Book 2 — The Algo v2 with the two survivors (run once)")
    say(f"Legs: {', '.join(BOOK)} + DIP, NYM. Equal risk, book at 10 % a year. Sharpe = annualised."); say()
    act = F1[BOOK + ["DIP", "NYM"]].where(F1[BOOK + ["DIP", "NYM"]] != 0)
    cm = act.corr(min_periods=30)
    say("## Correlation of the new legs with the book's legs (days both traded)")
    say("| | " + " | ".join(BOOK) + " |"); say("|---|" + "---|" * len(BOOK))
    for k in ("DIP", "NYM"): say(f"| {k} | " + " | ".join(f"{cm.loc[k, b]:+.2f}" if np.isfinite(cm.loc[k, b]) else "-" for b in BOOK) + " |")
    say()
    say("## Books")
    say("| book | Sharpe 2012-22 | 2023-24 | 2025-26 | 2023-26 | 2012-26 | % a year | max DD | costs x2 Sharpe |"); say("|---|---|---|---|---|---|---|---|---|")
    res = {}
    for nm, legs in books.items():
        r1 = A5.combine(F1, legs); r1 = r1[r1.index.year >= 2012]; r2 = A5.combine(F2, legs); r2 = r2[r2.index.year >= 2012]
        s = lambda a, b: A3.shp(r1, a, b)
        res[nm] = dict(all=s(2012, 2026), rec=s(2023, 2026), dd=dd(r1), c2=A3.shp(r2, 2012, 2026))
        say(f"| {nm} | {s(2012, 2022):+.2f} | {s(2023, 2024):+.2f} | {s(2025, 2026):+.2f} | {s(2023, 2026):+.2f} | {s(2012, 2026):+.2f} | "
            f"{100 * A5.ann(r1):+.1f}% | {100 * dd(r1):.1f}% | {res[nm]['c2']:+.2f} |")
    say()
    base = res["CURRENT (8 legs)"]
    say("## Verdict per new leg")
    for nm in ("+DIP", "+NYM", "+BOTH"):
        r = res[nm]; ok = r["all"] > base["all"] and r["rec"] > base["rec"] and r["dd"] >= base["dd"] and r["c2"] >= base["c2"]
        say(f"- **{nm}: {'PASS' if ok else 'FAIL'}** — Sharpe {r['all']:+.2f} vs {base['all']:+.2f}, 2023-26 {r['rec']:+.2f} vs {base['rec']:+.2f}, "
            f"max DD {100 * r['dd']:.1f}% vs {100 * base['dd']:.1f}%, costs x2 {r['c2']:+.2f} vs {base['c2']:+.2f}")
    say()
    say("## סיכום")
    for nm in ("+DIP", "+NYM", "+BOTH"):
        r = res[nm]; ok = r["all"] > base["all"] and r["rec"] > base["rec"] and r["dd"] >= base["dd"] and r["c2"] >= base["c2"]
        say(f"- {nm}: {'משפר את הספר: Sharpe גבוה יותר, DD לא עמוק יותר' if ok else 'לא משפר את הספר בכל התנאים'}")
    open(os.path.join(H, "BOOK_TEST.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
