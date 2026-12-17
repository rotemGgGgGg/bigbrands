"""PROP BEST - the plain trade numbers of the prop_factory winners (17 Dec, Flex 50K / 100K top lists):
win rate, average trade, reward : risk, longest winning / losing streak (trades and days), worst day, by year, and the
coin-side twin. NQ 1-minute 2018-2026, cost 0.5 pt a trade (in the outcomes), $ per 1 MNQ ($2 a point).
    python pipe\\prop_best.py        -> pipe\\out\\prop_best.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.setdefault("EF_EXITS", "eliav")
import eliav_factory as EF
import eliav_match as EM
BEST = [("BRK1_15", 1, "C", 15, 40), ("BRK1_30", 0, "ABC", 20, 40), ("BRK2_60", 0, "C", 20, 40), ("BRK2_60", 0, "B", 15, 40), ("BRK1_30", 0, "ABC", 8, 55)]
WINS = {"A": ("A",), "B": ("B",), "C": ("C",), "AB": ("A", "B"), "ABC": ("A", "B", "C")}
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def streak(b):
    best = cur = 0
    for v in b: cur = cur + 1 if v else 0; best = max(best, cur)
    return best


def main():
    SNQ, SES = EM.combined("NQ"), EM.combined("ES"); orig = EF.load; EF.load = lambda mk, since=None: SNQ if mk == "NQ" else SES
    try: E, O, Bt = EF.build(quiet=True)
    finally: EF.load = orig
    nym = (E.m.values + 18 * 60) % 1440; wn = np.where(nym < 430, "A", np.where(nym < 750, "B", "C")); coin = np.random.default_rng(11).random(len(E)) < 0.5
    say(f"PROP BEST | NQ {E.d.min().date()} -> {E.d.max().date()} | $ per 1 MNQ, cost included")
    for trig, mode, wk, tg, sl in BEST:
        e = EF.EXITS.index((tg, sl, (), 0)); t = EF.TRIG.index(trig)
        sel = np.flatnonzero((E.trig.values == t) & np.isin(wn, WINS[wk])); sel = sel[np.lexsort((E.m.values[sel], E.d.values[sel]))]
        p = O[sel, mode, e] * 2.0; pc = np.where(coin[sel], O[sel, 1 - mode, e], O[sel, mode, e]) * 2.0
        d = pd.Series(p, index=pd.DatetimeIndex(E.d.values[sel])).groupby(level=0).sum(); w, l = p[p > 0], p[p <= 0]
        t_ = p.mean() / p.std(ddof=1) * np.sqrt(len(p))
        say(f"\n## {trig} {'CONT' if mode == 0 else 'REV'} | window {wk} | +{tg} / -{sl} pts, no adds")
        say(f"   trades {len(p):,} ({len(p) / d.size:.1f} a trading day, {d.size:,} days) | WIN RATE {np.mean(p > 0):.1%} | avg trade ${p.mean():+.2f} (t {t_:+.1f})")
        say(f"   avg win ${w.mean():+.2f} | avg loss ${l.mean():+.2f} | reward : risk {abs(w.mean() / l.mean()):.2f} : 1 (bracket {tg}:{sl})")
        say(f"   longest WIN streak {streak(p > 0)} trades / {streak(d.values > 0)} green days | longest LOSS streak {streak(p <= 0)} trades / {streak(d.values < 0)} red days")
        say(f"   green days {np.mean(d.values > 0):.0%} | best day ${d.max():+.0f} | worst day ${d.min():+.0f} | total ${p.sum():+,.0f} per MNQ")
        say("   by year (win rate | avg trade | total): " + " ; ".join(f"{y} {np.mean(g > 0):.0%} ${g.mean():+.1f} ${g.sum():+,.0f}" for y, g in pd.Series(p, index=pd.DatetimeIndex(E.d.values[sel])).groupby(lambda x: x.year)))
        say(f"   coin-side twin: win rate {np.mean(pc > 0):.1%} | avg trade ${pc.mean():+.2f} | longest win streak {streak(pc > 0)}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "prop_best.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
