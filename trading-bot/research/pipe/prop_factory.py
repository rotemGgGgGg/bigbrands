"""PROP FACTORY - strategies built for ONE goal: $ withdrawn from LucidFlex 50K minus evaluation fees, per year.
The account may burn; what counts is what was paid out before it did (eliav_payout, 17 Dec: in this style the entry
barely matters - coin-side twins withdraw about as much - the SHAPE and the ACCOUNT MANAGEMENT decide).
SHAPES (trades from eliav_factory's events, first trigger per window, his exit grid):
  6 triggers x CONT / REV x windows A, B, C, A+B, all x 108 exits (targets 3-20, stops 40-120, none / one / two adds)
ACCOUNT: PF_ACCOUNT=25 / 50 / 100 / 150 (rules_lucidflex<size>k.json, Lucid's answers 17 Dec; PF_PRICE=<$> where the
  evaluation price is not in the file - only 50K's $127 is known)
MANAGEMENT (day-level, decided before the run, all in $):
  evaluation size 25 / 50 / 75 / 100 % of the account's max micros | funded size 25 / 50 / 100 %
  day stop-win: none / stop after the day reaches +$150 (= a payout green day) / +$300
  day stop-loss: none / -$500 / -$1,000
LUCIDFLEX 50K example (the other sizes scale; see the json): evaluation $127, +$3,000 target, $2,000 EOD trailing, best day <= 40 %,
  3 days min; funded: $2,000 trailing (locks at +$100), payout after 5 green days of $150+, 50 % of profit, $500-2,000,
  90 % to you, 5 payouts then the path ends (live). Burned -> buy the next evaluation the next day.
SIMULATION: one path from every 5th trading day, 250 trading days (~1 year), real order; all paths at once (vectorised).
HONESTY: chosen by paths STARTING in 2018-22, confirmed on starts in 2023-24, judged once on starts in 2025 (holdout).
  Next to the winners: the same strategy with the side of every trade picked by a coin (structure-only value).
    python pipe\\prop_factory.py      (hours on the full grid; PF_QUICK=1 for a 10-minute sample) -> pipe\\out\\prop_factory.md"""
import os, sys, time, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.setdefault("EF_EXITS", "eliav")
import eliav_factory as EF
import eliav_match as EM
import prop as PR
from data import hm
import json
ACC = int(os.environ.get("PF_ACCOUNT", 50))                                 # 25 / 50 / 100 / 150 (K)
RULES = json.load(open(os.path.join(H, f"rules_lucidflex{ACC}k.json"))); E_, F_ = RULES["eval"], RULES["funded"]
if os.environ.get("PF_PRICE"): E_["price"] = float(os.environ["PF_PRICE"])
if not E_.get("price"): sys.exit(f"LucidFlex {ACC}K: evaluation price unknown - run with  set PF_PRICE=<price in $>")
HOR, STEP = 250, 5
QUICK = os.environ.get("PF_QUICK") == "1"
INTRA = os.environ.get("PF_INTRA", "1") == "1"            # 1 (default): the DLL counts the open loss inside a trade; 0 = the old closed-only check
MX = int(E_["max_micros"])                                                  # sizes as shares of the account's max micros
EVS = tuple(sorted({max(1, round(MX * f)) for f in ((0.5, 1.0) if QUICK else (0.25, 0.5, 0.75, 1.0))}))
FUS = tuple(sorted({max(1, round(MX * f)) for f in ((1.0,) if QUICK else (0.5, 0.75, 1.0))}))   # funded: the scaling plan caps it anyway
WINC, LOSC = (None, 150, 300), (None, 500, 1000)
WINS = {"A": ("A",), "B": ("B",), "C": ("C",), "AB": ("A", "B"), "ABC": ("A", "B", "C")}
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def day_series(T, size, wc, lc, W=None):
    """T: days x 3 trades ($ per MNQ, NaN = none, in time order). W: the same trades' worst OPEN P&L before their exit.
    Day P&L at `size` with the day stops. Lucid's daily loss limit always applies and counts the open loss: when the day's
    closed P&L plus a trade's worst open P&L reaches -DLL, the day ends at -DLL - even if that trade later reached its
    target. (Before 18 Dec only the closed result was checked, which counted those trades as winners: optimistic, the more
    so the bigger the size.) The day stop-win counts closed P&L. W=None keeps the old closed-only check."""
    dll = E_.get("daily_loss_limit"); lc = min(lc, dll) if (lc and dll) else (lc or dll)
    x = np.nan_to_num(T) * size; cum = np.cumsum(x, 1); hit = np.zeros(cum.shape, bool)
    if wc: hit |= cum >= wc
    if lc:
        if W is not None:
            prev = np.concatenate([np.zeros((len(cum), 1)), cum[:, :-1]], 1)
            hit |= prev + np.nan_to_num(W) * size <= -lc
        hit |= cum <= -lc
    first = np.where(hit.any(1), hit.argmax(1), cum.shape[1] - 1)
    out = cum[np.arange(len(cum)), first]
    if lc and W is not None:
        r = np.arange(len(cum)); pv = np.where(first > 0, cum[r, np.maximum(first - 1, 0)], 0.0)
        out = np.where(pv + np.nan_to_num(W)[r, first] * size <= -lc, -lc, out)
    return np.maximum(out, -lc) if lc else out


