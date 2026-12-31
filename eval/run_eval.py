"""Sends every evaluation question to the agent and checks the answers.

Run:  python eval/run_eval.py                    all the questions, on all the models
      python eval/run_eval.py --model GPT        only models with GPT in their name
      python eval/run_eval.py --only K01 S17     only these questions
The answers are saved in eval/results.csv after every question. Running again continues from
the same place. To start from zero, delete eval/results.csv.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.checks_shaked import RULES as SHAKED_RULES
from eval.checks_shalev import RULES, is_correct

RULES.update(SHAKED_RULES)  # one table with the rules of all the questions

RESULTS_FILE = ROOT / "eval" / "results.csv"
ORDERS_FILE = ROOT / "data" / "work_orders.csv"
COLUMNS = ["model", "id", "type", "question", "correct_answer", "answer", "tools", "forms", "correct"]
PAUSE = 45  # seconds between questions, because the free plan limits the tokens per minute
WAIT = 60   # seconds to wait when the free limit is reached
TRIES = 3   # how many times to try one question


def load_questions(folder=ROOT / "eval"):
    """Reads all the questions_*.csv files."""
    questions = []
    for file in sorted(folder.glob("questions_*.csv")):
        with open(file, newline="", encoding="utf-8-sig") as f:
            questions += csv.DictReader(f)
    return questions


def load_results(file=RESULTS_FILE):
    if not file.exists():
        return []
    with open(file, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_results(rows, file=RESULTS_FILE):
    with open(file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def clean(text):
    """Models sometimes write special hyphens and spaces that look the same. Make them regular."""
    for special in "\u2010\u2011\u2012\u2013\u2212":
        text = text.replace(special, "-")
    return text.replace("\u00a0", " ").replace("\u202f", " ")


def ask_with_retry(ask, question, model, wait=WAIT):
    """Asks in a new chat (empty history). If the limit is reached, waits and tries again."""
    for attempt in range(TRIES):
        result = ask(question, [], model)
        if result["error"] != "rate limit":
            return result
        if attempt < TRIES - 1:
            print(f"  limit reached, waiting {wait} seconds")
            time.sleep(wait)
    return result


def run(ask, models, questions, file=RESULTS_FILE, wait=WAIT, pause=PAUSE):
    """Runs the questions that have no saved answer yet. Returns all the saved rows."""
    rows = load_results(file)
    done = {(row["model"], row["id"]) for row in rows}
    for model in models:
        for q in questions:
            if (model, q["id"]) in done:
                continue
            result = ask_with_retry(ask, q["question"], model, wait)
            if result["error"] in ("rate limit", "no key", "bad key", "model failed"):
                # Not the model's mistake, so it is not saved as a wrong answer.
                print(f"{model}: stopped at {q['id']} ({result['error']}). Run again to continue.")
                break
            result["answer"] = clean(result["answer"])
            correct = is_correct(q["id"], result)
            rows.append({"model": model, **q, "answer": result["answer"] or result["error"],
                         "tools": " ".join(step["tool"] for step in result["steps"]),
                         "forms": " ".join(str(form["quantity"]) for form in result["forms"] or []),
                         "correct": "yes" if correct else "no"})
            save_results(rows, file)
            print(f"{model} {q['id']}: {'correct' if correct else 'WRONG'}")
            time.sleep(pause)
    return rows


def print_summary(rows):
    for model in dict.fromkeys(row["model"] for row in rows):
        mine = [row for row in rows if row["model"] == model]
        print(f"\n{model}: {sum(r['correct'] == 'yes' for r in mine)} of {len(mine)} correct")
        wrong = [row["id"] for row in mine if row["correct"] == "no"]
        if wrong:
            print("  read these answers in results.csv:", ", ".join(wrong))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="", help="part of the model name")
    parser.add_argument("--only", nargs="+", help="question ids")
    options = parser.parse_args()

    from dotenv import load_dotenv
    from agent.agent import ask
    from agent.config import MODELS
    load_dotenv(ROOT / ".env")

    if ORDERS_FILE.exists():  # opened orders change the correct answers
        sys.exit("Delete data/work_orders.csv first: the questions need a day with no opened orders.")
    questions = [q for q in load_questions() if not options.only or q["id"] in options.only]
    no_rule = [q["id"] for q in questions if q["id"] not in RULES]
    if no_rule:
        sys.exit(f"These questions have no rule: {no_rule}")
    models = [name for name in MODELS if options.model.lower() in name.lower()]
    if not questions or not models:
        sys.exit("No question or no model fits what you asked for.")
    print_summary(run(ask, models, questions))


if __name__ == "__main__":
    main()
