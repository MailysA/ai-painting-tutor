"""Thin, interchangeable multimodal LLM layer (Claude or OpenAI) returning parsed JSON."""

from __future__ import annotations

import base64
import json
import re
from typing import Protocol

from backend.config import Settings, get_settings


class LLMError(RuntimeError):
    pass


class LLMProvider(Protocol):
    name: str

    def complete_json(self, system: str, prompt: str, image: bytes | None = None, media_type: str = "image/png") -> dict: ...


def parse_json(text: str) -> dict:
    """Extract a JSON object from a model reply (tolerates ```json fences and prose around it)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else text[text.find("{") : text.rfind("}") + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Model did not return valid JSON: {exc}") from exc


class ClaudeProvider:
    name = "claude"

    def __init__(self, settings: Settings):
        import anthropic

        if not settings.anthropic_api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set.")
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=settings.llm_timeout_s, max_retries=2)
        self.model = settings.claude_model
        self.max_tokens = settings.llm_max_tokens

    def complete_json(self, system: str, prompt: str, image: bytes | None = None, media_type: str = "image/png") -> dict:
        content: list[dict] = []
        if image is not None:
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(image).decode()},
            })
        content.append({"type": "text", "text": prompt})
        import anthropic

        try:
            with self.client.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[{"role": "user", "content": content}],
            ) as stream:
                msg = stream.get_final_message()
        except anthropic.APIError as exc:
            raise LLMError(f"Claude request failed: {exc}") from exc
        text = "".join(b.text for b in msg.content if b.type == "text")
        return parse_json(text)


class OpenAIProvider:
    name = "openai"

    def __init__(self, settings: Settings):
        import openai

        if not settings.openai_api_key:
            raise LLMError("OPENAI_API_KEY is not set.")
        self.client = openai.OpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_s, max_retries=2)
        self.model = settings.openai_model
        self.max_tokens = settings.llm_max_tokens

    def complete_json(self, system: str, prompt: str, image: bytes | None = None, media_type: str = "image/png") -> dict:
        content: list[dict] = [{"type": "text", "text": prompt}]
        if image is not None:
            url = f"data:{media_type};base64,{base64.b64encode(image).decode()}"
            content.insert(0, {"type": "image_url", "image_url": {"url": url}})
        import openai

        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                # Current models reject the older `max_tokens`; this limit also counts reasoning tokens.
                max_completion_tokens=self.max_tokens,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": content}],
            )
        except openai.APIError as exc:
            raise LLMError(f"OpenAI request failed: {exc}") from exc
        return parse_json(resp.choices[0].message.content or "")


def get_llm(settings: Settings | None = None) -> LLMProvider | None:
    """Returns the configured provider, or None in mock mode."""
    s = settings or get_settings()
    if s.llm_provider == "claude":
        return ClaudeProvider(s)
    if s.llm_provider == "openai":
        return OpenAIProvider(s)
    return None