def journey_vec(Se, Sf, tiers=None):
    """all paths at once. Se / Sf: paths x HOR daily $ at the evaluation / funded size. tiers: [(min balance, Sf at the size the
    scaling plan allows from that balance), ...] - the funded size used each day is the one allowed at yesterday's close.
    -> net $, paid $, evals, first payout day."""
    P = Se.shape[0]; ph = np.zeros(P, int); bal = np.zeros(P); peak = np.zeros(P); best = np.zeros(P); nd = np.zeros(P, int)
    green = np.zeros(P, int); npay = np.zeros(P, int); paid = np.zeros(P); fees = np.full(P, E_["price"]); evals = np.ones(P, int); first = np.full(P, np.inf)
    for t in range(Se.shape[1]):
        ev = ph == 0
        if ev.any():
            x = Se[:, t]; bal = np.where(ev, bal + x, bal); peak = np.where(ev, np.maximum(peak, bal), peak); best = np.where(ev, np.maximum(best, x), best); nd = np.where(ev, nd + 1, nd)
            fail = ev & (bal <= peak - E_["max_loss_eod_trailing"])
            ok = ev & ~fail & (bal >= E_["target"]) & (best <= E_["consistency_best_day_max"] * bal) & (nd >= E_.get("min_days", 1))
            more = t < Se.shape[1] - 1; fees = np.where(fail & more, fees + E_["price"], fees); evals = np.where(fail & more, evals + 1, evals)   # a new one only if days remain
            ph = np.where(ok, 1, ph); rs = fail | ok
            bal = np.where(rs, 0.0, bal); peak = np.where(rs, 0.0, peak); best = np.where(rs, 0.0, best); nd = np.where(rs, 0, nd); green = np.where(ok, 0, green); npay = np.where(ok, 0, npay)   # 5 payouts per ACCOUNT
            fu = (ph == 1) & ~ok
        else: fu = ph == 1
        if fu.any():
            if tiers:
                x = tiers[0][1][:, t].copy()
                for lvl, S_ in tiers[1:]: x = np.where(bal >= lvl, S_[:, t], x)
            else: x = Sf[:, t]
            bal = np.where(fu, bal + x, bal); peak = np.where(fu, np.maximum(peak, bal), peak)
            lost = fu & (bal <= np.minimum(peak - F_["max_loss_eod_trailing"], F_["trail_locks_at"]))
            green = np.where(fu & ~lost & (x >= F_["payout_green_day_min"]), green + 1, green)
            req = np.minimum(F_["payout_share_of_profit"] * bal, F_["payout_cap"])
            pay = fu & ~lost & (green >= F_["payout_green_days"]) & (bal > 0) & (req >= F_["payout_min"])
            paid = np.where(pay, paid + req * F_["trader_split"], paid); bal = np.where(pay, bal - req, bal); npay = np.where(pay, npay + 1, npay)
            green = np.where(pay, 0, green); first = np.where(pay & ~np.isfinite(first), t + 1, first)
            done = pay & (npay >= F_["max_payouts"]); ph = np.where(done, 2, ph)
            more = t < Se.shape[1] - 1; ph = np.where(lost, 0, ph); fees = np.where(lost & more, fees + E_["price"], fees); evals = np.where(lost & more, evals + 1, evals)
            bal = np.where(lost, 0.0, bal); peak = np.where(lost, 0.0, peak); best = np.where(lost, 0.0, best); nd = np.where(lost, 0, nd); green = np.where(lost, 0, green)
    return paid - fees, paid, evals, first


