"""Creates the invented Excel file that the agent reads every morning.

Run: python data/generate.py
The items and numbers are not real. The seed is fixed, so the values never change.
"""
import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

SEED = 11
FILE = Path(__file__).resolve().parent / "bonding_plan.xlsx"
START = date(2026, 12, 30)
# Column F is the item name. Column I is what we need to open, and it equals
# Backlog + Safety Stock - Bonded - In Process.
HEADERS = ["Type", "Thickness", "Safety Stock", "Backlog", "Due Date", "Bonding",
           "Bonded", "In Process", "Bonding to Open"]

# Cases we put in on purpose: item -> the value in "Bonding to Open"
SPECIAL_CASES = {
    "MS-X1A01-L200AB": 90,        # 5 orders of 16 and one of 10
    "MS-X1A02-L201AB": 20,        # one order of 16, and 4 wait
    "MS-X1A03-L202AC": 4,         # less than 5: only waits
    "MS-X1A04-L203AC": 5,         # exactly the minimum
    "MS-X1A05-L204AD": 16,        # exactly the maximum
    "MS-X1A06-L205AD": 0,         # nothing to open
    "MS-X1A07-L206AE": -9,        # we have more than we need
    "MS-X1A08-L207AE": 36,        # two orders of 16, and 4 wait
    "MS-X1A09-L208AF": -2,        # a little more than we need
    "MS-X1A10-L209AF": "Check",   # text instead of a number
    "MS-X1A11-L210AG": None,      # empty cell
}


def build_rows():
    rng = random.Random(SEED)
    items = list(SPECIAL_CASES.items())
    for i in range(12, 41):
        item = f"MS-Y{rng.randint(1, 5)}B{i:02d}-L{200 + i}{rng.choice('AB')}{rng.choice('CDEF')}"
        items.append((item, rng.choice([0, 0, 0, rng.randint(1, 120)])))
    rng.shuffle(items)
    rows = []
    for item, to_open in items:
        need = to_open if isinstance(to_open, int) else 0
        bonded, in_process = rng.randint(10, 40), rng.randint(0, 10)
        safety = min(rng.randint(0, 20), need + bonded + in_process)
        backlog = need + bonded + in_process - safety
        due = START + timedelta(days=rng.randint(0, 21))
        rows.append([item.split("-")[1][:2], rng.choice([50, 100]), safety, backlog, due,
                     item, bonded, in_process, to_open])
    return rows


def main():
    rows = build_rows()
    total = sum(r[-1] for r in rows if isinstance(r[-1], int))
    book = Workbook()
    sheet = book.active
    sheet.title = "Bonding Plan"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    sheet.append([None] * (len(HEADERS) - 1) + [total])  # a total row with no item, like in the real file
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for letter, width in zip("ABCDEFGHI", [8, 11, 14, 10, 13, 22, 10, 12, 17]):
        sheet.column_dimensions[letter].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:I{len(rows) + 1}"
    book.save(FILE)
    print(f"{FILE.name}: {len(rows)} items")


if __name__ == "__main__":
    main()
