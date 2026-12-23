"""Why does the rebuilt bot lose 55-93 times and his only 22 (v1), 0 since July 2025? News days, range width, 1H structure, bar-order optimism.
Main exit fixed beforehand: +3 / stop 60 points, stop first inside a bar. +4/60 and +3/50 are shown as checks.
Calendar: BLS (NFP, CPI, PPI, JOLTS), Census (retail sales), Federal Reserve pages, read 23 Dec 2026. ISM days are by rule (1st / 3rd trading day), not verified.
    python botnq/gap_fit.py -> botnq/gap_fit.md"""
import os, sys, numpy as np, pandas as pd
from scipy.stats import hypergeom, binom, spearmanr
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); OUT0 = []
SRC = open(os.path.join(H, "exit_fit.py"), encoding="utf8").read().split('say(f"trades {T.d.min()')[0]
SRC = SRC.replace("(1, hh[w] > hi, hi), (-1, ll[w] < lo, lo)", "(1, hh[w] >= hi, hi), (-1, ll[w] <= lo, lo)").replace("max(lv + .25, oo[k])", "max(lv, oo[k])").replace("min(lv - .25, oo[k])", "min(lv, oo[k])")
SRC = SRC.replace("dd.append((rec,", "rec.update(g0=float((px - ll[k]) if s == 1 else (hh[k] - px)), b830=float(np.max(hh[(mm >= 510) & (mm < 512)] - ll[(mm >= 510) & (mm < 512)], initial=0) / max(np.median(hh[(mm >= 480) & (mm < 510)] - ll[(mm >= 480) & (mm < 510)]), .25))); dd.append((rec,")
G_ = {"__file__": os.path.join(H, "exit_fit.py"), "__name__": "x"}; exec(SRC, G_); T, FR, GR, F, G, n, ses = (G_[k] for k in ("T", "FR", "GR", "F", "G", "n", "sv"))
def say(s=""): print(s, flush=True); OUT0.append(s)
D = lambda s: set(pd.to_datetime(s.split()))
NFP = D("2023-11-03 2023-12-08 2024-01-05 2024-02-02 2024-03-08 2024-04-05 2024-05-03 2024-06-07 2024-07-05 2024-08-02 2024-09-06 2024-10-04 2024-11-01 2024-12-06 2025-01-10 2025-02-07 2025-03-07 2025-04-04 2025-05-02 2025-06-06 2025-07-03 2025-08-01 2025-09-05 2025-11-20 2025-12-16 2026-01-09 2026-02-11 2026-03-06 2026-04-03 2026-05-08 2026-06-05 2026-07-02 2026-08-07 2026-09-04 2026-10-02 2026-11-06 2026-12-04")
CPI = D("2023-11-14 2023-12-12 2024-01-11 2024-02-13 2024-03-12 2024-04-10 2024-05-15 2024-06-12 2024-07-11 2024-08-14 2024-09-11 2024-10-10 2024-11-13 2024-12-11 2025-01-15 2025-02-12 2025-03-12 2025-04-10 2025-05-13 2025-06-11 2025-07-15 2025-08-12 2025-09-11 2025-10-24 2025-12-18 2026-01-13 2026-02-13 2026-03-11 2026-04-10 2026-05-12 2026-06-10 2026-07-14 2026-08-12 2026-09-11 2026-10-14 2026-11-10 2026-12-10")
PPI = D("2023-11-15 2023-12-13 2024-01-12 2024-02-16 2024-03-14 2024-04-11 2024-05-14 2024-06-13 2024-07-12 2024-08-13 2024-09-12 2024-10-11 2024-11-14 2024-12-12 2025-01-14 2025-02-13 2025-03-13 2025-04-11 2025-05-15 2025-06-12 2025-07-16 2025-08-14 2025-09-10 2025-11-25 2026-01-14 2026-01-30 2026-02-27 2026-03-18 2026-04-14 2026-05-13 2026-06-11 2026-07-15 2026-08-13 2026-09-10 2026-10-15 2026-11-13 2026-12-15")
RET = D("2023-10-17 2023-11-15 2023-12-14 2024-01-17 2024-02-15 2024-03-14 2024-04-15 2024-05-15 2024-06-18 2024-07-16 2024-08-15 2024-09-17 2024-10-17 2024-11-15 2024-12-17 2025-01-16 2025-02-14 2025-03-17 2025-04-16 2025-05-15 2025-06-17 2025-07-17 2025-08-15 2025-09-16 2025-11-25 2025-12-16 2026-01-14 2026-02-10 2026-03-06 2026-04-01 2026-04-21 2026-05-14 2026-06-17 2026-07-16 2026-08-14 2026-09-16 2026-10-15 2026-11-17 2026-12-16")
JOL = D("2023-11-01 2023-12-05 2024-01-03 2024-01-30 2024-03-06 2024-04-02 2024-05-01 2024-06-04 2024-07-02 2024-07-30 2024-09-04 2024-10-01 2024-10-29 2024-12-03 2025-01-07 2025-02-04 2025-03-11 2025-04-01 2025-04-29 2025-06-03 2025-07-01 2025-07-29 2025-09-03 2025-09-30 2025-12-09 2026-01-07 2026-02-05 2026-03-13 2026-03-31 2026-05-05 2026-06-02 2026-06-30 2026-08-04 2026-09-01 2026-09-29 2026-11-03 2026-12-01")
FOMC = D("2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09")
td = pd.DatetimeIndex(sorted({x for x in pd.to_datetime(np.unique(ses)) if x.weekday() < 5 and x.strftime("%m-%d") not in ("01-01", "12-25", "07-04")})); ISM = set()
for _, g in pd.Series(td, index=td).groupby(td.to_period("M")): ISM |= {g.iloc[0], g.iloc[2]} if len(g) > 2 and g.iloc[0].day <= 4 else set()
E830 = NFP | CPI | PPI | RET; E10 = JOL | ISM
def losers(tp, sl, mode="close"):
    """close: entry bar's adverse move to its close; full: whole entry bar counts (worst case); best: the target comes first inside every bar."""
    a = np.array([np.searchsorted(F[i], tp) for i in range(n)]); g = [np.maximum(G[i], T.g0.values[i]) for i in range(n)] if mode == "full" else G
    b = np.array([np.searchsorted(g[i], sl) for i in range(n)]); N = np.array([len(x) for x in F]); win = (a <= b) & (a < N) if mode == "best" else a < b; return ~win & ((b < N) | (T["last"].values <= 0)), a, b
