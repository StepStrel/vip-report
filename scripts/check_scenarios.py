"""Check report/data.json against the planted scenarios (private answer key).

Prints PASS/FAIL per scenario. The answer key is not in the public repo:
re-create it any time with `python3 data/generate_clients.py`.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
key_path = ROOT / ".answer_key" / "planted_scenarios.json"
if not key_path.exists():
    raise SystemExit("No answer key. Run: python3 data/generate_clients.py")
k = json.loads(key_path.read_text())
d = json.loads((ROOT / "report" / "data.json").read_text())
reason = {m["client_id"]: m["reason"] for m in d["movers"]}
a = d["activation"]

checks = {
    "1. Dormant VIPs (all 40 found in 08)": d["dormant_count"] >= len(k["dormant_clients"]),
    "2. Product shift (3 clients)": all(reason.get(c, "").startswith("product shift") for c in k["product_shift_clients"]),
    "3. Real decliner escalated": reason.get(k["real_decliner"], "").startswith("real decline"),
    "4a. Duplicated day caught": k["data_error"]["duplicated_client"] in d["data_quality"]["duplicate_clients"]
        and reason.get(k["data_error"]["duplicated_client"], "data error").startswith("data error"),
    "4b. Null + negative rows counted": d["data_quality"]["null_rows"] == 4 and d["data_quality"]["negative_rows"] == 3,
    "5. Activation 21 / 36 / 24": (a["within_7d"], a["within_30d"], a["never"]) == (
        k["activation"]["fast_0_7d"], k["activation"]["fast_0_7d"] + k["activation"]["slow_8_30d"], k["activation"]["never"]),
}
for name, ok in checks.items():
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
others = [c for c, r in reason.items() if r.startswith("real decline") and c != k["real_decliner"]]
if others:
    print(f"NOTE  extra 'real decline' clients (not planted): {others}. Check your threshold.")
