# Prop Hunt - results

Goal: high win rate, one loss <= ~4 wins, an edge above the coin line (win rate > L/(L+1)) on 2020-26.

## Run 1 (04.12.2026, NQ 2011-26, hunt.py)
All 10 setups fail on 2020-26. None beats the coin line; none beats the same minutes with a random side by a margin.
Closest to zero: vwap_pullback (TP30 L3: 74.7% vs coin 75%, avg -0.005 TP), bot_fade (TP30 L2: avg -0.002).
Every chosen config was the largest target (30 pts) - bigger targets only dilute the fixed cost.

## Prop account sim (botnq/fp_prop.py, Lucid Pro 25K funded rules, every start day = one account)
BOT NQ style, chosen on 2020-23, judged on 2024-26: payout in 24% of accounts, blown 89%, +$260 net per FUNDED account.
Placebo - same days / windows / size, random minute and side: +$318 mean (range -87..864), random >= real in 40%.
-> the money comes from the account structure (loss capped at the fee, one payout before the blow-up), not from the
   setup. Not counted yet: the evaluation (pass rate x price) - needs the eval rules.
