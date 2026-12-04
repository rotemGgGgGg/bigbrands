"""Is it ACE's LEVELS, or any pullback? Same engine (sp_v8), same real Databento prices + volume, same setups (London
sweep, legs, S1/S2/S3) - only the levels change:
  real         the model: value area picks 0.5 or 0.588, entry there, stop / target from LEVELS
  no_va        value area ignored: always 0.5 (no filter, no level choice)
  va_coin      value area still filters, but 0.5 / 0.588 picked by a coin (5 seeds)
  va_swapped   value area mapping reversed (where it says 0.588 take 0.5 and the other way round)
  fib -0.15 / -0.08 / +0.08 / +0.15   every entry, stop and target moved by that much of the leg (same R shape),
               value-area filter unchanged
If ACE's levels matter, 'real' beats every row below it, period by period. If the moved levels do as well, the edge
is generic pullback / mean reversion, not ACE.  1-min re-resolved R (conservative | optimistic), before costs.
    python spmodel\\sp_levels.py     (~20-40 min)  -> spmodel\\sp_levels_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "../../backtest"))
import sp_v8 as v
from sp_vol import minutes, bars5, resolve, stats, NY
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
LEV0, CHOOSE0 = dict(v.LEVELS), v.choose_level
import builtins
v.abs = lambda x: max(builtins.abs(x), 1e-9)          # a zero-risk setup (tiny leg) must not crash the engine; dropped below


def variant(name, rng=None):
    v.LEVELS = dict(LEV0); v.choose_level = CHOOSE0
    if name == "no_va":
        v.choose_level = lambda scen, va, p: 0.5
    elif name == "va_coin":
        v.choose_level = lambda scen, va, p: (lambda x: x if x <= 0 or scen == 3 else float(rng.choice([0.5, 0.588])))(CHOOSE0(scen, va, p))
    elif name == "va_swapped":
        v.choose_level = lambda scen, va, p: (lambda x: {0.5: 0.588, 0.588: 0.5}.get(x, x) if scen != 3 else x)(CHOOSE0(scen, va, p))
    elif name.startswith("fib"):
        dlt = float(name[3:]); m = {0.5: round(0.5 + dlt, 3), 0.588: round(0.588 + dlt, 3)}
        v.LEVELS = {m[k]: (s + dlt, t + dlt) for k, (s, t) in LEV0.items()}
        v.choose_level = lambda scen, va, p: (lambda x: m.get(x, x))(CHOOSE0(scen, va, p))


if __name__ == "__main__":
    m = minutes(); b = bars5(m, "VOL"); say(f"Databento NQ {m.index[0]:%Y-%m-%d} .. {m.index[-1]:%Y-%m-%d}, real volume, 5-min bars {len(b):,}")
    cfgs = {"B London 02:00-09:30": v.Params(check=False, ldn_start=120, ldn_end=570, ldn_min_bars=75), "A London 00:00-06:00": v.Params(check=False)}
    periods = [("2011-19", "2011-01-01", "2020-01-01"), ("2020-22", "2020-01-01", "2023-01-01"), ("2023-24", "2023-01-01", "2025-01-01"), ("2025-26", "2025-01-01", "2027-01-01")]
    names = ["real", "no_va", "va_coin", "va_swapped", "fib-0.15", "fib-0.08", "fib+0.08", "fib+0.15"]
    for cname, p in cfgs.items():
        say(f"\n######## {cname}   cells: conservative | optimistic  (n, win, avg R, t)")
        for nm in names:
            runs = range(5) if nm == "va_coin" else range(1)
            trs = []
            for k in runs:
                variant(nm, np.random.default_rng(70 + k)); res = v.run(b, p); tr = pd.DataFrame(res.trades)
                if tr.empty: continue
                tr = tr[(tr.stop - tr.entry).abs() >= 1.0].copy()     # drop setups with < 1 pt of risk
                tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True).dt.tz_convert(NY); tr["r1"] = resolve(tr, m); tr["r1o"] = resolve(tr, m, True); trs.append(tr)
            variant("real")
            if not trs: say(f"   {nm:11} no trades"); continue
            tr = pd.concat(trs); say(f"   {nm}{' (5 seeds pooled)' if nm == 'va_coin' else ''}")
            for lab, a, z in periods:
                x = tr[(tr.entry_time >= pd.Timestamp(a, tz=NY)) & (tr.entry_time < pd.Timestamp(z, tz=NY))]
                say(f"      {lab:8} {stats(x.r1.values):52} | {stats(x.r1o.values)}")
    say("\nRead: ACE's levels matter only if 'real' beats no_va, va_coin, va_swapped and the moved fibs in most periods.")
    open(os.path.join(H, "sp_levels_results.txt"), "w").write("\n".join(OUT) + "\n")