def best_bar(tp, sl, k):                                                                         # target first inside every k-minute bar (coarse-bar backtest)
    out = np.zeros(n, bool)
    for i in range(n): B = (T.m.values[i] + np.arange(len(F[i]))) // k; a, b = np.searchsorted(F[i], tp), np.searchsorted(G[i], sl); N = len(F[i]); out[i] = b < N and (a >= N or B[a] > B[b]) or (b >= N and a >= N and T["last"].values[i] <= 0)
    return out
J = (T.d >= "2025-07-25").values & (T.d <= "2026-12-15").values; h1 = T.mss1h.values.astype(bool); d8, d10 = T.d.isin(E830).values, T.d.isin(E10).values; fo = T.d.isin(FOMC).values
L, a_, b_ = losers(3, 60); LL = {"+3/-60": L, "+4/-60": losers(4, 60)[0], "+3/-50": losers(3, 50)[0]}
say(f"trades {n}, {T.d.min().date()} -> {T.d.max().date()} | losers " + ", ".join(f"{k}: {v.sum()} (25 Jul 2025 - 15 Dec 2026: {v[J].sum()})" for k, v in LL.items()))
say("inside-bar order: whole entry bar counted against us " + ", ".join(f"{k} {losers(*k, 'full')[0].sum()}" for k in ((3, 60), (4, 60))) + " | target always first, in bars of 1 / 2 / 5 / 15 min: " + " | ".join(f"+{t}/-60: " + " / ".join(str(best_bar(t, 60, k).sum()) for k in (1, 2, 5, 15)) for t in (3, 4)))
rate = L[J].mean(); say(f"chance of 0 losers in those {J.sum()} trades at the rebuilt bot's own rate {L.mean():.1%}: {(1-L.mean())**J.sum():.1e}")
def test(nm, w):                                                                                # w = trades that a filter REMOVES
    r = []
    for k, v in LL.items(): K = v[w].sum(); r.append(f"{k}: {K}/{v.sum()} losers, p {hypergeom.sf(K-1, n, v.sum(), w.sum()):.3f}, left {v[~w].sum()} ({v[~w&J].sum()})")
    say(f"   {nm:38s} removes {w.sum():4d} trades ({w.mean():4.0%}) | " + " | ".join(r))
