"""Reads the Excel file and filters the items that need bonding."""
import difflib
import math
from pathlib import Path

from openpyxl import load_workbook

PLAN_FILE = Path(__file__).resolve().parent.parent / "data" / "bonding_plan.xlsx"
ITEM_COLUMN = "Bonding"
QTY_COLUMN = "Bonding to Open"


def get_bonding_to_open(item=None, file=PLAN_FILE):
    """Items where "Bonding to Open" is above 0. With an item name: only that item."""
    try:
        book = load_workbook(file, read_only=True, data_only=True)
        rows = list(book.active.iter_rows(values_only=True))
        book.close()
    except (OSError, KeyError, ValueError):
        return {"error": f"Cannot read the Excel file {Path(file).name}"}
    header = list(rows[0]) if rows else []
    if ITEM_COLUMN not in header or QTY_COLUMN not in header:
        return {"error": f"The file must have the columns '{ITEM_COLUMN}' and '{QTY_COLUMN}'"}
    item_at, qty_at = header.index(ITEM_COLUMN), header.index(QTY_COLUMN)

    quantities, problems = {}, []
    for row in rows[1:]:
        name, value = row[item_at], row[qty_at]
        if not name:  # the total row has no item
            continue
        name = str(name).strip().upper()
        if type(value) not in (int, float):
            problems.append({"item": name, "problem": f"No number in '{QTY_COLUMN}': {value!r}"})
        else:
            quantities[name] = max(0, math.floor(value + 0.5))  # whole units, like Excel shows

    if item is None:
        return {"items": [{"item": n, "quantity": q} for n, q in quantities.items() if q > 0],
                "problems": problems}
    name = str(item).strip().upper()
    if name in quantities:
        return {"items": [{"item": name, "quantity": quantities[name]}], "problems": []}
    for problem in problems:
        if problem["item"] == name:
            return {"items": [], "problems": [problem]}
    close = difflib.get_close_matches(name, quantities, n=3)
    return {"error": f"Item {item!r} is not in the file.", "similar_items": close}