def trades_by_day(E, O, mode, e, sel, days, coin=None, W=None):
    """days x 3 matrix of $ per MNQ per trade (time order), NaN where no trade; with W also the matrix of worst open P&L."""
    pick = lambda A: (A[sel, mode, e] if coin is None else np.where(coin[sel], A[sel, 1 - mode, e], A[sel, mode, e])) * 2.0
    x = pick(O); w = pick(W) if W is not None else None
    di = days.get_indexer(pd.DatetimeIndex(E.d.values[sel])); T = np.full((len(days), 3), np.nan); Wt = np.full((len(days), 3), np.nan); slot = np.zeros(len(days), int)
    order = np.lexsort((E.m.values[sel], di))
    for k in order:
        d = di[k]
        if d >= 0 and slot[d] < 3:
            T[d, slot[d]] = x[k]
            if w is not None: Wt[d, slot[d]] = w[k]
            slot[d] += 1
    return (T, Wt) if W is not None else T


def main():
    t0 = time.time(); SNQ, SES = EM.combined("NQ"), EM.combined("ES")
    orig = EF.load; EF.load = lambda mk, since=None: SNQ if mk == "NQ" else SES
    try: E, O, Bt = EF.build(quiet=True)
    finally: EF.load = orig
    W = EF.WORST if INTRA else None
    days = pd.DatetimeIndex(sorted(E.d.unique())); starts = np.arange(0, len(days) - HOR, STEP); sy = days[starts].year
    PI = starts[:, None] + np.arange(HOR)[None, :]; per = {"choose": sy <= 2022, "confirm": (sy >= 2023) & (sy <= 2024), "holdout": sy >= 2025}
    nym = (E.m.values + 18 * 60) % 1440; wn = np.where(nym < 430, "A", np.where(nym < 750, "B", "C"))
    shapes = [(t, mode, wk, e) for t in range(len(EF.TRIG)) for mode in (0, 1) for wk in WINS for e in range(len(EF.EXITS))]
    if QUICK: shapes = [s for s in shapes if EF.EXITS[s[3]][1] in (80, 120) and EF.EXITS[s[3]][0] in (5, 10)]
    mg = [(es, fs, wc, lc) for es in EVS for fs in FUS for wc in WINC for lc in LOSC]
    say(f"PROP FACTORY ({'DLL on open loss' if INTRA else 'DLL on closed P&L only - the optimistic pre-18-Dec check'}) | {RULES['name']} (price ${E_['price']:.0f}, target ${E_['target']:,}, max loss ${E_['max_loss_eod_trailing']:,}, payout cap ${F_['payout_cap']:,}, max {MX} micros) | evaluation sizes {EVS}, funded {FUS} MNQ")
    say(f"   {len(days)} days {days[0].date()} -> {days[-1].date()} | {len(starts)} one-year paths (choose {per['choose'].sum()}, "
        f"confirm {per['confirm'].sum()}, holdout {per['holdout'].sum()}) | {len(shapes):,} shapes x {len(mg)} management = {len(shapes) * len(mg):,} strategies")
    rows = []; last = time.time()
    for n_, (t, mode, wk, e) in enumerate(shapes):
        sel = np.flatnonzero((E.trig.values == t) & np.isin(wn, WINS[wk]))
        if len(sel) < 200: continue
        T = trades_by_day(E, O, mode, e, sel, days, W=W)
        T, Wt = T if W is not None else (T, None)
        cache = {}
        for es, fs, wc, lc in mg:
            tl = [(lvl, min(fs, n)) for lvl, n in F_.get("scaling_micros", [[0, fs]])]
            for sz in {es, fs, *[n for _, n in tl]}:
                if (sz, wc, lc) not in cache: cache[(sz, wc, lc)] = day_series(T, sz, wc, lc, Wt)
            net, paid, ev, first = journey_vec(cache[(es, wc, lc)][PI], cache[(fs, wc, lc)][PI], [(lvl, cache[(n, wc, lc)][PI]) for lvl, n in tl])
            r = dict(t=t, mode=mode, wk=wk, e=e, es=es, fs=fs, wc=wc or 0, lc=lc or 0)
            for k, m in per.items(): r[k] = float(net[m].mean()); r[k + "_pos"] = float((net[m] > 0).mean())
            r["evals"] = float(ev.mean()); r["first"] = float(np.median(first[np.isfinite(first)])) if np.isfinite(first).any() else np.nan; r["worst"] = float(net.min())
            rows.append(r)
        if time.time() - last > 60: last = time.time(); print(f"   {n_ + 1:,}/{len(shapes):,} shapes, {(time.time() - t0) / 60:.0f} min", flush=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(H, "out", f"prop_factory_{ACC}k{'' if INTRA else '_closedDLL'}_all.csv"), index=False)
    name = lambda r: f"{EF.TRIG[int(r.t)]} {'CONT' if r.mode == 0 else 'REV'} win {r.wk} +{EF.EXITS[int(r.e)][0]}/-{EF.EXITS[int(r.e)][1]} add {'/'.join(map(str, EF.EXITS[int(r.e)][2])) or '-'} | eval {int(r.es)} funded {int(r.fs)} MNQ, day stop +{int(r.wc) or '-'}/-{int(r.lc) or '-'}"
    say(f"\n## ALL {len(R):,} strategies - net $ a year per path (payouts - fees), mean over paths")
    for k in per: say(f"   {k:8s}: median {R[k].median():+8,.0f} | best {R[k].max():+8,.0f} | strategies > $0 {np.mean(R[k] > 0):.0%}")
    S = R[(R.choose > 0) & (R.confirm > 0)].copy(); S["rank"] = np.minimum(S.choose, S.confirm)
    say(f"\n## TOP 20 - ranked by min(choose, confirm), NEVER by the holdout; holdout = paths starting in 2025")
    say("   (each line: choose | confirm | HOLDOUT net $/year, share of paths positive, evaluations bought, median day of 1st payout, worst path)")
    coin = np.random.default_rng(11).random(len(E)) < 0.5
    for r in S.sort_values("rank", ascending=False).head(20).itertuples():
        sel = np.flatnonzero((E.trig.values == r.t) & np.isin(wn, WINS[r.wk])); Tc = trades_by_day(E, O, int(r.mode), int(r.e), sel, days, coin, W)
        Tc, Wc = Tc if W is not None else (Tc, None)
        tl = [(lvl, min(int(r.fs), n)) for lvl, n in F_.get("scaling_micros", [[0, int(r.fs)]])]
        nc, _, _, _ = journey_vec(day_series(Tc, r.es, r.wc or None, r.lc or None, Wc)[PI], day_series(Tc, r.fs, r.wc or None, r.lc or None, Wc)[PI],
                                  [(lvl, day_series(Tc, n, r.wc or None, r.lc or None, Wc)[PI]) for lvl, n in tl])
        say(f"   {name(r)}")
        say(f"      ${r.choose:+7,.0f} | ${r.confirm:+7,.0f} | HOLDOUT ${r.holdout:+7,.0f} ({r.holdout_pos:.0%} of paths > 0) | {r.evals:.1f} evals | 1st payout day {r.first:.0f} | worst path ${r.worst:+,.0f} | coin twin all ${nc.mean():+,.0f}")
    say(f"\n## WHAT MATTERS - median holdout net by each management choice (all strategies)")
    for col in ("es", "fs", "wc", "lc"):
        g = R.groupby(col).holdout.median(); say(f"   {col}: " + " | ".join(f"{k}: ${v:+,.0f}" for k, v in g.items()))
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    open(os.path.join(H, "out", f"prop_factory_{ACC}k{'' if INTRA else '_closedDLL'}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