say("\n## 1 - news. Left = losers that remain in 38 months (in brackets 25 Jul 2025 - 15 Dec 2026); p = chance that removing as many random trades catches that many losers")
dd = T.drop_duplicates("d"); say(f"   calendar check: 08:30 bar / normal bar, median: release days {dd.b830[dd.d.isin(E830)].median():.1f}, other days {dd.b830[~dd.d.isin(E830)].median():.1f}")
for nm, S in (("NFP", NFP), ("CPI", CPI), ("PPI", PPI), ("retail sales", RET), ("ISM (by rule)", ISM), ("JOLTS", JOL), ("FOMC", FOMC)): test("day of " + nm, T.d.isin(S).values)
test("day of any 08:30 release", d8); test("any release day, all seven", d8 | d10 | fo)
mm = T.m.values; w15 = (d8 & (abs(mm - 510) <= 15)) | (d10 & (abs(mm - 600) <= 15)); test("entry within 15 min of the release", w15)
ex = mm + np.minimum(a_, b_); op = (d8 & (mm <= 510) & (ex >= 510)) | (d10 & (mm <= 600) & (ex >= 600)); test("same, or still open at the release", w15 | op)
test("every day, entry 08:15-08:45 / 09:45-10:15", (abs(mm - 510) <= 15) | (abs(mm - 600) <= 15))
TX = pd.read_csv(os.path.join(H, "trades_exact.csv")); xd = pd.to_datetime(TX.date); tm = TX.t0.str.split(":").apply(lambda x: int(x[0]) * 60 + int(x[1]) - 420).values
hit = xd.isin(E830).values | xd.isin(E10).values; W = (xd.isin(E830).values & (abs(tm - 510) <= 15)) | (xd.isin(E10).values & (abs(tm - 600) <= 15)); say(f"   his own charted trades on release days: {hit.sum()} of {len(TX)} ({', '.join(sorted(set(TX.date[hit])))}), within 15 min of the release: {W.sum()}; plus three on 16 Dec 2026 = retail sales day")
cal = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640}
say("   his November calendar on release days: " + "; ".join(f"{k} Nov {'/'.join(q for q, S in (('NFP', NFP), ('CPI', CPI), ('PPI', PPI), ('retail', RET), ('JOLTS', JOL), ('ISM', ISM)) if pd.Timestamp(2026, 11, k) in S)} ${v}" for k, v in cal.items() if pd.Timestamp(2026, 11, k) in E830 | E10))
say("\n## 2 - range width, fifths fixed before looking (ranked inside each bot): losers / trades"); rng = np.random.default_rng(1); half = (T.d < T.d.quantile(.5)).values
for nm, v in (("range / price", T.rng / T.px), ("range / 5-day range", T.rng / T.adr), ("5-day range / price", T.adr / T.px)):
    r = v.groupby(T.bot).rank(pct=True).values; Q = np.minimum((r * 5).astype(int), 4); o_ = []
    for k, x in LL.items():
        c = np.bincount(Q[x], minlength=5); chi = lambda c: ((c - c.sum() / 5) ** 2).sum(); p = np.mean([chi(np.bincount(Q[rng.choice(n, x.sum(), False)], minlength=5)) >= chi(c) for _ in range(4000)]); o_.append(f"{k} {'/'.join(map(str, c))} (p {p:.3f})")
    say(f"   {nm:20s} narrow -> wide: " + " | ".join(o_)); c1, c2 = (np.bincount(Q[L & h], minlength=5) for h in (half, ~half)); say(f"      +3/-60 by half: first {'/'.join(map(str, c1))}, second {'/'.join(map(str, c2))}; dropping the first half's worst two fifths leaves {c2.sum()-c2[np.argsort(c1)[-2:]].sum()} of {c2.sum()} in the second half (random: {.6*c2.sum():.0f})")
    test(f"drop narrowest + widest fifth", (Q == 0) | (Q == 4)); test("drop widest two fifths", Q >= 3); T["q_" + nm] = Q
