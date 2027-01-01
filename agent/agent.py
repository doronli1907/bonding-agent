"""The agent loop: ask the model, run the tool it chose, show it the result, repeat."""
import json
import time
from datetime import date

from openai import AuthenticationError, BadRequestError, OpenAI, RateLimitError

from agent.config import MAX_STEPS, MODELS, get_key
from agent.prompt import SYSTEM_PROMPT
from tools.bonding_plan import get_bonding_to_open
from tools.work_orders import ORDERS_FILE, check_opened, prepare_work_orders, split_quantity

LIMIT_TRIES = 3  # how many times to send a request that reached the limit, when we may wait

ITEM = {"type": ["string", "null"], "description": "Full item name, like MS-X1A01-L200AB. Leave out for all items."}


def _tool(name, description, properties, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": list(required)}}}


TOOLS = [
    _tool("filter_excel", "Reads the Excel file and returns the items with Bonding to Open above 0.",
          {"item": ITEM}),
    _tool("split_quantity", "Splits any quantity into work orders of 5-16. For questions about a number.",
          {"quantity": {"type": "integer"}}, ["quantity"]),
    _tool("prepare_orders", "Fills the work orders that still need to open today, and shows them to the "
          "user for approval. It does not open them.", {"item": ITEM}),
    _tool("final_check", "Filters today's released bonding orders in the system and compares them with "
          "the Excel file: what was opened, what is missing, what waits and mistakes.", {"item": ITEM}),
]


def prepare_orders(item=None, file=ORDERS_FILE):
    """Fills all the orders that are left to open. Returns a short summary and the full forms."""
    check = check_opened(item, file)
    if "error" in check:
        return check, []
    forms, summary = [], []
    for row in check["items"]:
        ready = prepare_work_orders(row["item"], row["left_to_open"])["forms"]
        forms += ready
        summary.append({"item": row["item"], "orders": [form["quantity"] for form in ready],
                        "waiting": row["waiting"], "already_opened": row["opened"]})
    return {"orders_ready": len(forms), "units_ready": sum(form["quantity"] for form in forms),
            "units_waiting": sum(row["waiting"] for row in summary), "items": summary,
            "problems_in_excel": check["problems"]}, forms


def run_tool(name, arguments, file=ORDERS_FILE):
    """Runs one tool on the orders in `file`. A mistake comes back to the model as an error."""
    try:
        values = json.loads(arguments or "{}") or {}
        if isinstance(values, dict) and values.get("item") in (None, ""):
            values.pop("item", None)  # an empty item means all the items
        if name == "prepare_orders":
            return prepare_orders(values.pop("item", None), **values, file=file)
        if name == "final_check":
            return check_opened(values.pop("item", None), **values, file=file), None
        tools = {"filter_excel": get_bonding_to_open, "split_quantity": split_quantity}
        if name not in tools:
            return {"error": f"There is no tool named {name}"}, None
        return tools[name](**values), None
    except (TypeError, ValueError, AttributeError) as error:
        return {"error": f"Wrong arguments for {name}: {error}"}, None


def send(client, settings, messages, wait):
    """Sends one request. If the limit of the minute is reached, waits and sends the same one again."""
    extra = {"max_completion_tokens": settings["max_tokens"]} if "max_tokens" in settings else {}
    for attempt in range(1, LIMIT_TRIES + 1):
        try:
            return client.chat.completions.create(model=settings["model"], messages=messages,
                                                  tools=TOOLS, **extra)
        except RateLimitError as error:
            # Waiting a minute does not help with a daily limit or a request that is too large.
            hopeless = "per day" in str(error) or "too large" in str(error)
            if not wait or hopeless or attempt == LIMIT_TRIES:
                raise
            print(f"  limit reached, waiting {wait} seconds")
            time.sleep(wait)


def ask_model(client, settings, messages, result, wait=0):
    """One step. Sometimes the model writes a broken tool call: then we ask once more."""
    for last_try in (False, True):
        result["requests"] += 1
        try:
            return send(client, settings, messages, wait)
        except BadRequestError as error:
            if last_try or error.code != "tool_use_failed":
                raise


def ask(question, history, model_name, wait=0, orders_file=ORDERS_FILE):
    """Answers one question. Returns the answer, the steps and the filled forms (if any).

    wait: seconds to wait when the free limit is reached. 0 (the app) means not to wait."""
    settings = MODELS[model_name]
    result = {"answer": "", "steps": [], "forms": None, "requests": 0, "error": None}
    key = get_key(settings["key"])
    if not key:
        result["error"] = "no key"
        return result
    # Only gzip: an old "brotli" library on the computer can fail to open other compressed answers.
    client = OpenAI(api_key=key, base_url=settings["base_url"], timeout=60, max_retries=1,
                    default_headers={"Accept-Encoding": "gzip"})
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(today=date.today().isoformat())},
                *history, {"role": "user", "content": question}]
    try:
        for _ in range(MAX_STEPS):
            choice = ask_model(client, settings, messages, result, wait).choices[0]
            reply = choice.message
            if choice.finish_reason == "length":
                print(f"  note: an answer of {model_name} was cut because it was too long")
            if not reply.tool_calls:
                result["answer"] = reply.content or ""
                return result
            messages.append({"role": "assistant", "content": reply.content or "",
                             "tool_calls": [call.model_dump(exclude_none=True)
                                            for call in reply.tool_calls]})
            for call in reply.tool_calls:
                output, forms = run_tool(call.function.name, call.function.arguments, orders_file)
                if forms is not None:
                    result["forms"] = forms
                result["steps"].append({"tool": call.function.name,
                                        "arguments": call.function.arguments, "result": output})
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": json.dumps(output, ensure_ascii=False)})
        result["error"] = "too many steps"
    except RateLimitError as error:
        print(f"LIMIT ({settings['model']}): {error}")  # which limit it was: minute, day or size
        result["error"] = "rate limit"
    except AuthenticationError:
        result["error"] = "bad key"
    except Exception as error:  # anything else: the user gets a clear message, not a traceback
        # The full reason goes to the black window, not to the user. It never includes the key.
        print(f"MODEL ERROR ({settings['model']}): {type(error).__name__}: {error}")
        result["error"] = "model failed"
    return result
