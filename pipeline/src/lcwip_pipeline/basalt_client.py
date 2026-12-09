"""Resilient OpenAI-compatible client for Basalt local GPU inference (RTX 5060 Ti).

Supports:
  - Strict JSON schema constrained decoding with Pydantic validation
  - KV prefix caching across multi-pass document extraction via x-session-id
  - Native multimodal Vision OCR for scanned PDF pages
  - Detailed token, cache-hit, reasoning, and throughput telemetry
"""

from __future__ import annotations

import base64
import json
import re
import time
from typing import Any, Optional, Type, TypeVar

import httpx
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

T = TypeVar("T", bound=BaseModel)

DEFAULT_BASE_URL = "http://127.0.0.1:8000/v1"
DEFAULT_MODEL = "Qwen/Qwen4-35B-A3B"


def _clean_json_text(raw: str) -> str:
    """Strip markdown code fences or stray leading/trailing prose around a JSON object."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    if text and text[0] != "{":
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return text


def _inline_json_schema_refs(schema: dict) -> dict:
    """Resolve local $defs/$ref and enforce OpenAI/Basalt strict schema rules (all properties required)."""
    defs = schema.get("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                ref_name = node["$ref"].split("/")[-1]
                target = defs.get(ref_name, {})
                merged = resolve(target)
                if "description" in node and isinstance(merged, dict):
                    merged = dict(merged)
                    merged["description"] = node["description"]
                return merged
            out = {}
            for k, v in node.items():
                if k in ("$defs", "default"):
                    continue
                out[k] = resolve(v)
            if out.get("type") == "object" and "properties" in out:
                out["required"] = list(out["properties"].keys())
                out["additionalProperties"] = False
            return out
        if isinstance(node, list):
            return [resolve(x) for x in node]
        return node

    return resolve(schema)


class BasaltClient:
    """Synchronous HTTP client for Basalt server with KV-cache session affinity."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        model: str = DEFAULT_MODEL,
        timeout_s: float = 300.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self._client = httpx.Client(timeout=httpx.Timeout(timeout_s, connect=15.0))

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "BasaltClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def list_models(self) -> list[dict]:
        r = self._client.get(f"{self.base_url}/models")
        r.raise_for_status()
        return r.json().get("data", [])

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=20),
        retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
        reraise=True,
    )
    def _post_chat(self, payload: dict, session_id: Optional[str] = None) -> tuple[dict, float]:
        headers = {"Content-Type": "application/json"}
        if session_id:
            headers["x-session-id"] = session_id
        t0 = time.perf_counter()
        resp = self._client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
        dt = time.perf_counter() - t0
        if resp.status_code >= 400:
            raise RuntimeError(f"Basalt HTTP {resp.status_code}: {resp.text[:600]}")
        return resp.json(), dt

    def extract_structured(
        self,
        *,
        system_prompt: str,
        user_messages: list[dict],
        schema_cls: Type[T],
        model: Optional[str] = None,
        session_id: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 8192,
        reasoning_effort: Optional[str] = None,
    ) -> tuple[T, dict]:
        """Run strict JSON-schema extraction and return (validated_model, call_telemetry)."""
        resolved_schema = _inline_json_schema_refs(schema_cls.model_json_schema())
        # Append concise field guide to the final user message (preserving KV prefix on earlier turns!)
        msgs = [{"role": "system", "content": system_prompt}] + [dict(m) for m in user_messages]
        schema_fields_hint = "\n\nREQUIRED JSON SCHEMA (populate ALL fields accurately; keep prose fields concise 1-3 sentences):\n" + json.dumps(resolved_schema)
        msgs[-1]["content"] = msgs[-1]["content"] + schema_fields_hint

        payload: dict[str, Any] = {
            "model": model or self.model,
            "messages": msgs,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema_cls.__name__,
                    "strict": True,
                    "schema": resolved_schema,
                },
            },
        }
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort

        data, dt = self._post_chat(payload, session_id=session_id)
        msg = data["choices"][0]["message"]
        raw_content = msg.get("content") or ""
        cleaned = _clean_json_text(raw_content)

        try:
            parsed = schema_cls.model_validate_json(cleaned)
        except Exception as first_err:
            # Fallback: try lenient json_object repair once if strict schema had edge-case formatting
            repair_payload = {
                "model": model or self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You repair malformed JSON to strictly conform to the requested JSON schema. Return ONLY valid JSON.",
                    },
                    {
                        "role": "user",
                        "content": f"Validation error: {first_err}\n\nJSON schema:\n{json.dumps(resolved_schema)}\n\nMalformed JSON:\n{raw_content[:8000]}",
                    },
                ],
                "temperature": 0.0,
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
            }
            rdata, rdt = self._post_chat(repair_payload, session_id=None)
            dt += rdt
            rcleaned = _clean_json_text(rdata["choices"][0]["message"].get("content") or "")
            parsed = schema_cls.model_validate_json(rcleaned)

        usage = data.get("usage") or {}
        prompt_tok = usage.get("prompt_tokens", 0)
        comp_tok = usage.get("completion_tokens", 0)
        cached_tok = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        reasoning_tok = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        telemetry = {
            "model": model or self.model,
            "elapsed_s": round(dt, 3),
            "prompt_tokens": prompt_tok,
            "cached_tokens": cached_tok,
            "completion_tokens": comp_tok,
            "reasoning_tokens": reasoning_tok,
            "decode_tok_per_s": round(comp_tok / max(dt, 1e-6), 2),
        }
        return parsed, telemetry

    def ocr_page_image(
        self,
        png_bytes: bytes,
        *,
        page_num: int,
        model: Optional[str] = None,
        max_tokens: int = 2048,
    ) -> tuple[str, dict]:
        """Run local GPU Vision OCR on a single rendered PDF page PNG via Basalt."""
        b64 = base64.b64encode(png_bytes).decode("ascii")
        payload = {
            "model": model or self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        {
                            "type": "text",
                            "text": (
                                f"Transcribe ALL readable text, headings, tables (as markdown tables), "
                                f"map legends, figure captions, and labels (especially any mention of "
                                f"'PCT', 'Propensity to Cycle Tool', 'Go Dutch', route names, costs, or tools) "
                                f"from PDF page {page_num}. Output clean markdown ONLY, no preamble."
                            ),
                        },
                    ],
                }
            ],
            "temperature": 0.0,
            "max_tokens": max_tokens,
        }
        data, dt = self._post_chat(payload, session_id=None)
        text = (data["choices"][0]["message"].get("content") or "").strip()
        usage = data.get("usage") or {}
        telemetry = {
            "page": page_num,
            "elapsed_s": round(dt, 3),
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
        }
        return text, telemetry
