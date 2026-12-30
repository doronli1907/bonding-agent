"""Models and keys. To change a model, change only this file."""
import os

GROQ = "https://api.groq.com/openai/v1"
MODELS = {  # name in the app -> model id, address, name of the key
    "GPT-OSS 120B": {"model": "openai/gpt-oss-120b", "base_url": GROQ, "key": "GROQ_API_KEY"},
    "Qwen 3.8 27B": {"model": "qwen/qwen3.8-27b", "base_url": GROQ, "key": "GROQ_API_KEY"},
}
MAX_STEPS = 6  # the loop always stops after this many requests


def get_key(name):
    """The key comes from the .env file, or from Secrets in the public app. Never from the code."""
    return os.environ.get(name, "").strip()
