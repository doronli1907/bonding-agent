"""Splits bonding quantities into work orders, fills the form and saves it.

The rules:
  * A work order holds 5 to 16 units.
  * Fill orders of 16 first. What is left opens one more order if it is 5 or more.
  * Less than 5 is not opened. It waits until more units are needed.
"""
import csv
from datetime import date
from pathlib import Path

MIN_QTY = 5
MAX_QTY = 16
SITE = "100"          # invented site number, not a real one
STATUS = "Released"   # every new bonding order opens with this status
FIRST_ORDER = 500001
ORDERS_FILE = Path(__file__).resolve().parent.parent / "data" / "work_orders.csv"
FIELDS = ["order_number", "site", "item", "quantity", "lot", "status", "date"]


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


def open_work_orders(forms, approved=False, file=ORDERS_FILE):
    """Saves the orders, only after the user pressed Approve in the app."""
    if approved is not True:
        return {"error": "Not opened. The user must approve first."}
    if not forms:
        return {"error": "There are no work orders to open."}
    for form in forms:
        qty = form.get("quantity")
        if type(qty) is not int or not MIN_QTY <= qty <= MAX_QTY:
            return {"error": f"A work order must have {MIN_QTY}-{MAX_QTY} units. Got: {qty!r}"}
        if form.get("lot") != get_lot(form.get("item", "")).get("lot"):
            return {"error": f"The lot does not match the item {form.get('item')!r}"}

    file = Path(file)
    saved = []
    if file.exists():
        with open(file, newline="", encoding="utf-8") as f:
            saved = list(csv.DictReader(f))
    number = max((int(row["order_number"]) for row in saved), default=FIRST_ORDER - 1)
    new = [{"order_number": number + i, "site": SITE, "item": form["item"],
            "quantity": form["quantity"], "lot": form["lot"], "status": STATUS,
            "date": date.today().isoformat()} for i, form in enumerate(forms, 1)]

    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(saved + new)
    return {"opened": new}
