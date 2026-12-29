"""Adds mistakes on purpose, to show in the demo that the final check finds them."""
import csv

from tools.work_orders import FIELDS, ORDERS_FILE


def add_mistakes(file=ORDERS_FILE):
    """Deletes one order, opens one order twice and changes one lot."""
    with open(file, newline="", encoding="utf-8") as f:
        orders = list(csv.DictReader(f))
    missing = next(o for o in orders if o["item"] == "MS-X1A01-L200AB")
    twice = next(o for o in orders if o["item"] == "MS-X1A05-L204AD")
    wrong = next(o for o in orders if o["item"] == "MS-X1A04-L203AC")
    wrong["lot"] = "L999ZZ"
    orders.remove(missing)
    orders.append(dict(twice, order_number=int(orders[-1]["order_number"]) + 1))
    with open(file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(orders)
