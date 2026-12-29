"""Creates the invented Excel file that the agent reads every morning.

Run: python data/generate.py
The items and numbers are not real. The seed is fixed, so the values never change.
"""
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

SEED = 11
FILE = Path(__file__).resolve().parent / "bonding_plan.xlsx"
HEADERS = ["Bonding", "Bonding to Open"]  # item name, quantity

# Cases we put in on purpose: item -> the value in "Bonding to Open"
SPECIAL_CASES = {
    "MS-X1A01-L200AB": 90,        # 5 orders of 16 and one of 10
    "MS-X1A02-L201AB": 20,        # one order of 16, and 4 wait
    "MS-X1A03-L202AC": 4,         # less than 5: only waits
    "MS-X1A04-L203AC": 5,         # exactly the minimum
    "MS-X1A05-L204AD": 16,        # exactly the maximum
    "MS-X1A06-L205AD": 0,         # nothing to open
    "MS-X1A07-L206AE": -9,        # we have more than we need
    "MS-X1A08-L207AE": 35.7,      # a fraction, like the formula gives: 36
    "MS-X1A09-L208AF": 0.4,       # rounds to 0: nothing to open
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
    return items


def main():
    rows = build_rows()
    total = sum(r[-1] for r in rows if isinstance(r[-1], (int, float)))
    book = Workbook()
    sheet = book.active
    sheet.title = "Bonding Plan"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(list(row))
    sheet.append([None, total])  # a total row with no item, like in the real file
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for letter, width in zip("AB", [24, 18]):
        sheet.column_dimensions[letter].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:B{len(rows) + 1}"
    book.save(FILE)
    print(f"{FILE.name}: {len(rows)} items")


if __name__ == "__main__":
    main()
