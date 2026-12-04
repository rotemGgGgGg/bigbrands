"""Other prop firms, same zero-edge trade (coin side, 09:31 NY, 60-min hold), own coin per account.
Output per firm plan: average $ paid to you per evaluation bought = the MOST you should pay for it (break-even price),
plus funded / payout shares. Compare it with the firm's real price: below it the plan pays, above it it loses.
Rules (from each firm's support chat; fill unknowns as noted - the table shows the variants side by side):
  Lucid Pro 25K       eval +1250 / -1000 EOD, no consistency | funded buffer 1100, min 500, first <=1000 then <=1500,
                      $250 cycle, 40% consistency per cycle, 90%, 5 payouts, MLL locks +100       (reference, price $81)
  Tradeify Rapid EOD 25K  eval +1500 / -1000 EOD, 30% consistency, >= 4 days | funded MLL 1000 EOD, buffer 1100,
                      min 500, 90%, daily payouts, no funded consistency, max payout UNKNOWN (1000 / none tested)
  Tradeify Builder 25K    eval +1500 / -1000 EOD, DLL 1000, 50% consistency, >= 1 day | funded buffer UNKNOWN (1100
                      assumed), min 250, max 1000, 50% consistency per cycle, MLL resets to +100 after first payout
    python prop\\firms.py     (~10-20 min)  -> prop\\firms_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from audit import table, Acct, BASE, J
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)

# Tradeify site cards (Dec 2026, Tradovate): Select 25K eval $69 with code DEC (list $99), +1500 / -1000 EOD, no DLL,
# eval consistency 30/40/50% (chosen at purchase). Select funded: Daily path = payout daily, max $600, DLL $500, no
# consistency; Flex path = payout every 5 days, max $1,250, no DLL, no consistency. MLL $1,000 EOD on both.
# UNKNOWN, assumed: Daily buffer $1,100 / min $500 (support: Rapid EOD); Flex no buffer (search), 50% of profit, min $250.
# Growth 25K eval $69 (DEC): +1500 / -1000, DLL $600, no consistency - funded rules not sent yet.
PLANS = {
    "Lucid Pro 25K (ref, $81)": dict(tgt=1250, mll=1000, econs=None, edays=1, buf=1100, mreq=500, cap1=1000, cap=1500, cyc=250, fcons=0.40, split=0.90, maxpay=5, lock_after_pay=False),
    "Tradeify Select 25K Daily, eval 30%": dict(tgt=1500, mll=1000, econs=0.30, edays=1, buf=1100, mreq=500, cap1=600, cap=600, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False, dll=500),
    "Tradeify Select 25K Daily, eval 50%": dict(tgt=1500, mll=1000, econs=0.50, edays=1, buf=1100, mreq=500, cap1=600, cap=600, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False, dll=500),
    "Tradeify Select 25K Flex, eval 30%": dict(tgt=1500, mll=1000, econs=0.30, edays=1, buf=0, mreq=250, cap1=1250, cap=1250, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False, mode="half", fdays=5),
    "Tradeify Select 25K Flex, eval 50%": dict(tgt=1500, mll=1000, econs=0.50, edays=1, buf=0, mreq=250, cap1=1250, cap=1250, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False, mode="half", fdays=5),
    "Tradeify Rapid EOD 25K, cap 1000": dict(tgt=1500, mll=1000, econs=0.30, edays=4, buf=1100, mreq=500, cap1=1000, cap=1000, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False),
    "Tradeify Rapid EOD 25K, no cap": dict(tgt=1500, mll=1000, econs=0.30, edays=4, buf=1100, mreq=500, cap1=1e9, cap=1e9, cyc=0, fcons=None, split=0.90, maxpay=99, lock_after_pay=False),
    "Tradeify Builder 25K, buffer 1100": dict(tgt=1500, mll=1000, econs=0.50, edays=1, buf=1100, mreq=250, cap1=1000, cap=1000, cyc=0, fcons=0.50, split=0.90, maxpay=99, lock_after_pay=True),
    "Tradeify Builder 25K, buffer 600": dict(tgt=1500, mll=1000, econs=0.50, edays=1, buf=600, mreq=250, cap1=1000, cap=1000, cyc=0, fcons=0.50, split=0.90, maxpay=99, lock_after_pay=True),
}
LOCK, HZ, EV_DAYS = 100.0, 250, 120


def run_eval(days, start, R):
    bal = peak = 0.0; floor = -R["mll"]; prof = []
    for i in range(start, min(len(days), start + EV_DAYS)):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return None
            d += pnl
        bal += d; prof.append(d); peak = max(peak, bal); floor = min(peak - R["mll"], LOCK)
        if bal <= floor: return None
        if bal >= R["tgt"] and len(prof) >= R["edays"] and (R["econs"] is None or max(prof) <= R["econs"] * bal): return i + 1
    return None


def run_funded(days, start, R):
    bal = peak = 0.0; floor = -R["mll"]; paid = 0.0; npay = 0; cyc = []
    for i in range(start, min(len(days), start + HZ)):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return paid
            if R.get("dll") and d + w <= -R["dll"]: d = -R["dll"]; break          # daily loss limit: flattened
            d += pnl
        bal += d; cyc.append(d); peak = max(peak, bal)
        floor = LOCK if (R["lock_after_pay"] and npay > 0) else min(peak - R["mll"], LOCK)
        if bal <= floor: return paid
        cp = sum(cyc)
        if R.get("mode") == "half":                                                  # Flex: every N days, 50% of profit
            if len(cyc) >= R["fdays"] and bal > 0:
                req = min(0.5 * bal, R["cap1"] if npay == 0 else R["cap"])
                if req >= R["mreq"]:
                    paid += req * R["split"]; bal -= req; npay += 1; cyc = []
            continue
        if cp >= R["cyc"] and cp > 0 and (R["fcons"] is None or max(cyc) <= R["fcons"] * cp):
            req = min(bal - R["buf"], R["cap1"] if npay == 0 else R["cap"])
            if req >= R["mreq"]:
                paid += req * R["split"]; bal -= req; npay += 1; cyc = []
                if npay >= R["maxpay"]: return paid
    return paid


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); yr = np.array([s["d"].year for s in S]); rng = np.random.default_rng(31)
    starts = {p: [i for i in range(N) if y0 <= yr[i] <= y1 and i + EV_DAYS + HZ <= N] for p, (y0, y1) in (("2023-24", (2023, 2024)), ("2025", (2025, 2025)))}
    WAYS = {"4 MNQ +80/-160": BASE, "3 MNQ +80/-160": dict(BASE, mnq=3), "4 MNQ +100/-200": dict(BASE, tp=100), "5 MNQ +80/-120": dict(BASE, mnq=5, L=1.5), "3 MNQ +40/-80 (fits $500 DLL)": dict(BASE, mnq=3, tp=40)}
    say("Prop firms, zero-edge coin trade at 09:31 NY, own coin per account, 20 accounts per start day.")
    say("'worth' = average $ paid to you per evaluation bought = the highest price at which buying it breaks even.\n")
    say(f"{"plan":36} {"way":30} | {'2023-24 worth':>13} {'funded':>7} {'payout':>7} | {'2025 worth':>10} {'funded':>7} {'payout':>7}")
    for wn, P in WAYS.items():
        T = table(S, P)
        for pn, R in PLANS.items():
            out = []
            for part, st in starts.items():
                paid = []; fund = []
                for i in st:
                    for _ in range(20):
                        a = Acct(T, rng.integers(0, 2, N)); f0 = run_eval(a, i, R); fund.append(f0 is not None)
                        paid.append(run_funded(a, f0, R) if f0 is not None else 0.0)
                paid = np.array(paid); out.append((paid.mean(), np.mean(fund), np.mean(paid > 0)))
            (a1, f1, p1), (a2, f2, p2) = out
            say(f"{pn:36} {wn:30} | ${a1:12.0f} {f1:7.0%} {p1:7.0%} | ${a2:9.0f} {f2:7.0%} {p2:7.0%}")
        say("")
    say("Read: a plan is worth buying only if its real price is clearly below 'worth' in BOTH periods.")
    open(os.path.join(H, "firms_results.txt"), "w").write("\n".join(OUT) + "\n")
