# Instructions for AI coding tools

An AI agent that helps one production planner open bonding work orders. Python and Streamlit.
The model decides which tool to run. All calculations happen in code.

## Business rules
- Only items with "Bonding to Open" above 0 need work orders.
- A work order holds 5 to 16 units. Fill orders of 16 first. A remainder of 5 or more opens
  one more order. Less than 5 waits.
- Example: 90 -> 16, 16, 16, 16, 16, 10. 20 -> 16, and 4 wait.

## Never break these
- The model cannot open work orders. Only the approve button in app.py calls
  `open_work_orders(..., approved=True)`. Do not add a tool that opens orders.
- Keys come only from `.env` or from Secrets. Never write a key in code, tests or logs.
- Use only the invented data from `data/generate.py`. No real company data or screenshots.
- A tool returns `{"error": "..."}` on a problem and does not crash.
- The user sees a clear message in Hebrew, never a traceback.
- Do not change the evaluation questions or their correct answers to make a model pass.

## Where things are
- `agent/config.py`: models and key names. Change a model only here.
- `agent/prompt.py`: the rules the model gets. `agent/agent.py`: the loop, up to MAX_STEPS.
- `tools/`: reading the Excel file, splitting, opening and the final check.
- `eval/`: evaluation questions and checks. `tests/`: tests that need no key.

## Working in this repo
- Never commit to `main`. Use a branch such as `feature/...` or `fix/...` and a Pull Request,
  approved by another member of the group.
- Write simple code with short comments. Everyone must be able to explain it.
- After every change run all the files in `tests/`. Expected for the demo data: 39 orders,
  595 units, 16 waiting.
- Check a fix by running the case that failed, not only by reading the code.
