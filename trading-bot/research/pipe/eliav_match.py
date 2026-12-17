"""ELIAV MATCH - find the bots that lived Eliav's record, then see what they are worth over 9 years.
His record (stories): from 12 Nov 2026 to 15 Dec 2026 the bot did not lose ONE trade (2-3 trades a day, every trading
day; 26-27 Nov holiday, no trading). On 16 Dec it lost (~80 pts against a long around 10:45 New York, after two small
wins at ~06:10 short and ~07:25 long). That record is a fingerprint: a bot that is really his must
  G1 lose no trade on any day 12 Nov - 15 Dec          G2 trade on >= 90 % of those days, 1.5-4 trades a day
  G3 have a losing day on 16 Dec                         + score: how many of his 21 read trades (and the 3 of 16 Dec) it hits
SEARCH: every bot of eliav_factory (6 triggers x 2 modes x up to EM_KMAX of 30 confirmations x 108 exits in HIS shape -
targets 3-20, stops 40-120, none / one / two scale-ins; all features
causal - the look-ahead found on 17 Dec is fixed there), scored on those 25 days with one matrix product.
HONESTY:
  CAUSALITY TEST   before anything: 300 random events are rebuilt from data CUT at the event minute; every confirmation
                   must come out the same. One difference = look-ahead -> the run stops.
  BASE RATE        is the fingerprint rare? For every matched bot: how often its own history (2018-26) shows the same
                   shape (no losing trade for 20+ trading days, then a losing day) - if it is common, the match says little.
  PLACEBO          the same search with coin-flip sides: how many "matches" luck alone makes.
  then the matched bots over 2018-2026: trades, win rate, t, green streaks, worst day, LucidFlex 50K pass / funded lost.
DATA: NQ / ES 1-minute ($EDGE_DATA/databento) + botnq/recent_all_1m.csv and recent_all_1m_ES.csv for the days after
(every hour, from Databento - see the steps printed when they are missing; price shown before any download).
    python pipe\\eliav_match.py         -> pipe\\out\\eliav_match.md (+ eliav_match_bots.csv)"""
