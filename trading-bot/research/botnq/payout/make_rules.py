"""Writes rules_mffu.json: six MFFU account profiles, every number with its source and status. Read 24 Dec 2026.
status: official = on MFFU's own pages | conflict = MFFU's pages disagree, the stricter value is used (except the Rapid funded floor: the three help articles are used, the stricter reading is a row in results.md) | third = third-party page only |
missing = not found, the value is an assumption. Corrections from the dashboard go to rules_user.json and win over this file."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); HC = "https://help.myfundedfutures.com/en/articles/"
R = {50: HC + "13134709-rapid-plan-50k-a-comprehensive-look", 100: HC + "13286542-rapid-plan-100k-a-comprehensive-look", 150: HC + "13286582-rapid-plan-150k-a-comprehensive-look"}
PRO = HC + "17573707-comprehensive-look-into-redesigned-pro-plan"; PR, PP = "https://myfundedfutures.com/plans/rapid", "https://myfundedfutures.com/plans/pro"
PAY = HC + "13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts"; NEWS = HC + "8230009-news-trading-policy"; FAIR = HC + "8444599-fair-play-and-prohibited-trading-practices"; HOURS = HC + "9558251-permitted-times-to-trade"; FF = "https://fundedfast.com/firms/my-funded-futures"; RES = HC + "16596406-understanding-the-difference-between-account-resets-and-renewals"
def f(v, st, src, note=""): return dict(value=v, status=st, source=src, note=note)
P = {}
for k, tg, ml, ev, fu, price in ((50, 3000, 2000, 40, 30, 209), (100, 6000, 3000, 80, 60, 356), (150, 9000, 4500, 100, 80, 463)):
    a = R[k]
    P[f"rapid{k}"] = dict(name=f"MFFU Rapid {k}K", size=f(k * 1000, "official", PR), price=f(price, "conflict" if k == 50 else "third", PR if k == 50 else FF, "list price; the page also shows a $125 promotion" if k == 50 else "older reviews say $267 / $347"),
        activation=f(0, "official", PR), reset=f(None, "missing", RES, "no price published; the simulation buys a new evaluation at full price"),
        eval_target=f(tg, "official", a), eval_max_loss=f(ml, "official", a), eval_loss_type=f("eod", "official", a), eval_lock=f(0, "official", PR, "the floor stops at the starting balance"), eval_min_days=f(2, "official", a), eval_consistency=f(.5, "official", a, "best day at most 50 % of the profit"),
        eval_max_micros=f(ev, "conflict" if k != 100 else "official", PR, "the help article says 50 for accounts bought before 8 Dec 2026" if k == 50 else ""),
        fund_max_loss=f(ml, "official", a), fund_loss_type=f("intraday", "official", a, "trails open profit"), fund_lock=f(100, "conflict", a, "the FAQ on the plan page says it locks only after the first payout"), fund_max_micros=f(fu, "conflict", PR, f"the help article says {dict([(50, 50), (100, 80), (150, 100)])[k]}"),
        buffer=f(ml + 100, "official", PAY), above_buffer_only=f(True, "missing", PAY, "not stated; assumed that only profit above the buffer is paid"), payout_every_days=f(1, "official", PAY), payout_min=f(500, "official", PAY), payout_cap=f(None, "missing", PAY, "no cap found; none used"),
        green_days=f(0, "missing", PAY, "no such rule found"), green_day_min=f(0, "missing", PAY, "no such rule found"), split=f(.9, "official", PAY), max_payouts=f(None, "missing", PAY, "goes live after $10,000 in one day or a risk-team review; no number of payouts found"),
        max_accounts=f(3, "conflict", a, "3 without a daily loss limit, 5 with it; the plan page says 5 for 25K / 50K"))
for k, tg, ml, mx, price in ((50, 3000, 2000, 30, 265), (100, 6000, 3000, 60, 401), (150, 9000, 4500, 90, 557)):
    P[f"pro{k}"] = dict(name=f"MFFU Pro {k}K", size=f(k * 1000, "official", PP), price=f(price, "conflict" if k == 50 else "third", PP if k == 50 else FF, "list price; the page also shows a $159 promotion" if k == 50 else ""),
        activation=f(0, "official", PP), reset=f(None, "missing", RES, "no price published; the simulation buys a new evaluation at full price"),
        eval_target=f(tg, "official", PRO), eval_max_loss=f(ml, "official", PRO), eval_loss_type=f("eod", "official", PRO), eval_lock=f(0, "missing", PRO, "not stated for Pro; taken from Rapid"), eval_min_days=f(2, "official", PRO), eval_consistency=f(.5, "official", PRO), eval_max_micros=f(mx, "official", PRO),
        fund_max_loss=f(ml, "official", PRO), fund_loss_type=f("eod", "official", PRO), fund_lock=f(None, "official", PRO, "locks at +$100 after the first payout, trails until then"), fund_max_micros=f(mx, "conflict", PP, f"the help article says {mx//10} minis or {mx//10} micros; use NQ minis for multiples of 10"),
        buffer=f(ml + 100, "official", PAY), above_buffer_only=f(True, "missing", PAY, "not stated; assumed that only profit above the buffer is paid"), payout_every_days=f(14, "official", PAY), payout_min=f(1000, "official", PAY), payout_cap=f(100000, "conflict", PRO, "per user or per cycle, the pages disagree"),
        green_days=f(0, "missing", PAY, "no such rule found"), green_day_min=f(0, "missing", PAY, "no such rule found"), split=f(.8, "official", PAY), max_payouts=f(3, "conflict", PRO, "three payouts in a row trigger a review for a live account; the simulation ends the account there"),
        max_accounts=f(1, "official", PRO, "one active funded account per size"))
G = dict(news_flat_minutes=f(2, "official", NEWS, "funded only: flat 2 minutes before and after FOMC, FOMC minutes, the employment report and CPI"), flat_by=f("16:10 ET", "official", HOURS),
    short_trades=f("no minimum time found", "missing", FAIR, "HFT is banned, and so is using tight brackets to profit from missing slippage; a 2024 MFFU post, known only from a search summary, bans micro scalping on seconds"),
    bots=f("allowed with your own settings", "official", FAIR), same_bot_several_accounts=f("not stated", "missing", FAIR, "copying other traders is banned; copying between your own accounts is not addressed"), max_evaluations=f(None, "missing", FAIR))
json.dump(dict(read="2026-12-24", general=G, profiles=P), open(os.path.join(H, "rules_mffu.json"), "w", encoding="utf8"), indent=1)
print({k: sum(isinstance(x, dict) and x["status"] == s for q in P.values() for x in q.values()) for s in ("official", "conflict", "third", "missing") for k in (s,)})
