import os
import urllib.request
from pathlib import Path

GROQ = "https://api.groq.com/openai/v1"
MODEL = "openai/gpt-oss-20b"


def endpoint():
    return os.getenv("FORGEAI_URL", GROQ).rstrip("/")


def default_model():
    return (
        MODEL
        if endpoint() == GROQ
        else ("qwen-local" if endpoint().endswith("/v1") else "qwen2.5:1.5b")
    )


def headers(url):
    result = {"Content-Type": "application/json", "User-Agent": "ForgeAI/1.0"}
    if url != GROQ:
        return result
    key = os.environ.get("GROQ_API_KEY")
    if not key and Path(".env").is_file():
        for line in Path(".env").read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GROQ_API_KEY":
                key = value.strip().strip("\"'")
                break
    if not key:
        raise ValueError(
            "Missing GROQ_API_KEY. Configure a free-tier account key in the environment or project .env."
        )
    result["Authorization"] = "Bearer " + key
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected inference service redirect")


def open_request(req, timeout):
    return urllib.request.build_opener(NoRedirect).open(req, timeout=timeout)
