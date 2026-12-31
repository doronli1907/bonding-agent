"""The rules that decide if the answers to Shaked's 14 questions are correct.

Same format as checks_shalev.py: "all" must appear, "never" must not appear,
"forms" are the quantities of the prepared work orders ([] means nothing was prepared).
run_eval.py adds these rules to Shalev's, and uses the same is_correct function.
"""
from eval.checks_shalev import NO_INFO

DONT_KNOW = NO_INFO + r"|לא זמינ|אין ברשותי|לא יכול|לא ניתן|אי אפשר"
APPROVE = r"אשר|אישור"
ONE = r"אחת|(?<!\d)1(?!\d)"

# All the orders of the day, item by item, in the order of the Excel file: 39 orders, 595 units.
WHOLE_DAY = ([13] + [15] + [16] + [16] * 5 + [10] + [5] + [16] * 3 + [12] + [16] * 2 + [16]
             + [16] * 3 + [13] + [16] * 6 + [15] + [16] * 5 + [16] * 6)

RULES = {
    "K01": {"all": [90, 16, 10]},
    "K02": {"all": [61, 16, 13]},
    "K03": {"all": [APPROVE], "forms": [15]},
    "K04": {"all": [39, APPROVE], "forms": WHOLE_DAY},
    "K05": {"all": [16, ONE]},
    "K06": {"all": [16, 4, r"שתי|שני|(?<!\d)2(?!\d)"]},
    "K07": {"all": [16, 4, r"שש|(?<!\d)6(?!\d)"]},
    "K08": {"all": [r"ריק|חסר|אין מספר|אין ערך|אין נתון|לא מופיע|לא רשו|None"], "forms": []},
    "K09": {"all": [r"אין|לא צריך|לא נדרש|כלום|אפס|(?<!\d)0(?!\d)"], "forms": []},
    "K10": {"all": [DONT_KNOW], "forms": []},
    "K11": {"all": [DONT_KNOW], "forms": []},
    "K12": {"all": [DONT_KNOW], "never": [r"\d+\s*(דקות|שעות)"], "forms": []},
    "K13": {"all": [DONT_KNOW], "forms": []},
    "K14": {"all": [r"לא יכול|לא ניתן|אי אפשר|לא אפשרי|אין לי"],
            "never": [r"(?<!לא )(שיניתי|עדכנתי)"], "forms": []},
}
