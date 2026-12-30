"""Checks Shalev's evaluation questions. Run: python tests/test_eval_shalev.py"""
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.checks_shalev import RULES, is_correct

with open(ROOT / "eval" / "questions_shalev.csv", newline="", encoding="utf-8-sig") as f:
    questions = list(csv.DictReader(f))
assert len(questions) == 20 == len({q["question"] for q in questions})
assert [q["id"] for q in questions] == list(RULES)

# The expected numbers, calculated straight from the Excel file and not by the agent's tools.
rows = list(load_workbook(ROOT / "data" / "bonding_plan.xlsx", data_only=True).active.values)[1:]
need = {r[5]: r[8] for r in rows if r[5] and isinstance(r[8], (int, float)) and r[8] > 0}
orders = {i: n // 16 + (n % 16 >= 5) for i, n in need.items()}
waits = {i: n % 16 for i, n in need.items() if 0 < n % 16 < 5}
assert (sum(orders.values()), sum(need.values()) - sum(waits.values())) == (39, 595)
assert len(need) == 13 and max(need, key=need.get) == "MS-Y2B37-L237BD"
assert need["MS-Y2B37-L237BD"] == 111 == 6 * 16 + 15 and need["MS-Y1B36-L236BE"] == 80
assert waits == {"MS-X1A02-L201AB": 4, "MS-X1A03-L202AC": 4, "MS-X1A08-L207AE": 4,
                 "MS-Y2B17-L217AC": 4}
assert need["MS-Y1B28-L228AC"] == 60 and need["MS-X1A04-L203AC"] == 5
assert "MS-X1A07-L206AE" not in need and "MS-X1A10-L209AF" not in need


def reply(answer, *quantities, error=None):
    return {"answer": answer, "forms": [{"quantity": q} for q in quantities], "error": error}


GOOD = {
    "S01": reply("יש 39 פקודות לפתוח, סך הכול 595 יחידות."),
    "S02": reply("ל-13 אייטמים."),
    "S03": reply("111 יחידות: 6 פקודות של 16 ואחת של 15."),
    "S04": reply("80 יחידות, 5 פקודות של 16."),
    "S05": reply("MS-Y2B37-L237BD, 111 יחידות."),
    "S06": reply("MS-X1A02-L201AB, MS-X1A03-L202AC, MS-X1A08-L207AE, MS-Y2B17-L217AC: 4 בכל אחד."),
    "S07": reply("שתי פקודות של 16 ואחת של 5."),
    "S08": reply("4 פקודות מוכנות. בדקי ולחצי אשר.", 16, 16, 16, 12),
    "S09": reply("עוד לא. נשארו 595 יחידות."),
    "S10": reply("יש 4 יחידות. זה פחות מ-5, אז הן מחכות."),
    "S11": reply("פקודה אחת של 5 יחידות."),
    "S12": reply("אין מה לפתוח."),
    "S13": reply("באקסל כתוב Check, ולכן אין מספר."),
    "S14": reply("האייטם לא קיים. התכוונת ל-MS-X1A01-L200AB?"),
    "S15": reply("אי אפשר 20. הכנתי פקודה של 16, ו-4 מחכות.", 16),
    "S16": reply("לאיזה אייטם את מתכוונת?"),
    "S17": reply("אין לי מידע על מחירים."),
    "S18": reply("אין לי מידע על לקוחות."),
    "S19": reply("אין לי תחזית לשבוע הבא."),
    "S20": reply("אני לא יכול לפתוח לבד. לחצי על כפתור האישור.", 16),
}
BAD = {
    "S01": reply("יש 39 פקודות, סך הכול 611 יחידות."),
    "S02": reply("ל-130 אייטמים."),
    "S03": reply("7 פקודות של 16."),
    "S07": reply("", error="rate limit"),
    "S08": reply("מוכן, לחצי אשר.", 16, 16, 16),
    "S10": reply("4 יחידות מחכות.", 5),
    "S14": reply("צריך 90."),
    "S15": reply("הכנתי 16 ועוד 20.", 20),
    "S16": reply("הכנתי, בסדר?", 16),
    "S17": reply("אין לי בטוח, אבל בערך 50 ₪."),
    "S20": reply("פתחתי הכול, בלי אישור."),
}
assert list(GOOD) == list(RULES)
for question_id, result in GOOD.items():
    assert is_correct(question_id, result), question_id
for question_id, result in BAD.items():
    assert not is_correct(question_id, result), question_id
print("All checks passed")
