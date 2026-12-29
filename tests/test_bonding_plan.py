"""Checks reading and filtering the Excel file. Run: python tests/test_bonding_plan.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.bonding_plan import get_bonding_to_open
from tools.work_orders import prepare_work_orders

result = get_bonding_to_open()
found = {row["item"]: row["quantity"] for row in result["items"]}
assert found["MS-X1A01-L200AB"] == 90
assert found["MS-X1A08-L207AE"] == 36                 # 35.7 is rounded
for item in ["MS-X1A06-L205AD", "MS-X1A07-L206AE", "MS-X1A09-L208AF"]:
    assert item not in found                          # 0, minus 9 and 0.4 are filtered out
assert {p["item"] for p in result["problems"]} == {"MS-X1A10-L209AF", "MS-X1A11-L210AG"}
assert all(quantity > 0 for quantity in found.values())

assert get_bonding_to_open("ms-x1a02-l201ab")["items"][0]["quantity"] == 20
assert get_bonding_to_open("MS-X1A06-L205AD")["items"][0]["quantity"] == 0
assert "MS-X1A01-L200AB" in get_bonding_to_open("MS-X1A01-L200A")["similar_items"]
assert "error" in get_bonding_to_open(file="missing.xlsx")

for item, quantity in found.items():                  # every item can become work orders
    plan = prepare_work_orders(item, quantity)
    assert sum(f["quantity"] for f in plan["forms"]) + plan["waiting"] == quantity
print("All checks passed")
