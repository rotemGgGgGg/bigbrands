"""ELIAV PAYOUT - the prop question, asked the right way: the account may burn, what matters is how much is WITHDRAWN
before it does, minus what the evaluations cost. LucidFlex 50K (prop.RULES): buy an evaluation ($127), pass it, trade
the funded account, take payouts (5 green days of $150+, 50 % of profit, $500-2,000, 90 % to you), when it burns buy the
next evaluation; after the 5th payout the account goes live and the path ends. prop.journey does exactly that.
  A  the 4 bots that lived his record (eliav_match, 17 Dec): RETEST30 REV + candle_against, +5/-120 with adds, +8/-120
  B  every bot of his shape with no confirmations: 6 triggers x 2 modes x 48 exits (targets 3-10, stops 55-120, none /
     one / two adds) = 576 bots - the whole family, so nothing is picked by luck
  For each: $ withdrawn - fees over 250 trading days (~1 year), paths starting every 20th day of 2018-2026 in REAL order,
  at 5 / 10 / 20 MNQ in the evaluation (funded at half), next to the SAME bot with the side of every trade chosen by a coin
  (no edge at all): if the coin version withdraws as much, the money comes from the prop rules, not from the bot.
  B also: the top 10 bots by net on 2018-2024, judged on 2025-26 only.
    python pipe\\eliav_payout.py        -> pipe\\out\\eliav_payout.md"""
import os, sys, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.setdefault("EF_EXITS", "eliav")
import eliav_factory as EF
import eliav_match as EM
import prop as PR
SIZES = (5, 10, 20); HOR = 250; STEP = int(os.environ.get("EP_STEP", 20))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def daily(E, O, Bt, t, mode, cs, e, days, coin=None):
    idx = np.flatnonzero(E.trig.values == t)
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, mode][:, cs], axis=1)]
    x = O[idx, mode, e] if coin is None else np.where(coin[idx], O[idx, 1 - mode, e], O[idx, mode, e])
    return pd.Series(x * 2.0, index=pd.DatetimeIndex(E.d.values[idx])).groupby(level=0).sum().reindex(days, fill_value=0.0).values   # $ per MNQ


def run(d, size):
    seqs = [d[s:s + HOR] for s in range(0, len(d) - HOR + 1, STEP)]; E, F = PR.RULES["eval"], PR.RULES["funded"]
    res = [PR.journey_path(s, size, max(1, size // 2), E, F) for s in seqs]
    net = np.array([r[1] - r[2] for r in res]); first = np.array([r[0] if r[0] is not None else np.inf for r in res])
    return dict(net=net.mean(), pos=(net > 0).mean(), paid=np.mean([r[1] for r in res]), fees=np.mean([r[2] for r in res]),
                evals=np.mean([r[3] for r in res]), p90=(first <= 90).mean(), med=np.median(first[np.isfinite(first)]) if np.isfinite(first).any() else np.nan)


def fmt(m): return f"net ${m['net']:+7,.0f} (positive {m['pos']:4.0%}) | paid ${m['paid']:6,.0f} fees ${m['fees']:5,.0f} ({m['evals']:.1f} evals) | 1st payout <=90 d {m['p90']:4.0%}"


def main():
    t0 = time.time(); SNQ, SES = EM.combined("NQ"), EM.combined("ES")
    orig = EF.load; EF.load = lambda mk, since=None: SNQ if mk == "NQ" else SES
    try: E, O, Bt = EF.build(quiet=True)
    finally: EF.load = orig
    days = pd.DatetimeIndex(sorted(E.d.unique())); coin = np.random.default_rng(7).random(len(E)) < 0.5
    say(f"ELIAV PAYOUT | LucidFlex 50K, $ withdrawn - evaluation fees over {HOR} trading days | {len(days)} days {days[0].date()} -> {days[-1].date()} | paths every {STEP} days, real order")
    ex = {e: k for k, e in enumerate(EF.EXITS)}; T = EF.TRIG.index("RETEST30"); ca = EF.CONF.index("candle_against")
    say("\n## A - the 4 bots that lived his record (RETEST30 REV + candle_against)")
    for e in ((5, 120, (20,), 0), (5, 120, (40,), 0), (5, 120, (20, 40), 0), (8, 120, (20, 40), 0)):
        if e not in ex: continue
        d, dc = daily(E, O, Bt, T, 1, [ca], ex[e], days), daily(E, O, Bt, T, 1, [ca], ex[e], days, coin)
        say(f"   +{e[0]}/-{e[1]} add {'/'.join(map(str, e[2]))}")
        for sz in SIZES: say(f"      {sz:2d} MNQ  bot  {fmt(run(d, sz))}\n             coin {fmt(run(dc, sz))}")
    say("\n## B - the whole family of his shape (576 bots, no confirmations), net $ a year per path")
    keep = [k for k, (tg, sl, ad, to) in enumerate(EF.EXITS) if tg <= 10 and sl >= 55 and ad in ((), (20,), (40,), (20, 40))]
    rows = []; y = days.year
    for t in range(len(EF.TRIG)):
        for mode in (0, 1):
            for k in keep:
                d, dc = daily(E, O, Bt, t, mode, [], k, days), daily(E, O, Bt, t, mode, [], k, days, coin)
                r = dict(bot=f"{EF.TRIG[t]} {'CONT' if mode == 0 else 'REV'} +{EF.EXITS[k][0]}/-{EF.EXITS[k][1]} add {'/'.join(map(str, EF.EXITS[k][2])) or '-'}")
                for sz in (10,):
                    r["real"] = run(d, sz)["net"]; r["coin"] = run(dc, sz)["net"]
                    r["seen"] = run(d[y <= 2024], sz)["net"]; r["hold"] = run(d[y >= 2025], sz)["net"] if (y >= 2025).sum() > HOR else np.nan
                rows.append(r)
        print(f"   {EF.TRIG[t]} done ({(time.time() - t0) / 60:.0f} min)", flush=True)
    R = pd.DataFrame(rows)
    say(f"   10 MNQ: median net a year  bot ${R.real.median():+,.0f} | coin ${R.coin.median():+,.0f} | bots above their coin twin {np.mean(R.real > R.coin):.0%} | bots with net > 0 {np.mean(R.real > 0):.0%}")
    say("   top 10 by net on 2018-2024, then 2025-26 (never used to pick):")
    for r in R.sort_values("seen", ascending=False).head(10).itertuples():
        say(f"      {r.bot:40s} | 2018-24 ${r.seen:+7,.0f} | 2025-26 ${r.hold:+7,.0f} | coin twin 2018-26 ${r.coin:+7,.0f}")
    say(f"\nREAD: 'net' = mean over paths of (payouts received - evaluation fees) in one year. If the coin twins net about as much,")
    say("the money is the prop structure (losses capped at the fee, wins withdrawn), not the bot; then any bot of this shape")
    say("would do, and the firm's rules (payout limits, consistency, account bans) decide the real result.")
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "eliav_payout.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
