"""Diagnóstico aislado de la conexión con OpenRouter.

Uso (PowerShell)::

    $env:OPENROUTER_API_KEY = "sk-or-..."
    .venv\\Scripts\\python.exe scripts\\test_llm.py

Uso (bash)::

    OPENROUTER_API_KEY=sk-or-... .venv/bin/python scripts/test_llm.py

El script no depende de la API de threat-triage: solo valida que el SDK de
OpenAI pueda alcanzar OpenRouter y responder dentro de un timeout estricto.
"""

from __future__ import annotations

import os
import sys
from typing import Any

import httpx
from openai import APIConnectionError, APITimeoutError, OpenAI, OpenAIError

BASE_URL = "https://openrouter.ai/api/v1"
MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")
PROMPT = "Responde solo con la palabra OK"
TIMEOUT_SECONDS = 10.0


def _build_timeout() -> Any:
    """Crea un timeout de 10 s compatible con la versión instalada del SDK."""

    strict = httpx.Timeout(10.0)
    try:
        from openai import Timeout as OpenAITimeout
    except ImportError:  # pragma: no cover - SDK antiguos basados en httpx
        return strict
    return OpenAITimeout(**strict.as_dict())


def main() -> int:
    """Ejecuta la petición de diagnóstico y devuelve un código de salida."""

    api_key = (os.getenv("OPENROUTER_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    if not api_key:
        print(
            "ERROR: falta OPENROUTER_API_KEY (o LLM_API_KEY). "
            "Expórtala antes de ejecutar el diagnóstico.",
            file=sys.stderr,
        )
        return 1

    client = OpenAI(
        base_url=BASE_URL,
        api_key=api_key,
        timeout=_build_timeout(),
        max_retries=0,
    )

    print(f"Endpoint: {BASE_URL}")
    print(f"Modelo:   {MODEL}")
    print(f"Timeout:  {TIMEOUT_SECONDS:.0f}s")
    print(f"Prompt:   {PROMPT}")

    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": PROMPT}],
            temperature=0.0,
        )
    except APITimeoutError as exc:
        print(
            f"TIMEOUT: el proveedor no respondió en {TIMEOUT_SECONDS:.0f}s: {exc}",
            file=sys.stderr,
        )
        return 2
    except APIConnectionError as exc:
        print(
            f"CONEXIÓN: no se pudo alcanzar {BASE_URL}: {exc}",
            file=sys.stderr,
        )
        return 3
    except OpenAIError as exc:
        print(f"PROVEEDOR: {exc}", file=sys.stderr)
        return 4

    if not completion.choices:
        print("ERROR: la respuesta no contiene choices.", file=sys.stderr)
        return 5

    content = completion.choices[0].message.content
    print(f"RESPUESTA: {content!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
