"""Splits bonding quantities into work orders, fills the form and saves it.

The rules:
  * A work order holds 5 to 16 units.
  * Fill orders of 16 first. What is left opens one more order if it is 5 or more.
  * Less than 5 is not opened. It waits until more units are needed.
"""
import csv
import threading
from datetime import date
from pathlib import Path

from tools.bonding_plan import PLAN_FILE, get_bonding_to_open

MIN_QTY = 5
MAX_QTY = 16
SITE = "100"          # invented site number, not a real one
ORDER_TYPE = "Bonding"
STATUS = "Released"   # every new bonding order opens with this status
FIRST_ORDER = 500001
ORDERS_FILE = Path(__file__).resolve().parent.parent / "data" / "work_orders.csv"
FIELDS = ["order_number", "type", "site", "item", "quantity", "lot", "status", "date"]
LOCK = threading.Lock()


def split_quantity(quantity):
    """Splits a quantity into work orders. 90 -> five orders of 16 and one of 10."""
    if type(quantity) is not int or quantity < 0:
        return {"error": f"Quantity must be a whole number, 0 or more. Got: {quantity!r}"}
    orders = [MAX_QTY] * (quantity // MAX_QTY)
    left = quantity % MAX_QTY
    if left >= MIN_QTY:
        orders.append(left)
        left = 0
    return {"quantity": quantity, "orders": orders, "waiting": left}


def get_lot(item):
    """The lot is the last part of the item name: MS-X1A01-L200AB -> L200AB."""
    parts = str(item).strip().upper().split("-")
    if len(parts) < 2 or not all(parts):
        return {"error": f"Cannot find a lot in the item name: {item!r}"}
    return {"lot": parts[-1]}


def prepare_work_orders(item, quantity):
    """Fills the forms for one item. Nothing is saved here."""
    lot = get_lot(item)
    if "error" in lot:
        return lot
    split = split_quantity(quantity)
    if "error" in split:
        return split
    forms = [{"site": SITE, "item": str(item).strip().upper(), "quantity": qty,
              "lot": lot["lot"], "status": STATUS} for qty in split["orders"]]
    return {"forms": forms, "waiting": split["waiting"]}


def _read_orders(file):
    if not Path(file).exists():
        return []
    with open(file, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def next_order_number(file=ORDERS_FILE):
    """The number that the system gives to the next work order."""
    return max((int(row["order_number"]) for row in _read_orders(file)), default=FIRST_ORDER - 1) + 1


def find_orders(order_type=ORDER_TYPE, status=STATUS, day=None, file=ORDERS_FILE):
    """Searches the system, like the search page: type, status and date (today by default)."""
    day = day or date.today().isoformat()
    orders = [row for row in _read_orders(file)
              if (row["type"], row["status"], row["date"]) == (order_type, status, day)]
    return {"orders": orders, "total_quantity": sum(int(row["quantity"]) for row in orders)}


def check_opened(item=None, file=ORDERS_FILE, plan_file=PLAN_FILE):
    """The final check: compares today's orders in the system with the Excel file."""
    plan = get_bonding_to_open(item, plan_file)
    if "error" in plan:
        return plan
    opened = find_orders(file=file)["orders"]
    needs = {row["item"]: row["quantity"] for row in plan["items"]}
    rows, issues = [], []
    for name, needed in needs.items():
        done = sum(int(row["quantity"]) for row in opened if row["item"] == name)
        split = split_quantity(max(0, needed - done))
        left, extra = sum(split["orders"]), max(0, done - needed)
        rows.append({"item": name, "needed": needed, "opened": done, "left_to_open": left,
                     "waiting": split["waiting"], "opened_too_much": extra})
        if extra:
            issues.append({"item": name, "problem": "opened too much", "quantity": extra})
        elif left and opened:
            issues.append({"item": name, "problem": "missing", "quantity": left})
    for row in opened:
        if item is not None and row["item"] not in needs:
            continue
        number, qty = row["order_number"], int(row["quantity"])
        if row["item"] not in needs:
            issues.append({"item": row["item"], "order": number, "problem": "not in the Excel file"})
        if row["lot"] != get_lot(row["item"]).get("lot"):
            issues.append({"item": row["item"], "order": number, "problem": "wrong lot"})
        if not MIN_QTY <= qty <= MAX_QTY:
            issues.append({"item": row["item"], "order": number, "problem": "quantity is not 5-16"})
    totals = {key: sum(row[key] for row in rows) for key in
              ("needed", "opened", "left_to_open", "waiting", "opened_too_much")}
    return {"items": rows, "totals": totals, "issues": issues, "problems": plan["problems"]}


def open_work_orders(forms, approved=False, file=ORDERS_FILE, plan_file=PLAN_FILE):
    """Saves all the orders after one approval. Never opens more than the Excel file needs."""
    if approved is not True:
        return {"error": "Not opened. The user must approve first."}
    if not forms:
        return {"error": "There are no work orders to open."}
    asked = {}
    for form in forms:
        qty, item = form.get("quantity"), form.get("item", "")
        if type(qty) is not int or not MIN_QTY <= qty <= MAX_QTY:
            return {"error": f"A work order must have {MIN_QTY}-{MAX_QTY} units. Got: {qty!r}"}
        if form.get("lot") != get_lot(item).get("lot"):
            return {"error": f"The lot does not match the item {item!r}"}
        asked[item] = asked.get(item, 0) + qty

    with LOCK:  # a double click on Approve must not open the orders twice
        for item, qty in asked.items():
            check = check_opened(item, file, plan_file)
            if "error" in check:
                return check
            row = check["items"][0] if check["items"] else {"left_to_open": 0}
            if qty > row["left_to_open"]:
                return {"error": f"{item}: only {row['left_to_open']} units are left to open today."}
        saved = _read_orders(file)
        number = next_order_number(file)
        new = [{"order_number": number + i, "type": ORDER_TYPE, "site": SITE, "item": form["item"],
                "quantity": form["quantity"], "lot": form["lot"], "status": STATUS,
                "date": date.today().isoformat()}
               for i, form in enumerate(forms)]
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        with open(file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(saved + new)
    return {"opened": new}
