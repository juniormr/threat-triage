"""Pruebas de resiliencia del adaptador compatible con OpenAI."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest
from openai import APIConnectionError, APITimeoutError

from threat_triage.adapters.llm.base import LLMProviderError
from threat_triage.adapters.llm.openai_compat import OpenAICompatProvider
from threat_triage.domain.models import Event, Finding, Severity


def _provider() -> OpenAICompatProvider:
    return OpenAICompatProvider(
        base_url="https://openrouter.ai/api/v1",
        api_key="test-key",
        model="openai/gpt-4o-mini",
    )


def _event() -> Event:
    return Event(
        id="nginx-000001",
        timestamp=datetime(2026, 12, 8, 10, 0, 1, tzinfo=UTC),
        ip="203.0.113.10",
        method="GET",
        path="/search",
        query="q=1' union select password from users--",
        raw=(
            "203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "
            '"GET /search?q=1\' union select password from users-- HTTP/1.1" '
            '200 512 "-" "Mozilla/5.0"'
        ),
        source="nginx",
    )


def _finding() -> Finding:
    return Finding(
        id="nginx-000001:SQLI-001",
        event_id="nginx-000001",
        rule_id="SQLI-001",
        matcher="aho_corasick",
        evidence="union select",
        severity_base=Severity.CRITICAL,
    )


def test_client_configures_strict_timeout_and_single_retry() -> None:
    provider = _provider()
    timeout = provider._client.timeout

    assert timeout.connect == 5.0
    assert timeout.read == 15.0
    assert provider._client.max_retries == 1


def test_triage_translates_timeout_to_provider_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = _provider()
    request = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")

    def raise_timeout(*_args: object, **_kwargs: object) -> None:
        raise APITimeoutError(request)

    monkeypatch.setattr(provider._client.chat.completions, "create", raise_timeout)

    with pytest.raises(LLMProviderError, match="tiempo de espera"):
        provider.triage(_finding(), _event())


def test_triage_translates_connection_error_to_provider_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = _provider()
    request = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")

    def raise_connection_error(*_args: object, **_kwargs: object) -> None:
        raise APIConnectionError(request=request)

    monkeypatch.setattr(provider._client.chat.completions, "create", raise_connection_error)

    with pytest.raises(LLMProviderError, match="conectar"):
        provider.triage(_finding(), _event())