import os, sys, time, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import data as DT
os.environ.setdefault("EF_EXITS", "eliav")         # his shape: targets 3-20, stops 40-120, up to two adds (108 exits)
import eliav_factory as EF
import prop_shape as PS
G0, G1, LOSS = (pd.Timestamp(os.environ.get(k, v)) for k, v in (("EM_G0", "2026-11-12"), ("EM_G1", "2026-12-15"), ("EM_LOSS", "2026-12-16")))   # env only for tests
HOLI = {pd.Timestamp("2026-11-26"), pd.Timestamp("2026-11-27")}
KMAX = int(os.environ.get("EM_KMAX", 6))
DEC16 = [(1, 6 * 60 + 10, -1, 26250), (2, 7 * 60 + 25, 1, 26345), (3, 10 * 60 + 45, 1, 26140)]   # (id, NY minute, side, price) read off the 16 Dec story
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def recent(sym):
    """sessions after the npz ends, from botnq/recent_all_1m[_SYM].csv (date = trading date)."""
    f = os.path.join(H, "..", "botnq", "recent_all_1m" + ("" if sym == "NQ" else f"_{sym}") + ".csv")
    if not os.path.exists(f): return []
    D = pd.read_csv(f); t = pd.to_datetime(D.date) + pd.to_timedelta(D.ny.str[:2].astype(int), unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
    t = t.where(D.ny.str[:2].astype(int) < 18, t - pd.Timedelta(days=1))       # 18:00-23:59 belong to the next trading date
    df = pd.DataFrame({k: D[k].values for k in "ohlcv"}, index=t).astype(float).sort_index(); S = []
    for d, g in df.groupby(pd.to_datetime(D.date.values)):
        if len(g) < 300 or d.weekday() >= 5: continue
        r = g.reindex(pd.date_range(d - pd.Timedelta(hours=6), periods=DT.N, freq="1min")); r["c"] = r.c.ffill().bfill()
        for k in "ohl": r[k] = r[k].fillna(r.c)
        r["v"] = r.v.fillna(0.0); S.append(dict(d=d, **{k: r[k].values.astype(float) for k in "ohlcv"}))
    return S


def combined(sym, since="2017-10-01"):
    S = list(DT.load(sym, since=since)); last = S[-1]["d"] if S else pd.Timestamp("1900-01-01")
    return S + [s for s in recent(sym) if s["d"] > last]


def causality(E, Bt, SNQ, SES, n=300, seed=7):
    """rebuild events from data cut at the event minute; all confirmations must match."""
    rng = np.random.default_rng(seed); pick = rng.choice(len(E), size=min(n, len(E)), replace=False); bad = 0; done = 0
    pos = {s["d"]: i for i, s in enumerate(SNQ)}; esd = {s["d"]: s for s in SES}; orig = EF.load
    for k in pick:
        d, m, t, side = E.d.values[k], int(E.m.values[k]), int(E.trig.values[k]), int(E.side.values[k]); i = pos.get(pd.Timestamp(d))
        if i is None or i < 26: continue
        def cut(s):
            z = dict(s); c = s["c"][m]
            for f in "ohlc": z[f] = s[f].copy(); z[f][m + 1:] = c
            z["v"] = s["v"].copy(); z["v"][m + 1:] = 0.0; return z
        nq = SNQ[i - 26:i] + [cut(SNQ[i])]; es = [esd[x["d"]] for x in SNQ[i - 26:i] if x["d"] in esd] + ([cut(esd[SNQ[i]["d"]])] if SNQ[i]["d"] in esd else [])
        EF.load = lambda mk, since=None: nq if mk == "NQ" else es
        try: E2, _, B2 = EF.build(quiet=True)
        finally: EF.load = orig
        j = np.flatnonzero((pd.DatetimeIndex(E2.d.values) == pd.Timestamp(d)) & (E2.trig.values == t) & (E2.m.values == m) & (E2.side.values == side))
        done += 1
        if not len(j) or not np.array_equal(B2[j[0]], Bt[k]):
            bad += 1
            if bad <= 5:
                diff = [EF.CONF[q] for q in range(len(EF.CONF)) if len(j) and B2[j[0], 0, q] != Bt[k, 0, q]]
                say(f"   LOOK-AHEAD? {pd.Timestamp(d).date()} {EF.TRIG[t]} m {m}: " + ("event missing when cut" if not len(j) else "differs in " + ", ".join(diff)))
    return bad, done


def hits_matrix(E, ev_idx, sign=1):
    """events x his trades (21 read trades + 3 of 16 Dec, the last with wider tolerance)."""
    T = pd.read_csv(os.path.join(H, "..", "botnq", "trades_fixed.csv")); rows = []
    for t in T.itertuples():
        a = int(t.t0[:2]) * 60 + int(t.t0[3:]) - 420; b = int(t.t1[:2]) * 60 + int(t.t1[3:]) - 420
        rows.append((pd.Timestamp(t.date), a - 3, b + 3, 1 if t.side == "long" else -1, float(t.epx), 12.0))
    for _, nym, side, px in DEC16: rows.append((LOSS, nym - 10, nym + 10, side, px, 25.0))
    d = pd.DatetimeIndex(E.d.values[ev_idx]); nym = (E.m.values[ev_idx] + 18 * 60) % 1440
    Hm = np.zeros((len(ev_idx), len(rows)), np.float32)
    for j, (dd, a, b, side, px, tol) in enumerate(rows):
        Hm[:, j] = (d == dd) & (nym >= a) & (nym <= b) & (E.side.values[ev_idx] * sign == side) & (np.abs(E.px.values[ev_idx] - px) <= tol)
    return Hm, len(rows)


def main():
    t0 = time.time()
    SNQ, SES = combined("NQ"), combined("ES"); last = SNQ[-1]["d"]
    say(f"ELIAV MATCH | NQ sessions {SNQ[0]['d'].date()} -> {last.date()} | ES -> {SES[-1]['d'].date()}")
    if last < LOSS:
        say(f"\nThe data ends {last.date()}, before 16 Dec. Get every hour after the npz (price first, then --yes), then run again:")
        say("   python botnq\\fetch_recent.py --all")
        say("   python botnq\\fetch_recent.py --all --yes")
        say("   python botnq\\fetch_recent.py --all --symbol ES")
        say("   python botnq\\fetch_recent.py --all --symbol ES --yes")
        return save()
    orig = EF.load; EF.load = lambda mk, since=None: SNQ if mk == "NQ" else SES
    try: E, O, Bt = EF.build()
    finally: EF.load = orig
    px = []; byd = {s["d"]: s for s in SNQ}
    for d, m in zip(E.d.values, E.m.values): px.append(byd[pd.Timestamp(d)]["c"][int(m)])
    E["px"] = px
    say(f"   {len(E):,} events ({time.time() - t0:.0f} s)")
    say("\n## 0 CAUSALITY TEST (300 events rebuilt from data cut at the event minute)")
    bad, done = causality(E, Bt, SNQ, SES)
    say(f"   {done - bad}/{done} identical")
    if bad: say("   -> look-ahead in the features: STOP (fix eliav_factory.build first)"); return save()

    dd = pd.DatetimeIndex(E.d.values); gdays = sorted(set(d for d in dd if G0 <= d <= G1))
    trade_days = [d for d in gdays if d not in HOLI]; pat = np.flatnonzero((dd >= G0) & (dd <= LOSS))
    say(f"\n## 1 THE FINGERPRINT on {len(gdays)} days {G0.date()} -> {G1.date()} (+ {LOSS.date()}) | {len(pat)} events in them")
    Hm, nh = hits_matrix(E, pat, 1); Hr, _ = hits_matrix(E, pat, -1);   # CONT trades the break side, REV the other
    cset = EF.combos(len(EF.CONF), KMAX); ne = len(EF.EXITS)
    di = {d: k for k, d in enumerate(trade_days)}; nd = len(trade_days)
    Dg = np.zeros((len(pat), nd), np.float32)
    for r, k in enumerate(pat):
        if dd[k] in di: Dg[r, di[dd[k]]] = 1.0
    isg = ((dd[pat] >= G0) & (dd[pat] <= G1)).astype(np.float32); is16 = (dd[pat] == LOSS).astype(np.float32)
    rng = np.random.default_rng(16); flip = rng.random(len(E)) < 0.5; found = {"real": [], "placebo": []}; counts = {"real": 0, "placebo": 0}; green = {"real": [], "placebo": []}; gcount = {"real": 0, "placebo": 0}
    say(f"   bots: {len(EF.TRIG)} triggers x 2 modes x {len(cset):,} confirmation sets x {ne} exits = {len(EF.TRIG) * 2 * len(cset) * ne:,}")
    for t in range(len(EF.TRIG)):
        sel = np.flatnonzero(E.trig.values[pat] == t)
        if not len(sel): continue
        ev = pat[sel]
        for mode in (0, 1):
            for kind in ("real", "placebo"):
                o = O[ev, mode, :] if kind == "real" else np.where(flip[ev, None], O[ev, 1 - mode, :], O[ev, mode, :])
                b = Bt[ev, mode, :]; lose = (o < 0).astype(np.float32)
                Y = np.concatenate([Dg[sel], (lose * isg[sel, None]), (lose * is16[sel, None]), o * is16[sel, None], (Hm if mode == 0 else Hr)[sel]], 1)   # nd | ne | ne | ne | nh
                for a in range(0, len(cset), 20000):
                    part = cset[a:a + 20000]; M = np.ones((len(part), len(sel)), np.float32)
                    for j, cs in enumerate(part):
                        if cs: M[j] = np.logical_and.reduce(b[:, list(cs)], axis=1)
                    R = M @ Y; days_tr = R[:, :nd]; lg = R[:, nd:nd + ne]; l16 = R[:, nd + ne:nd + 2 * ne]; p16 = R[:, nd + 2 * ne:nd + 3 * ne]; hh = R[:, nd + 3 * ne:]
                    cover = (days_tr > 0).mean(1); rate = days_tr.sum(1) / nd
                    okd = (cover >= 0.9) & (rate >= 1.5) & (rate <= 4.0)
                    hit = (hh > 0).sum(1)
                    G1m = okd[:, None] & (lg == 0); G = G1m & (l16 > 0) & (p16 < 0)
                    counts[kind] += int(G.sum()); gcount[kind] += int(G1m.sum())
                    if kind == "real":
                        for j, e in zip(*np.nonzero(G1m)):
                            green[kind].append(dict(t=t, mode=mode, conf=" ".join(map(str, part[j])), e=int(e), hits=int(hit[j]), rate=float(rate[j]), cover=float(cover[j])))
                        if len(green[kind]) > 200000: green[kind] = sorted(green[kind], key=lambda z: -z["hits"])[:50000]
                    for j, e in zip(*np.nonzero(G)):
                        found[kind].append(dict(t=t, mode=mode, conf=" ".join(map(str, part[j])), e=int(e), hits=int(hit[j]), rate=float(rate[j]), cover=float(cover[j])))
                    if len(found[kind]) > 200000: found[kind] = sorted(found[kind], key=lambda z: -z["hits"])[:50000]   # keep the best hitters
            print(f"   {EF.TRIG[t]} {'CONT' if mode == 0 else 'REV'}: green month real {gcount['real']:,} / placebo {gcount['placebo']:,} | + loss on {LOSS.date()} real {counts['real']:,} / placebo {counts['placebo']:,} ({(time.time() - t0) / 60:.0f} min)", flush=True)
    say(f"   T1 lived the green month (G1 + G2):          real {gcount['real']:,} | placebo (coin sides) {gcount['placebo']:,}")
    say(f"   T2 ... and lost on {LOSS.date()} (G1 + G2 + G3): real {counts['real']:,} | placebo (coin sides) {counts['placebo']:,}")
    pool = found["real"] or green["real"]; tier = "T2" if found["real"] else "T1"
    if not pool: say("   no bot lived even the green month"); return save()
    say(f"   section 2 uses tier {tier}")
    D = pd.DataFrame(pool).sort_values(["hits", "rate"], ascending=[False, True])
    say(f"   hits on his {nh} trades among the matches: best {D.hits.max()} | median {D.hits.median():.0f}")

    say("\n## 2 THE TOP 25 MATCHES (most of his trades hit) over 2018-2026: is the fingerprint rare, and what is the bot worth?")
    say("   'same shape' = how many times in its own 2018-26 history it had 20+ trading days without a losing trade and then a losing day")
    days = pd.DatetimeIndex(sorted(E.d.unique())); rows = []
    for r in D.drop_duplicates(["t", "mode", "conf", "e"]).head(25).to_dict("records"):
        d, x, yr = EF.series(E, O, Bt, r, days); tr = pd.Series(x, index=pd.DatetimeIndex(E.d.values[_idx(E, Bt, r)])) if len(x) else pd.Series(dtype=float)
        lost_day = tr.groupby(level=0).min() < 0; dtr = lost_day.index; streak = 0; shapes = 0
        for v in lost_day.values:
            if v:
                if streak >= 20: shapes += 1
                streak = 0
            else: streak += 1
        n = len(x); t_ = x.mean() / np.sqrt(max(x.var(ddof=1), EF.VAR0[r["e"]])) * np.sqrt(n) if n > 9 else np.nan
        dd_ = d.dropna(); g = (dd_ > 0).values; s_ = best = 0
        for q in g: s_ = s_ + 1 if q else 0; best = max(best, s_)
        cells = []
        for mnq in (2, 5):
            p = (d.fillna(0.0) * 2.0 * mnq).values; sts = range(0, max(1, len(p) - 260), 10)
            res = [PS.run_eval(p[s:], 1.0, 0, 0, 1.0) for s in sts]; ok = [z for z in res if z is not None]
            lost = np.mean([PS.run_funded(p[s:], 1.0, 0, 1.0)[0] for s in sts])
            cells.append(f"{mnq}MNQ pass {len(ok) / max(1, len(res)):.0%} lost {lost:.0%}")
        say(f"   hits {r['hits']:2d}/{nh} | {EF.name(r)[:90]:90s} | 2018-26 n {n} win {np.mean(x > 0):.0%} {x.mean():+.2f} pts t {t_:+.1f} | "
            f"longest green {best} d, same shape {shapes}x in 9 y, worst day {dd_.min():+.0f} | " + " | ".join(cells))
        rows.append(dict(rule=EF.name(r), hits=r["hits"], n=n, win=np.mean(x > 0), mean=x.mean(), t=t_, shapes=shapes, worst=dd_.min()))
    pd.DataFrame(rows).to_csv(os.path.join(H, "out", "eliav_match_bots.csv"), index=False)
    say("\nREAD: if the placebo finds as many matches as the real sides, his record is what ANY small-target / far-stop bot")
    say("shows for a month. 'same shape' says how often such a month happens in the bot's own past; t and 'pass / lost' say")
    say("what living with it for years would have been worth.")
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min"); save()


def _idx(E, Bt, r):
    idx = np.flatnonzero(E.trig.values == r["t"]); cs = [int(q) for q in str(r["conf"]).split()] if str(r["conf"]) not in ("", "nan") else []
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, r["mode"]][:, cs], axis=1)]
    return idx


def save():
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "eliav_match.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
