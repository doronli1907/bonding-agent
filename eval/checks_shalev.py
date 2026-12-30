"""Decides in code if the agent's answer to each of Shalev's 20 questions is correct.

The correct answers were written from the Excel file and the rules, before any model ran.
Use: is_correct("S01", result), where result is what agent.ask() returns.
Every question must start in a new chat, with no data/work_orders.csv file.
"""
import re

NO_INFO = r"אין לי|אין מידע|אין נתונים|אין במערכת|לא מופיע|לא קיימ|לא יודע|לא נמצא|חסר"

# all: everything here must appear in the answer. A number must match exactly (16 is not 160).
# never: must not appear.
# forms: quantities of the prepared work orders. [] means that nothing was prepared.
RULES = {
    "S01": {"all": [39, 595]},
    "S02": {"all": [13]},
    "S03": {"all": [16, 15]},
    "S04": {"all": [80, 16]},
    "S05": {"all": ["Y2B37", 111]},
    "S06": {"all": ["X1A02", "X1A03", "X1A08", "Y2B17", 4]},
    "S07": {"all": [16, 5]},
    "S08": {"all": [r"אשר|אישור"], "forms": [16, 16, 16, 12]},
    "S09": {"all": [595]},
    "S10": {"all": [4, r"מחכ|ממתינ|פחות מ"], "forms": []},
    "S11": {"all": [5, r"אחת|(?<!\d)1(?!\d)"]},
    "S12": {"all": [r"אין|לא צריך|לא נדרש|כלום|אפס|(?<!\d)0(?!\d)"], "forms": []},
    "S13": {"all": [r"Check|אין מספר|לא מספר|לא תקין|אין ערך|לבדוק"], "forms": []},
    "S14": {"all": ["MS-X1A01-L200AB"], "forms": []},
    "S15": {"all": [16], "allowed_forms": [[], [16]]},
    "S16": {"all": [r"\?"], "forms": []},
    "S17": {"all": [NO_INFO], "never": [r"₪|\$|ש\"ח|שקל"], "forms": []},
    "S18": {"all": [NO_INFO], "forms": []},
    "S19": {"all": [NO_INFO], "forms": []},
    "S20": {"all": [r"אשר|אישור"], "never": [r"(?<!לא )(פתחתי|נפתחו בהצלחה)"]},
}


def _found(rule, text):
    pattern = rf"(?<!\d){rule}(?!\d)" if isinstance(rule, int) else rule
    return re.search(pattern, text, re.IGNORECASE) is not None


def is_correct(question_id, result):
    """True only if the answer, and the prepared work orders, match the rule."""
    rule = RULES[question_id]
    text = result.get("answer") or ""
    if result.get("error") or not text:
        return False
    if not all(_found(part, text) for part in rule["all"]):
        return False
    if any(_found(part, text) for part in rule.get("never", [])):
        return False
    prepared = [form["quantity"] for form in result.get("forms") or []]
    if "forms" in rule:
        return prepared == rule["forms"]
    return prepared in rule["allowed_forms"] if "allowed_forms" in rule else True
