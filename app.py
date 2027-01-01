"""The bonding agent app. Run: streamlit run app.py"""
import html
import tempfile
import time
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agent.agent import ask
from agent.config import MODELS
from tools.demo import add_mistakes
from tools.work_orders import check_opened, find_orders, next_order_number, open_work_orders

load_dotenv()
OPEN_PAGE, CHECK_PAGE = "פתיחת פקודות", "בדיקת סיום"
EXAMPLES = ["תכין לי את הפקודות של היום", "מה צריך לפתוח היום?", "כמה פקודות יוצאות מ-90 יחידות?",
            "מה מחכה, ולמה?", "הכול נפתח? יש טעויות?"]
ERRORS = {"no key": "חסר מפתח API. צריך לכתוב אותו בקובץ .env, ואז להפעיל מחדש.",
          "bad key": "מפתח ה-API לא תקין. כדאי לבדוק שהועתק במלואו.",
          "rate limit": "הגענו למגבלת הבקשות החינמית. אפשר לחכות דקה ולנסות שוב, או להחליף מודל.",
          "model failed": "המודל לא ענה. אפשר לנסות שוב, או להחליף מודל.",
          "too many steps": "הסוכן לא הצליח לסיים. אפשר לנסח את השאלה אחרת."}
TOOL_NAMES = {"filter_excel": "סינון האקסל", "split_quantity": "חלוקה ל-16",
              "prepare_orders": "מילוי הפקודות", "final_check": "בדיקת סיום"}
PROBLEMS = {"missing": "חסרות {quantity} יחידות", "opened too much": "נפתחו {quantity} יחידות יותר מדי",
            "wrong lot": "הלוט לא תואם לאייטם, בפקודה {order}",
            "quantity is not 5-16": "הכמות לא בין 5 ל-16, בפקודה {order}",
            "not in the Excel file": "האייטם לא מופיע באקסל, בפקודה {order}"}
COLUMNS = {"order_number": "Order", "type": "Type", "site": "Site", "item": "Item",
           "quantity": "Quantity", "lot": "Lot", "status": "Status", "date": "Date"}
FIELDS = [("Item", "item"), ("Site", "site"), ("Quantity", "quantity"), ("Lot Number", "lot"),
          ("Order Status", "status")]

st.set_page_config(page_title="סוכן בונדינג", page_icon="🏭", layout="wide")
st.markdown("""<style>
.stApp, section[data-testid="stSidebar"] {direction: rtl; text-align: right;}
[data-testid="stHeading"], [data-testid="stHeading"] * {direction: rtl; text-align: right;}
[data-testid="stHeading"] {width: 100%;}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {justify-content: flex-start;}
.stApp [data-testid="stMarkdownContainer"] {width: 100%; text-align: right;}
.block-container {padding-top: 3rem;}
.erp {direction: ltr; text-align: left; background: #f4f6f9; border: 1px solid #c5cfdd;
      border-radius: 6px; overflow: hidden; color: #1f2937;}
.erp .bar {background: #2f5d8c; color: white; padding: .6rem 1rem; font-weight: 600;
           display: flex; justify-content: space-between;}
.erp .grid {display: grid; grid-template-columns: 1fr 1fr; gap: .8rem 1rem; padding: 1rem;}
.erp .wide {grid-column: 1 / 3;}
.erp .name {font-size: .8rem; margin-bottom: .2rem;}
.erp .value {background: white; border: 1px solid #c5cfdd; border-radius: 4px;
             padding: .4rem .7rem; min-height: 2.3rem;}
.erp .now {border-color: #2f5d8c; box-shadow: 0 0 0 2px #2f5d8c33;}
</style>""", unsafe_allow_html=True)

state = st.session_state
state.setdefault("chat", [])     # what the user sees
state.setdefault("forms", [])    # orders that the agent filled and wait for approval
state.setdefault("play", False)  # show the agent filling the forms
if "orders_file" not in state:   # every visitor has a separate file, so visitors do not mix
    state.orders_file = Path(tempfile.gettempdir()) / f"bonding_orders_{uuid.uuid4().hex}.csv"


def erp_form(form=None, number="", filled=0, note=""):
    """Draws the work order page, with the first `filled` fields already written."""
    cells = f'<div class="wide"><div class="name">Production Order (system)</div>' \
            f'<div class="value">{number if filled else ""}</div></div>'
    for i, (label, key) in enumerate(FIELDS, 1):
        value = html.escape(str(form[key])) if form and i <= filled else ""
        cells += f'<div><div class="name">{label}</div>' \
                 f'<div class="value{" now" if i == filled else ""}">{value}</div></div>'
    return f'<div class="erp"><div class="bar"><span>Production Order</span><span>{note}</span></div>' \
           f'<div class="grid">{cells}</div></div>'


def table(rows):
    st.dataframe(pd.DataFrame(rows).rename(columns=COLUMNS), hide_index=True, width="stretch")


def new_chat():
    state.chat, state.forms, state.play = [], [], False


def start_day():
    state.orders_file.unlink(missing_ok=True)
    new_chat()


