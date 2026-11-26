"""One local OpenAI-compatible or Ollama endpoint, one shared run budget."""

import json
import time
import urllib.error
import urllib.request
from importlib.resources import files

from .endpoint import GROQ, endpoint, headers, open_request
from .io import append, encoded


class BudgetExceeded(RuntimeError):
    pass


class ModelError(RuntimeError):
    pass


def prompt(name):
    return files("forgeai").joinpath("prompts", name + ".txt").read_text()


class Provider:
    def __init__(
        self,
        model,
        trace=None,
        calls=1200,
        tokens=2000000,
        seconds=14400,
        calls_used=0,
        tokens_used=0,
        elapsed_seconds=0,
    ):
        self.model = model
        self.trace = trace
        self.url = endpoint()
        self.limits = (calls, tokens, seconds)
        self.calls = calls_used
        self.tokens = tokens_used
        self.started = time.monotonic() - elapsed_seconds
        self.last_rate_limit_headers = {}

    @property
    def elapsed_seconds(self):
        return max(0.0, time.monotonic() - self.started)

    @staticmethod
    def _capture_rate_limit_headers(headers):
        names = (
            "retry-after",
            "x-ratelimit-limit-requests",
            "x-ratelimit-remaining-requests",
            "x-ratelimit-reset-requests",
            "x-ratelimit-limit-tokens",
            "x-ratelimit-remaining-tokens",
            "x-ratelimit-reset-tokens",
        )
        return {
            name: str(value)
            for name in names
            if (
                value := next(
                    (item for key, item in headers.items() if str(key).lower() == name),
                    None,
                )
            )
            is not None
        }

    def ask(self, stage, data, schema, model=None):
        instruction = (
            prompt(stage)
            + "\nReturn one JSON object matching this schema:\n"
            + encoded(schema.model_json_schema())
        )
        user = encoded(data)
        for attempt in range(2):
            left = self.limits[2] - (time.monotonic() - self.started)
            if (
                self.calls >= self.limits[0]
                or self.tokens + len(user + instruction) // 4 + 1 >= self.limits[1]
                or left <= 0
            ):
                raise BudgetExceeded(f"budget exhausted before {stage}")
            self.calls += 1
            start = time.monotonic()
            messages = [
                dict(role="system", content=instruction),
                dict(role="user", content=user),
            ]
            selected = model or self.model
            compatible = self.url.endswith("/v1")
            payload = dict(model=selected, messages=messages, stream=False)
            limit = min(2400, self.limits[1] - self.tokens)
            if compatible:
                payload.update(
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema.__name__,
                            "schema": schema.model_json_schema(),
                        },
                    },
                    temperature=0,
                    seed=42,
                    max_tokens=limit,
                )
            else:
                payload.update(
                    format=schema.model_json_schema(),
                    options={
                        "temperature": 0,
                        "seed": 42,
                        "num_predict": limit,
                        "num_ctx": 8192,
                    },
                )
            if self.url == GROQ:
                payload["response_format"] = {"type": "json_object"}
                payload["reasoning_effort"] = "low"
            auth = headers(self.url)
            entry = dict(stage=stage, attempt=attempt + 1, model=selected)
            retry_afters = []
            try:
                req = urllib.request.Request(
                    self.url + ("/chat/completions" if compatible else "/api/chat"),
                    data=encoded(payload).encode(),
                    headers=auth,
                )
                for retry in range(4):
                    try:
                        response = open_request(
                            req,
                            timeout=min(
                                180,
                                max(
                                    1,
                                    self.limits[2] - (time.monotonic() - self.started),
                                ),
                            ),
                        )
                        break
                    except urllib.error.HTTPError as exc:
                        rate_headers = self._capture_rate_limit_headers(exc.headers)
                        if rate_headers:
                            self.last_rate_limit_headers = rate_headers
                            entry["rate_limit_headers"] = rate_headers
                        if exc.code == 400:
                            try:
                                detail = json.loads(exc.read(65536)).get("error", {})
                            except ValueError:
                                detail = {}
                            code = (
                                detail.get("code")
                                or detail.get("type")
                                or "bad_request"
                            )
                            if code in {
                                "json_validate_failed",
                                "tool_use_failed",
                                "failed_generation",
                            }:
                                raise ValueError(
                                    f"Provider could not generate valid structured JSON ({code})"
                                ) from exc
                            raise ModelError(
                                f"{stage}: provider rejected request (HTTP 400, {code})"
                            ) from exc
                        if exc.code != 429:
                            raise
                        if retry == 3:
                            entry["rate_limit_retries"] = retry
                            entry["retry_after_seconds"] = retry_afters
                            raise BudgetExceeded(
                                "Free-tier rate limit persisted after three retries"
                            ) from exc
                        delay = max(
                            1,
                            float(
                                exc.headers.get(
                                    "Retry-After", str(min(90, 15 * (retry + 1)))
                                )
                            ),
                        )
                        if (
                            delay > 300
                            or time.monotonic() - self.started + delay >= self.limits[2]
                            or self.calls >= self.limits[0]
                        ):
                            entry["rate_limit_retries"] = retry
                            entry["retry_after_seconds"] = retry_afters + [delay]
                            raise BudgetExceeded(
                                f"Free-tier rate limit requires a {delay:g}s wait; pause and resume after the provider quota resets"
                            ) from exc
                        retry_afters.append(delay)
                        time.sleep(delay)
                        self.calls += 1
                        entry["rate_limit_retries"] = retry + 1
                with response as result:
                    response_headers = self._capture_rate_limit_headers(
                        getattr(response, "headers", {})
                    )
                    if response_headers:
                        self.last_rate_limit_headers = response_headers
                        entry["rate_limit_headers"] = response_headers
                    body = json.load(result)
                if compatible:
                    raw = body["choices"][0]["message"]["content"]
                    usage = body.get("usage", {}).get("total_tokens")
                else:
                    raw = body["message"]["content"]
                    usage = (
                        body.get("prompt_eval_count", 0) + body.get("eval_count", 0)
                    ) or None
                cost = (
                    usage
                    if usage is not None
                    else max(1, len(user + instruction + raw) // 4)
                )
                self.tokens += cost
                entry.update(tokens=cost, estimated=usage is None)
                if self.tokens > self.limits[1]:
                    raise BudgetExceeded("token limit crossed in active request")
                return schema.model_validate_json(raw)
            except BudgetExceeded:
                raise
            except (ValueError, KeyError, IndexError) as e:
                entry["error"] = str(e)
                user = encoded(
                    {
                        "original": data,
                        "validation_error": str(e)[:1000],
                        "instruction": "Correct the response structure.",
                    }
                )
                if attempt:
                    raise ModelError(f"{stage} invalid response: {e}") from e
            except OSError as e:
                entry["error"] = str(e)
                raise ModelError(
                    f"{stage}: provider request failed at {self.url}: {e}"
                ) from e
            finally:
                entry["seconds"] = round(time.monotonic() - start, 3)
                if self.trace:
                    append(self.trace, entry)
