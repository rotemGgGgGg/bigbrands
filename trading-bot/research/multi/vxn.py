"""Free daily VXN (Nasdaq-100 implied volatility index) history from CBOE -> $EDGE_DATA/vxn.csv

    python multi/vxn.py
"""
import os, ssl, urllib.request
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv"
ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "edge-lab-research/1.0"}), context=ctx, timeout=60) as r:
    body = r.read()
os.makedirs(DATA, exist_ok=True); open(DATA + "vxn.csv", "wb").write(body)
print(f"saved {len(body.splitlines()) - 1} days -> {DATA}vxn.csv")
