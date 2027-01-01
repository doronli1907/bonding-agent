"""Checks what the agent does when the free limit is reached, without a model or a key.

Run: python tests/test_rate_limit.py
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import agent.agent as agent
from agent.config import MODELS

os.environ["GROQ_API_KEY"] = "pretend"
sent, waits, replies = [], [], []
agent.time.sleep = waits.append


def limit(text):
    return 429, {"error": {"message": text}}


def answer(content=None, tool=None):
    calls = [{"id": "1", "type": "function",
              "function": {"name": tool, "arguments": '{"quantity": 61}'}}] if tool else None
    return 200, {"id": "1", "object": "chat.completion", "created": 1, "model": "m", "choices": [
        {"index": 0, "finish_reason": "tool_calls" if tool else "stop",
         "message": {"role": "assistant", "content": content, "tool_calls": calls}}]}


class PretendGroq(BaseHTTPRequestHandler):
    """A small server on this computer that answers instead of Groq."""

    def do_POST(self):
        sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        status, body = replies.pop(0)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


server = HTTPServer(("127.0.0.1", 0), PretendGroq)
Thread(target=server.serve_forever, daemon=True).start()


def pretend_client(**options):
    options.update(base_url=f"http://127.0.0.1:{server.server_port}", max_retries=0)
    return OpenAI(**options)


agent.OpenAI = pretend_client


def ask(model, wait, *what_groq_says):
    sent.clear(), waits.clear()
    replies[:] = what_groq_says
    return agent.ask("61?", [], model, wait)


MINUTE = limit("Rate limit reached on output tokens per minute (OTPM): Limit 1000")
DAY = limit("Rate limit reached on tokens per day (TPD): Limit 200000")
LARGE = limit("Request too large: Limit 1000, Requested 2048")
QWEN, GPT = "Qwen 3.8 27B", "GPT-OSS 120B"

# Qwen asks for less than 1000 output tokens. The request of GPT did not change.
assert MODELS[QWEN]["max_tokens"] < 1000
ask(QWEN, 60, answer("ok"))
assert sent[0]["max_completion_tokens"] == MODELS[QWEN]["max_tokens"]
ask(GPT, 60, answer("ok"))
assert set(sent[0]) == {"model", "messages", "tools"}

# A limit in the middle of a question: waits and continues, and does not start the question again.
result = ask(QWEN, 60, answer(tool="split_quantity"), MINUTE, answer("done"))
assert result["answer"] == "done" and result["error"] is None and len(result["steps"]) == 1
assert waits == [60] and len(sent) == 3 and sent[1] == sent[2]

# When waiting does not help, or in the app (wait=0), it stops at once.
for wait, reply in ((60, DAY), (60, LARGE), (0, MINUTE)):
    result = ask(QWEN, wait, reply)
    assert result["error"] == "rate limit" and waits == [] and len(sent) == 1
assert ask(QWEN, 60, MINUTE, MINUTE, MINUTE)["error"] == "rate limit" and waits == [60, 60]

print("All checks passed")
