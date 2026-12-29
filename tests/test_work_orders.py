"""Checks the bonding rules. Run: python tests/test_work_orders.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.work_orders import get_lot, open_work_orders, prepare_work_orders, split_quantity

# quantity: (work orders, units that wait)
CASES = {
    90: ([16, 16, 16, 16, 16, 10], 0),
    74: ([16, 16, 16, 16, 10], 0),
    25: ([16, 9], 0),
    21: ([16, 5], 0),
    20: ([16], 4),
    18: ([16], 2),
    16: ([16], 0),
    5: ([5], 0),
    4: ([], 4),
    0: ([], 0),
}
for quantity, expected in CASES.items():
    result = split_quantity(quantity)
    assert (result["orders"], result["waiting"]) == expected, (quantity, result)

for quantity in range(1000):  # no units get lost, and every order is 5-16
    result = split_quantity(quantity)
    assert sum(result["orders"]) + result["waiting"] == quantity
    assert all(5 <= q <= 16 for q in result["orders"])

assert "error" in split_quantity(-3)
assert "error" in split_quantity("90")
assert get_lot("MS-X1A01-L200AB") == {"lot": "L200AB"}
assert "error" in get_lot("ABC")

plan = prepare_work_orders("MS-X1A01-L200AB", 90)
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "orders.csv"
    assert "error" in open_work_orders(plan["forms"], file=file)
    assert not file.exists()  # nothing is saved without approval
    first = open_work_orders(plan["forms"], approved=True, file=file)["opened"]
    second = open_work_orders(plan["forms"][:1], approved=True, file=file)["opened"]
    assert [o["order_number"] for o in first + second] == list(range(500001, 500008))
    bad = [dict(plan["forms"][0], quantity=17)]
    assert "error" in open_work_orders(bad, approved=True, file=file)

print("All checks passed")
