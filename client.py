"""Local Ollama client used by INDUSIQ's AI features.

Requires the Ollama desktop/service to be running and the configured model
to have been pulled locally (for example: ollama pull qwen3-vl:4b).
"""
from __future__ import annotations
import json
import os
import re
import time
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def get_model() -> str:
    """Return the local Ollama model name."""
    return os.getenv("OLLAMA_MODEL", "qwen3-vl:4b").strip()


@lru_cache(maxsize=1)
def get_ollama_client():
    """Create one reusable Ollama client."""
    try:
        from ollama import Client
    except ImportError as error:
        raise RuntimeError(
            "The Ollama Python package is missing. Run: pip install -r requirements.txt"
        ) from error

    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").strip()
    return Client(host=host)


def _message_content(response) -> str:
    """Support both Ollama response objects and dictionary responses."""
    message = getattr(response, "message", None)
    if message is not None:
        content = getattr(message, "content", None)
        if content is not None:
            return str(content)

    if isinstance(response, dict):
        message = response.get("message") or {}
        if isinstance(message, dict) and message.get("content") is not None:
            return str(message["content"])

    raise ValueError("Ollama returned a response without message content.")


def _parse_json_content(content: str):
    """Parse JSON, tolerating a surrounding Markdown code fence."""
    text = (content or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Recover a JSON object/array if the model added a short preamble.
        starts = [pos for pos in (text.find("{"), text.find("[")) if pos >= 0]
        if starts:
            candidate = text[min(starts):]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
        raise ValueError(
            "Ollama returned invalid JSON. Try again or inspect the model output."
        )


def chat_text(
    messages: list[dict],
    *,
    max_retries: int = 0,
) -> str:
    """Send a text-only chat request to the local model."""
    client = get_ollama_client()
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = client.chat(
                model=get_model(),
                messages=messages,
                options={"temperature": 0},
            )
            return _message_content(response)
        except Exception as error:
            last_error = error
            if attempt >= max_retries:
                break
            time.sleep(1 + attempt)

    raise RuntimeError(
        "Could not get a response from Ollama. Confirm the Ollama app is running "
        f"and that the model '{get_model()}' is installed. Details: {last_error}"
    ) from last_error


def chat_image(image_path: str, prompt: str) -> str:
    """Send one local image to a vision-capable Ollama model."""
    client = get_ollama_client()
    try:
        response = client.chat(
            model=get_model(),
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                    "images": [image_path],
                }
            ],
            options={"temperature": 0},
        )
        return _message_content(response)
    except Exception as error:
        raise RuntimeError(
            "Ollama image analysis failed. Confirm that the configured model "
            f"'{get_model()}' supports images and that Ollama is running. "
            f"Details: {error}"
        ) from error


def chat_json(
    messages: list[dict],
    *,
    response_format: dict | None = None,
    max_retries: int = 0,
):
    """Request and parse a JSON response from Ollama."""
    client = get_ollama_client()
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            kwargs = {
                "model": get_model(),
                "messages": messages,
                "format": "json" if response_format else "",
                "options": {"temperature": 0},
            }
            if not response_format:
                kwargs.pop("format")

            response = client.chat(**kwargs)
            return _parse_json_content(_message_content(response))
        except Exception as error:
            last_error = error
            if attempt >= max_retries:
                break
            time.sleep(1 + attempt)

    if isinstance(last_error, ValueError):
        raise last_error
    raise RuntimeError(
        "Could not get a JSON response from Ollama. Confirm the Ollama app is "
        f"running and model '{get_model()}' is installed. Details: {last_error}"
    ) from last_error
