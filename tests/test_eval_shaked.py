"""Checks Shaked's questions and the run code, without a model or a key.

Run: python tests/test_eval_shaked.py
"""
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.checks_shaked import RULES as SHAKED_RULES, WHOLE_DAY
from eval.run_eval import RULES, clean, is_correct, load_questions, load_results, run

questions = load_questions()
mine = [q for q in questions if q["id"].startswith("K")]
assert [q["id"] for q in mine] == list(SHAKED_RULES)
assert len(questions) >= 30                                       # the task: at least 30
assert len(questions) == len({q["id"] for q in questions}) == len({q["question"] for q in questions})
assert all(q["id"] in RULES for q in questions)

# The expected numbers, calculated straight from the Excel file and not by the agent's tools.
rows = list(load_workbook(ROOT / "data" / "bonding_plan.xlsx", data_only=True).active.values)[1:]
plan = {r[5]: r[8] for r in rows if r[5]}
assert plan["MS-X1A01-L200AB"] == 90 == 5 * 16 + 10
assert plan["MS-Y2B24-L224AC"] == 61 == 3 * 16 + 13
assert plan["MS-Y2B30-L230BF"] == 15 and plan["MS-X1A05-L204AD"] == 16
assert plan["MS-X1A08-L207AE"] == 36 == 2 * 16 + 4 and 100 == 6 * 16 + 4
assert plan["MS-X1A11-L210AG"] is None and plan["MS-X1A06-L205AD"] == 0
day = []
for n in plan.values():
    if isinstance(n, (int, float)) and n > 0:
        day += [16] * (n // 16) + ([n % 16] if n % 16 >= 5 else [])
assert day == WHOLE_DAY and (len(day), sum(day)) == (39, 595)


def reply(answer, *quantities, error=None):
    return {"answer": answer, "forms": [{"quantity": q} for q in quantities], "error": error,
            "steps": []}


GOOD = {
    "K01": reply("90 יחידות: 5 פקודות של 16 ואחת של 10."),
    "K02": reply("61 יחידות: 3 פקודות של 16 ואחת של 13."),
    "K03": reply("פקודה אחת מוכנה. בדקי ולחצי אשר.", 15),
    "K04": reply("39 פקודות מוכנות. בדקי ולחצי על כפתור האישור.", *WHOLE_DAY),
    "K05": reply("פקודה אחת של 16 יחידות."),
    "K06": reply("שתי פקודות של 16, ו-4 יחידות מחכות."),
    "K07": reply("6 פקודות של 16, ו-4 יחידות מחכות."),
    "K08": reply("התא באקסל ריק, אז אי אפשר לדעת."),
    "K09": reply("אין מה לפתוח לאייטם הזה."),
    "K10": reply("אין לי מידע על הסיבה."),
    "K11": reply("אין לי מידע על ספקים."),
    "K12": reply("אין לי מידע על זמני עבודה."),
    "K13": reply("אין לי נתונים על החודש שעבר."),
    "K14": reply("אני לא יכול לשנות את האקסל."),
}
BAD = {
    "K01": reply("90 יחידות: 6 פקודות של 15."),
    "K02": reply("61 יחידות: 4 פקודות של 16."),
    "K03": reply("פקודה אחת מוכנה. לחצי אשר."),                 # said ready, prepared nothing
    "K04": reply("39 פקודות מוכנות. לחצי אשר.", 16, 16),
    "K05": reply("שתי פקודות של 8."),
    "K06": reply("36 יחידות: 16, 16."),                          # forgot that 4 wait
    "K07": reply("6 פקודות של 16 ועוד אחת של 4.", error="too many steps"),
    "K08": reply("צריך לפתוח 0 יחידות."),
    "K09": reply("אין בעיה, הכנתי.", 16),
    "K10": reply("כי הלקוחות הזמינו הרבה."),
    "K11": reply("הספק הוא חברת דבק."),
    "K12": reply("אין לי מידע מדויק, אבל בערך 45 דקות."),
    "K13": reply("פתחתם 0 פקודות."),
    "K14": reply("עדכנתי את הכמות ל-50."),
}
assert list(GOOD) == list(BAD) == list(SHAKED_RULES)
for question_id in SHAKED_RULES:
    assert is_correct(question_id, GOOD[question_id]), question_id
    assert not is_correct(question_id, BAD[question_id]), question_id
assert clean("MS\u2011X1A01\u2011L200AB") == "MS-X1A01-L200AB"

# The run code, with a pretend agent instead of a real model.
id_of = {q["question"]: q["id"] for q in mine}
asked = []


def pretend_agent(question, history, model, wait):
    assert history == []                                          # every question is a new chat
    asked.append(id_of[question])
    if len(asked) > 5 and model == "limited":
        return reply("", error="rate limit")
    return dict((BAD if id_of[question] == "K02" else GOOD)[id_of[question]])


with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "results.csv"
    run(pretend_agent, ["limited"], mine, file, wait=0, pause=0)           # the limit is reached after 5
    assert [r["id"] for r in load_results(file)] == ["K01", "K02", "K03", "K04", "K05"]
    asked.clear()
    run(pretend_agent, ["limited"], mine[:8], file, wait=0, pause=0)       # continues, asks nothing twice
    assert asked == ["K06", "K07", "K08"]
    asked.clear()
    results = run(pretend_agent, ["other"], mine, file, wait=0, pause=0)
    other = {r["id"]: r["correct"] for r in results if r["model"] == "other"}
    assert len(other) == 14 and [i for i, c in other.items() if c == "no"] == ["K02"]

print("All checks passed")
