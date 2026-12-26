"""Opt-in text-only provider adapters. Never retry billable requests."""
import re
import time
import httpx
from backend.app.providers.base import AbstractLLMProvider, ProviderResponse, TokenUsage

class UnknownProviderOutcome(Exception):
    """Upstream may have processed or billed the request."""

class RealProvider(AbstractLLMProvider):
    def __init__(self, name, api_key, transport=None):
        if name not in ("openai", "anthropic", "gemini"):
            raise ValueError("Unsupported provider")
        self.name = name
        self._key = api_key
        self._transport = transport

    def estimate_input_tokens(self, messages):
        # Conservative heuristic, not a provider-certified upper bound.
        return 128 + sum(len(str(m).encode("utf-8")) + 32 for m in messages)

    async def generate(self, request_id, model, messages, max_output_tokens, simulate_error=None):
        start = time.perf_counter()
        if simulate_error or not re.fullmatch(r"[A-Za-z0-9_.:-]+", model):
            raise RuntimeError("Unsupported model or simulation for real provider")
        if any(m.get("role") not in ("system", "user", "assistant") or
               not isinstance(m.get("content"), str) for m in messages):
            raise RuntimeError("Only text system, user and assistant messages are supported")
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        turns = [m for m in messages if m["role"] != "system"]
        if self.name == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": "Bearer " + self._key}
            body = {"model": model, "messages": messages, "max_completion_tokens": max_output_tokens}
        elif self.name == "anthropic":
            url = "https://api.anthropic.com/v1/messages"
            headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
            body = {"model": model, "messages": turns, "max_tokens": max_output_tokens}
            if system:
                body["system"] = system
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            headers = {"x-goog-api-key": self._key}
            body = {"contents": [{"role": "model" if m["role"] == "assistant" else "user",
                                  "parts": [{"text": m["content"]}]} for m in turns],
                    "generationConfig": {"maxOutputTokens": max_output_tokens}}
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
        try:
            async with httpx.AsyncClient(transport=self._transport, trust_env=False,
                                         follow_redirects=False, timeout=30) as client:
                response = await client.post(url, headers=headers, json=body)
            if not response.is_success:
                raise UnknownProviderOutcome("Upstream request unsuccessful; billing unconfirmed")
            data = response.json()
            if self.name == "openai":
                usage = data["usage"]
                inp, out = usage["prompt_tokens"], usage["completion_tokens"]
                content = data["choices"][0]["message"]["content"] or ""
            elif self.name == "anthropic":
                usage = data["usage"]
                inp = usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
                out = usage["output_tokens"]
                content = "".join(b["text"] for b in data["content"] if b["type"] == "text")
            else:
                usage = data["usageMetadata"]
                inp = usage["promptTokenCount"]
                out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
                content = "".join(p.get("text", "") for c in data.get("candidates", [])
                                  for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
            if type(inp) is not int or type(out) is not int or min(inp, out) < 0:
                raise ValueError("Invalid token usage")
            return ProviderResponse(request_id=request_id, model=model, content=content,
                                    usage=TokenUsage(input_tokens=inp, output_tokens=out),
                                    latency_ms=(time.perf_counter()-start)*1000)
        except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError) as exc:
            raise UnknownProviderOutcome("Upstream outcome or usage unconfirmed") from None
