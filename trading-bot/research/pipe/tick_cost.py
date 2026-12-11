"""PRICE CHECK ONLY - asks Databento what the tick data would cost. Downloads nothing, buys nothing.
Needs DATABENTO_API_KEY already set on this PC (it is read from the environment, never printed or saved).
    python pipe\\tick_cost.py [start end [NQ.FUT,GC.FUT]]
Schemas: trades = every trade | tbbo = every trade + the best bid/ask just before it (what we want) | mbp-1 = every change of the best bid/ask.
"""
import os, sys
try:
    import databento as db
except ImportError:
    sys.exit("pip install databento   (then run again)")
if not os.environ.get("DATABENTO_API_KEY"): sys.exit("DATABENTO_API_KEY is not set on this PC - stopping.")
c = db.Historical()
START, END = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("2025-01-01", "2026-12-11")
tot = {}
for sym in (sys.argv[3].split(",") if len(sys.argv) > 3 else ("MNQ.FUT", "MGC.FUT", "NQ.FUT", "GC.FUT")):
    for schema in ("trades", "tbbo", "mbp-1"):
        try:
            usd = c.metadata.get_cost(dataset="GLBX.MDP3", symbols=[sym], stype_in="parent", schema=schema, start=START, end=END)
            gb = c.metadata.get_billable_size(dataset="GLBX.MDP3", symbols=[sym], stype_in="parent", schema=schema, start=START, end=END) / 1e9
            print(f"{sym:8s} {schema:7s} {START}..{END}  ${usd:>9,.2f}   {gb:6.1f} GB")
        except Exception as e:
            print(f"{sym:8s} {schema:7s} error: {e}")
print("\nNothing was bought. Send these lines back.")
