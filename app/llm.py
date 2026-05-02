"""Thin factory around ``ChatOllama`` so agents share one init path.

Local Small Language Models occasionally emit wrapping noise (markdown fences,
preambles) around JSON output. ``extract_json`` quarantines that parsing in
one place so every agent gets the same robust handling.
"""
from __future__ import annotations

import json
import re
from typing import Any

from langchain_ollama import ChatOllama

from app.config import SETTINGS


def build_llm(model: str, temperature: float | None = None) -> ChatOllama:
    """Return a ``ChatOllama`` configured for this project's runtime."""
    return ChatOllama(
        model=model,
        base_url=SETTINGS.ollama_base_url,
        temperature=SETTINGS.temperature if temperature is None else temperature,
        num_ctx=8192,
    )


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json(text: str) -> Any:
    """Extract the first JSON object/array from an LLM response.

    SLMs often wrap JSON in fences or add a short preamble. We strip fences,
    then fall back to locating the first balanced ``{...}`` or ``[...]`` block.
    Raises ``ValueError`` if nothing parseable is found.
    """
    if not isinstance(text, str):
        raise ValueError(f"Expected string, got {type(text).__name__}")

    m = _FENCE.search(text)
    if m:
        candidate = m.group(1).strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start == -1:
            continue
        depth = 0
        for i in range(start, len(text)):
            ch = text[i]
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    chunk = text[start : i + 1]
                    try:
                        return json.loads(chunk)
                    except json.JSONDecodeError:
                        break

    raise ValueError(f"No JSON payload found in response: {text[:200]!r}")