say("\n## 3 - 1H structure over all 38 months"); test("trades against the 1H structure", ~h1)
for yy, g in T.groupby(T.d.dt.year): i = g.index.values; say(f"   {yy}: all {len(i)} trades {L[i].sum()} losers | with 1H {h1[i].sum()} trades {L[i][h1[i]].sum()} losers")
say("\n## 4 - everything together (trades kept, losers)"); wide = (T["q_range / price"] >= 3).values; nar = (T["q_range / price"] == 0).values
for nm, k in (("1H + no release days", h1 & ~(d8 | d10 | fo)), ("1H + no 08:30 release days", h1 & ~d8), ("1H + not the two widest fifths", h1 & ~wide), ("1H + no release days + not widest two", h1 & ~(d8 | d10 | fo) & ~wide), ("no release days + not widest two", ~(d8 | d10 | fo) & ~wide)): say(f"   {nm:40s} {k.sum():4d} trades | " + " | ".join(f"{q} {v[k].sum()} losers ({v[k&J].sum()} since Jul 2025; random would leave {v.sum()*k.mean():.0f})" for q, v in LL.items()))
say("\n## 5 - risk"); 
for tp, sl in ((3, 60), (4, 60)): f = .67; say(f"   +{tp}/-{sl}: break-even win rate {sl/(sl+tp):.1%}, with $1.34 a round trip {(sl+f)/(sl+tp):.1%}; one loser = {(sl+f)/(tp-f):.0f} winners; 31 MNQ x {sl} x $2 = ${31*sl*2:,} + fees ${31*1.34:.0f}")
for dd_ in (1000, 1500, 2000, 4500): say(f"   loss limit ${dd_:,}: at most {int(dd_//(60*2+1.34))} MNQ survive ONE 60-point stop, {int(dd_//(2*(60*2+1.34)))} survive two; one-stop size earns ${int(dd_//(60*2+1.34))*(3*2-1.34):.0f} per +3 winner")
ld = T.d[L]; gap = np.diff(np.flatnonzero(L)); say(f"   +3/-60 history: {L.sum()} losers in 38 months = one in {n/L.sum():.0f} trades; two losers within 10 trades: {np.sum(gap<=10)} times, same day {ld.duplicated().sum()}")
say("\n## 6 - his own numbers against each other (assumes the same size in both versions)")
w = 143000 / 762; lose = 3515.18 + 2 * w; say(f"   new version: $143,000 / 762 = ${w:.0f} a winner. 16 Dec: one loser and two winners = -$3,515 -> a loser of about ${lose:,.0f} = {lose/w:.0f} winners")
x = (1777 * w - 146000) / (w + lose); say(f"   old version, 1,777 trades and $146,000: with that loser size it needs {x:.0f} losers, not 22; 22 losers would need ${(1755*w-146000)/22:,.0f} each"); say(f"   rebuilt +3/-60 on 1,777 trades: {L.mean()*1777:.0f} losers, net {((~L).sum()*3-L.sum()*60)/3*1777/n:.0f} winners; his $146,000 = {146000/w:.0f} winners")
say(f"   room for a hidden filter in the old version: {n} rebuilt trades against his 1,777 = {n-1777} to remove, and {L.sum()-22} of the {L.sum()} losers would have to be among them")
say("   targets / stops with the same loser-to-winner ratio: " + "; ".join(f"+{t}/-{t*lose/w:.0f} {losers(t, t*lose/w)[0].sum()} losers" for t in (1, 1.5, 2, 2.5, 3)))
say("\n## 7 - does '762 winners, 0 losers' survive the touch entry and the 60-point stop? 1-minute bars, stop to entry from the bar after +1")
for tp in (3, 4):
    for sl in (60, 300):
        r = np.zeros(n)
        for i in range(n):
            f, g = FR[i], GR[i]; st = sl; r[i] = T["last"].values[i]
            for k in range(len(f)):
                if g[k] >= st: r[i] = -st; break
                if f[k] >= tp: r[i] = tp; break
                if f[k] >= 1: st = 0
        say(f"   +{tp}/-{sl}: all {n}: {(r>0).sum()} winners, {(r==0).sum()} at entry, {(r<0).sum()} losers | with 1H {h1.sum()}: {(r[h1]>0).sum()} winners, {(r[h1]==0).sum()} at entry, {(r[h1]<0).sum()} losers")
open(os.path.join(H, "gap_fit.md"), "w").write("\n".join(OUT0) + "\n")