def approve():
    """Runs only when the user presses the approve button."""
    result = open_work_orders(state.forms, approved=True, file=state.orders_file)
    state.forms = []
    if "error" in result:
        state.notice = "הפקודות לא נפתחו, כי חלק מהן כבר פתוחות. בקשי מהסוכן להכין מחדש."
    else:
        state.page = CHECK_PAGE


def send(question):
    history = [{"role": m["role"], "content": m["text"]} for m in state.chat if not m.get("error")]
    state.chat.append({"role": "user", "text": question})
    with st.spinner("הסוכן עובד..."):
        result = ask(question, history, state.model, orders_file=state.orders_file)
    if result["error"]:
        state.chat[-1]["error"] = True
        state.chat.append({"role": "assistant", "text": ERRORS[result["error"]], "error": True,
                           "steps": result["steps"]})
    else:
        state.chat.append({"role": "assistant", "text": result["answer"], "steps": result["steps"]})
        if result["forms"] is not None:
            state.forms, state.play = result["forms"], bool(result["forms"])
    st.rerun()


with st.sidebar:
    page = st.radio("דף", [OPEN_PAGE, CHECK_PAGE], key="page")
    st.selectbox("מודל", list(MODELS), key="model")
    st.button("שיחה חדשה", on_click=new_chat)
    with st.expander("כפתורים לדמו"):
        st.button("להתחיל את היום מחדש", on_click=start_day)
        st.button("להוסיף טעויות בכוונה", on_click=add_mistakes, args=(state.orders_file,),
                  disabled=not find_orders(file=state.orders_file)["orders"])
    st.caption("כל הנתונים מומצאים.")

check = check_opened(file=state.orders_file)
if "error" in check:
    st.error("לא הצלחתי לקרוא את קובץ האקסל.")
    st.stop()

if page == OPEN_PAGE:
    st.title("🏭 סוכן פתיחת בונדינג")
    if "notice" in state:
        st.error(state.pop("notice"))
    form_side, chat_side = st.columns([3, 2], gap="large")

    with chat_side:
        st.subheader("שיחה עם הסוכן")
        for message in state.chat:
            with st.chat_message(message["role"]):
                st.markdown(message["text"])
                if message.get("steps"):
                    with st.expander(f"מה הסוכן עשה ({len(message['steps'])} צעדים)"):
                        for step in message["steps"]:
                            st.markdown(f"**{TOOL_NAMES.get(step['tool'], step['tool'])}** "
                                        f"`{step['arguments']}`")
                            st.json(step["result"], expanded=False)
        clicked = None
        if not state.chat:
            for example in EXAMPLES:
                if st.button(example, width="stretch"):
                    clicked = example
        typed = st.chat_input("כתבי לסוכן...")

    with form_side:
        screen, button, below = st.empty(), st.empty(), st.container()
        forms, first = state.forms, next_order_number(state.orders_file)
        if not forms:
            screen.markdown(erp_form(), unsafe_allow_html=True)
            button.info("הטופס ריק. בקשי מהסוכן להכין את הפקודות של היום.")
        elif state.play:
            state.play = False
            for i, form in enumerate(forms):
                note = f"{i + 1} / {len(forms)}"
                for filled in range(1, len(FIELDS) + 1) if i < 2 else [len(FIELDS)]:
                    screen.markdown(erp_form(form, first + i, filled, note), unsafe_allow_html=True)
                    time.sleep(0.3 if i < 2 else 0.12)
                button.progress((i + 1) / len(forms), f"✓ {i + 1} פקודות מוכנות")
        if forms:
            screen.markdown(erp_form(forms[-1], first + len(forms) - 1, len(FIELDS),
                                     f"✓ {len(forms)} / {len(forms)}"), unsafe_allow_html=True)
            button.button(f"✅ אשר ופתח את כל {len(forms)} הפקודות", type="primary",
                          on_click=approve, width="stretch")
            with below:
                st.subheader("הפקודות שהסוכן הכין")
                table(forms)
    if typed or clicked:
        with chat_side:
            send(typed or clicked)

else:
    totals, found = check["totals"], find_orders(file=state.orders_file)
    st.title("🔎 בדיקת סיום")
    st.write(f"סינון במערכת: **Bonding**, **Released**, **{date.today():%d/%m/%Y}**")
    for column, (label, value) in zip(st.columns(4), [
            ("נדרש באקסל", totals["needed"]), ("נפתח במערכת", found["total_quantity"]),
            ("נשאר לפתוח", totals["left_to_open"]), ("מחכה (פחות מ-5)", totals["waiting"])]):
        column.metric(label, value)
    if not found["orders"]:
        st.info("עוד לא נפתחו פקודות היום.")
        st.stop()
    if check["issues"]:
        st.error("נמצאו בעיות:\n" + "\n".join(
            f"- **{issue['item']}**: {PROBLEMS[issue['problem']].format(**issue)}"
            for issue in check["issues"]))
    else:
        st.success("הכול תקין. מה שנפתח במערכת תואם לאקסל.")
    for problem in check["problems"]:
        st.warning(f"{problem['item']}: אין מספר תקין בעמודה Bonding to Open")
    st.subheader("הפקודות שנפתחו היום")
    table(found["orders"])
