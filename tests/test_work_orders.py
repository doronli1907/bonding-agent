"""Checks the bonding rules. Run: python tests/test_work_orders.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.demo import add_mistakes
from tools.work_orders import (check_opened, find_orders, get_lot, open_work_orders,
                               prepare_work_orders, split_quantity)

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

ITEM = "MS-X1A01-L200AB"  # the Excel file asks for 90
forms = prepare_work_orders(ITEM, 90)["forms"]
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "orders.csv"
    assert "error" in open_work_orders(forms, file=file)
    assert not file.exists()                          # nothing is saved without approval

    first = open_work_orders(forms[:2], approved=True, file=file)["opened"]
    check = check_opened(ITEM, file)
    assert check["items"][0]["left_to_open"] == 58
    assert check["issues"] == [{"item": ITEM, "problem": "missing", "quantity": 58}]

    assert "error" in open_work_orders(forms, approved=True, file=file)  # more than is left
    second = open_work_orders(forms[2:], approved=True, file=file)["opened"]
    assert [o["order_number"] for o in first + second] == list(range(500001, 500007))
    assert check_opened(ITEM, file)["issues"] == []
    assert "error" in open_work_orders([dict(forms[0], quantity=17)], approved=True, file=file)

with tempfile.TemporaryDirectory() as folder:         # one approval for the whole day
    file = Path(folder) / "orders.csv"
    every = [form for row in check_opened(file=file)["items"]
             for form in prepare_work_orders(row["item"], row["left_to_open"])["forms"]]
    assert len(open_work_orders(every, approved=True, file=file)["opened"]) == 39
    assert find_orders(file=file)["total_quantity"] == 595
    assert find_orders(day="2020-01-01", file=file)["orders"] == []
    assert find_orders(status="Closed", file=file)["orders"] == []
    check = check_opened(file=file)
    assert check["issues"] == []
    assert check["totals"] == {"needed": 611, "opened": 595, "left_to_open": 0,
                               "waiting": 16, "opened_too_much": 0}
    assert "error" in open_work_orders(every, approved=True, file=file)  # a double click

    add_mistakes(file)                                # the check finds all three mistakes
    problems = {issue["problem"] for issue in check_opened(file=file)["issues"]}
    assert problems == {"missing", "opened too much", "wrong lot"}

print("All checks passed")
