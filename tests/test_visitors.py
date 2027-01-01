"""Checks that two visitors of the public app do not see each other's orders.
Run: python tests/test_visitors.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.agent import prepare_orders, run_tool
from tools.work_orders import open_work_orders

with tempfile.TemporaryDirectory() as folder:
    first, second = Path(folder) / "first.csv", Path(folder) / "second.csv"
    forms = prepare_orders(file=first)[1]
    assert len(open_work_orders(forms, approved=True, file=first)["opened"]) == 39

    assert run_tool("prepare_orders", "{}", first)[0]["orders_ready"] == 0    # the day is finished
    assert run_tool("prepare_orders", "{}", second)[0]["orders_ready"] == 39  # the day did not start
    assert run_tool("final_check", "{}", first)[0]["totals"]["opened"] == 595
    assert run_tool("final_check", "{}", second)[0]["totals"]["opened"] == 0

    one = json.dumps({"item": "MS-X1A01-L200AB"})
    assert run_tool("final_check", one, first)[0]["totals"]["opened"] == 90
    # the model can not choose the file, and a wrong argument comes back as an error
    for tool in ("final_check", "prepare_orders"):
        assert "error" in run_tool(tool, json.dumps({"file": "x.csv"}), first)[0]
        assert "error" in run_tool(tool, json.dumps({"banana": 1}), first)[0]

print("All checks passed")
