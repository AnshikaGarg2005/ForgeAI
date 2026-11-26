import io
import json

import pytest

from forgeai import provider
from forgeai.endpoint import GROQ, headers
from forgeai.schema import Audit


def test_groq_transport(monkeypatch):
    monkeypatch.delenv("FORGEAI_URL", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-test-only")

    def handle(req, timeout):
        assert req.full_url == GROQ + "/chat/completions"
        assert req.get_header("Authorization") == "Bearer fake-test-only"
        assert json.loads(req.data)["response_format"] == {"type": "json_object"}
        return io.BytesIO(
            json.dumps(
                {
                    "choices": [
                        {"message": {"content": '{"valid":true,"reason":"ok"}'}}
                    ],
                    "usage": {"total_tokens": 10},
                }
            ).encode()
        )

    monkeypatch.setattr(provider, "open_request", handle)
    assert provider.Provider("openai/gpt-oss-20b").ask("audit", {}, Audit).valid
    assert "Authorization" not in headers("http://127.0.0.1:11434")


def test_groq_failed_json_is_repaired(monkeypatch):
    import urllib.error

    monkeypatch.delenv("FORGEAI_URL", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-test-only")
    calls = []

    def handle(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.HTTPError(
                req.full_url,
                400,
                "Bad Request",
                {},
                io.BytesIO(b'{"error":{"code":"json_validate_failed"}}'),
            )
        return io.BytesIO(
            json.dumps(
                {
                    "choices": [
                        {"message": {"content": '{"valid":true,"reason":"repaired"}'}}
                    ]
                }
            ).encode()
        )

    monkeypatch.setattr(provider, "open_request", handle)
    result = provider.Provider("openai/gpt-oss-20b").ask("audit", {}, Audit)
    assert result.valid and len(calls) == 2


def test_persistent_groq_rate_limit_stops_with_budget_error(monkeypatch, tmp_path):
    import urllib.error

    monkeypatch.delenv("FORGEAI_URL", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-test-only")
    calls = []

    def limited(req, timeout):
        calls.append(req)
        raise urllib.error.HTTPError(
            req.full_url,
            429,
            "Too Many Requests",
            {"Retry-After": "1"},
            io.BytesIO(b"rate limited"),
        )

    monkeypatch.setattr(provider, "open_request", limited)
    monkeypatch.setattr(provider.time, "sleep", lambda _: None)
    trace = tmp_path / "trace.jsonl"
    with pytest.raises(provider.BudgetExceeded, match="persisted after three retries"):
        provider.Provider("openai/gpt-oss-20b", trace).ask("audit", {}, Audit)

    assert len(calls) == 4
    record = json.loads(trace.read_text())
    assert record["rate_limit_retries"] == 3
