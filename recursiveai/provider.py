"""Opt-in text-only OpenAI Responses API adapter; no tools or execution."""
from dataclasses import dataclass
import json
import os
import re
import urllib.error
import urllib.request

URL = "https://api.openai.com/v1/responses"
MAX_RESPONSE_BYTES = 1_000_000

class ProviderError(RuntimeError):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    request_id: str
    input_tokens: int | None
    output_tokens: int | None

class OpenAIText:
    def __init__(self, model, *, allow_network=False, timeout=45):
        if not allow_network:
            raise ValueError("external API requires explicit --allow-network")
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", model):
            raise ValueError("invalid model identifier")
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is not configured")
        if not 1 <= timeout <= 60:
            raise ValueError("invalid timeout")
        self.model, self._key, self.timeout = model, key, timeout
        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect())

    def complete(self, instructions, content, *, max_output_tokens=800):
        if len(instructions) > 4000 or len(content) > 40000:
            raise ValueError("provider input exceeds local limit")
        if not 32 <= max_output_tokens <= 1200:
            raise ValueError("invalid output token budget")
        payload = {"model": self.model, "instructions": instructions,
                   "input": content, "max_output_tokens": max_output_tokens,
                   "store": False}
        request = urllib.request.Request(URL, method="POST",
            data=json.dumps(payload, allow_nan=False).encode(),
            headers={"Authorization": "Bearer " + self._key,
                     "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            raise ProviderError("provider HTTP status " + str(exc.code)) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ProviderError("provider transport failure") from None
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ProviderError("provider response too large")
        try:
            result = json.loads(raw)
            if result.get("status") != "completed":
                raise ProviderError("provider response not completed")
            parts = []
            for item in result.get("output", []):
                if item.get("type") == "message":
                    for part in item.get("content", []):
                        if part.get("type") == "output_text":
                            parts.append(part["text"])
            value = "\n".join(parts).strip()
            if not value:
                raise ProviderError("no text output")
            usage = result.get("usage") or {}
            return Completion(value, str(result.get("model", self.model)),
                              str(result.get("id", "")),
                              usage.get("input_tokens"), usage.get("output_tokens"))
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ProviderError("invalid provider response") from None
