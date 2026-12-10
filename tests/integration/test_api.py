"""Pruebas de integración de la API FastAPI de la Fase 4."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from threat_triage.adapters.llm.base import LLMProviderError
from threat_triage.adapters.llm.mock import MockProvider
from threat_triage.domain.models import (
    Claim,
    Decision,
    Event,
    Finding,
    LLMTriage,
    Rule,
    RuleCategory,
    Severity,
)
from threat_triage.interfaces.api import app, get_store
from threat_triage.interfaces.runtime_config import (
    get_runtime_config,
    reset_runtime_config,
)
from threat_triage.interfaces.store import FindingStore

RAW_LOG = (
    "198.51.100.23 - - [08/Dec/2026:10:08:01 +0000] "
    '"GET /search?q=1\' union select password from users-- HTTP/1.1" '
    '500 512 "-" "Mozilla/5.0 (X11; Linux x86_64)"'
)

BENIGN_LOG = (
    "203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "
    '"GET /index.html HTTP/1.1" 200 5120 "-" "Mozilla/5.0"'
)


def _rule() -> Rule:
    return Rule(
        id="SQLI-001",
        name="Sonda de unión SQL",
        category=RuleCategory.SQLI,
        severity=Severity.CRITICAL,
        patterns=["union select"],
        enabled=True,
        description="Detecta intentos de exfiltración con UNION SELECT.",
    )


def _event() -> Event:
    return Event(
        id="nginx-000016",
        timestamp=datetime(2026, 12, 8, 10, 8, 1, tzinfo=UTC),
        ip="198.51.100.23",
        method="GET",
        path="/search",
        query="q=1' union select password from users--",
        body=None,
        headers={"user-agent": "Mozilla/5.0 (X11; Linux x86_64)"},
        raw=RAW_LOG,
        source="nginx",
    )


def _finding() -> Finding:
    return Finding(
        id="nginx-000016:SQLI-001",
        event_id="nginx-000016",
        rule_id="SQLI-001",
        matcher="aho_corasick",
        evidence="union select",
        severity_base=Severity.HIGH,
        llm_triage=LLMTriage(
            severity=Severity.HIGH,
            rationale="El payload contiene UNION SELECT sobre la query.",
            claims=[
                Claim(
                    id="claim-ok",
                    event_id="nginx-000016",
                    quote="union select",
                    verified=True,
                    reason="Cita verificada literalmente en el evento",
                ),
                Claim(
                    id="claim-bad",
                    event_id="nginx-000016",
                    quote="drop table users",
                    verified=False,
                    reason="Cita no encontrada en el evento",
                ),
            ],
        ),
        decision=Decision.ESCALATED,
    )


@pytest.fixture()
def client() -> Iterator[TestClient]:
    store = FindingStore.from_parts([_rule()], [_event()], [_finding()])
    app.dependency_overrides[get_store] = lambda: store
    reset_runtime_config()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    reset_runtime_config()


def test_list_findings_combines_detection_and_triage(client: TestClient) -> None:
    response = client.get("/api/findings")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    item = payload[0]
    assert item["id"] == "nginx-000016:SQLI-001"
    assert item["rule_name"] == "Sonda de unión SQL"
    assert item["event_ip"] == "198.51.100.23"
    assert item["claims_verified"] == 1
    assert item["claims_rejected"] == 1
    assert item["decision"] == "escalated"


def test_get_finding_returns_raw_event_and_claim_details(client: TestClient) -> None:
    response = client.get("/api/findings/nginx-000016:SQLI-001")

    assert response.status_code == 200
    detail = response.json()
    assert detail["event"]["raw"] == RAW_LOG
    assert detail["evidence"] == "union select"
    assert detail["llm_triage"]["rationale"].startswith("El payload")
    assert [claim["verified"] for claim in detail["llm_triage"]["claims"]] == [True, False]
    assert detail["llm_triage"]["claims"][1]["reason"] == "Cita no encontrada en el evento"
    assert detail["rule"]["id"] == "SQLI-001"


def test_decision_endpoint_updates_state_and_note(client: TestClient) -> None:
    response = client.post(
        "/api/findings/nginx-000016:SQLI-001/decision",
        json={"action": "false_positive", "note": "Tráfico de una prueba controlada."},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["decision"] == "false_positive"
    assert updated["decision_note"] == "Tráfico de una prueba controlada."

    fetched = client.get("/api/findings/nginx-000016:SQLI-001").json()
    assert fetched["decision"] == "false_positive"
    assert fetched["decision_note"] == "Tráfico de una prueba controlada."


def test_decision_endpoint_rejects_pending_action(client: TestClient) -> None:
    response = client.post(
        "/api/findings/nginx-000016:SQLI-001/decision",
        json={"action": "pending"},
    )

    assert response.status_code == 422


def test_get_finding_returns_404_for_unknown_id(client: TestClient) -> None:
    response = client.get("/api/findings/no-existe")

    assert response.status_code == 404


def test_retry_triage_updates_finding_with_current_provider(client: TestClient) -> None:
    get_runtime_config().update(provider="mock")

    response = client.post("/api/findings/nginx-000016:SQLI-001/triage")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["llm_triage"] is not None
    assert len(payload["llm_triage"]["claims"]) == 2
    assert payload["claims_verified"] == 1
    assert payload["claims_rejected"] == 1
    assert payload["severity_llm"] == "high"

    fetched = client.get("/api/findings/nginx-000016:SQLI-001").json()
    assert fetched["llm_triage"]["rationale"] == payload["llm_triage"]["rationale"]


def test_retry_triage_returns_404_for_unknown_id(client: TestClient) -> None:
    response = client.post("/api/findings/no-existe/triage")

    assert response.status_code == 404


def test_retry_triage_fills_a_finding_without_triage(client: TestClient) -> None:
    store = FindingStore.from_parts(
        [_rule()],
        [_event()],
        [
            _finding().model_copy(
                update={"llm_triage": None, "decision": Decision.PENDING}
            )
        ],
    )
    app.dependency_overrides[get_store] = lambda: store
    get_runtime_config().update(provider="mock")

    response = client.post("/api/findings/nginx-000016:SQLI-001/triage")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["llm_triage"] is not None
    assert len(payload["llm_triage"]["claims"]) == 2
    assert payload["claims_verified"] == 1


def test_retry_triage_returns_500_when_provider_fails(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailingProvider:
        def triage(self, finding: Finding, event: Event) -> LLMTriage:
            raise LLMProviderError("El proveedor LLM excedió el tiempo de espera.")

    monkeypatch.setattr(
        "threat_triage.interfaces.api.build_llm_provider",
        lambda *_args, **_kwargs: FailingProvider(),
    )

    response = client.post("/api/findings/nginx-000016:SQLI-001/triage")

    assert response.status_code == 500
    assert response.json()["detail"] == "El proveedor LLM excedió el tiempo de espera."


def test_metrics_summary_counts_events_findings_claims_and_decisions(
    client: TestClient,
) -> None:
    response = client.get("/api/metrics/summary")

    assert response.status_code == 200
    metrics = response.json()
    assert metrics["total_events"] == 1
    assert metrics["total_findings"] == 1
    assert metrics["claims_verified"] == 1
    assert metrics["claims_rejected"] == 1
    assert metrics["by_severity"]["high"] == 1
    assert metrics["by_severity"]["critical"] == 0
    assert metrics["by_decision"]["escalated"] == 1


def test_scan_upload_runs_full_pipeline_and_updates_store(client: TestClient) -> None:
    content = f"{RAW_LOG}\n{BENIGN_LOG}\n".encode()

    response = client.post(
        "/api/scan",
        files={"file": ("access.log", content, "text/plain")},
        data={"provider": "mock", "matcher": "aho_corasick"},
    )

    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["filename"] == "access.log"
    assert summary["source"] == "upload-access"
    assert summary["events_processed"] == 2
    assert summary["findings_detected"] == 1
    assert summary["claims_verified"] == 1
    assert summary["claims_rejected"] == 1
    assert summary["by_severity"]["critical"] == 1
    assert summary["warning"] is None

    findings = client.get("/api/findings").json()
    assert len(findings) == 2
    assert any(item["id"].startswith("upload-access-") for item in findings)


def test_scan_rejects_empty_upload(client: TestClient) -> None:
    response = client.post(
        "/api/scan",
        files={"file": ("empty.log", b"", "text/plain")},
    )

    assert response.status_code == 400


def test_history_returns_empty_list_before_first_scan(client: TestClient) -> None:
    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json() == []


def test_scan_records_history_entry(client: TestClient) -> None:
    content = f"{RAW_LOG}\n{BENIGN_LOG}\n".encode()

    scan = client.post(
        "/api/scan",
        files={"file": ("access.log", content, "text/plain")},
        data={"provider": "mock", "matcher": "aho_corasick"},
    )
    assert scan.status_code == 200, scan.text

    history = client.get("/api/history")

    assert history.status_code == 200
    items = history.json()
    assert len(items) == 1
    item = items[0]
    assert item["filename"] == "access.log"
    assert item["source"] == "upload-access"
    assert item["events_count"] == 2
    assert item["findings_count"] == 1
    assert item["claims_verified"] == 1
    assert item["claims_rejected"] == 1
    assert item["by_severity"]["critical"] == 1
    assert item["warning"] is None
    assert item["id"]


def test_history_keeps_the_ten_most_recent_scans(client: TestClient) -> None:
    for index in range(12):
        response = client.post(
            "/api/scan",
            files={
                "file": (f"access-{index}.log", RAW_LOG.encode(), "text/plain"),
            },
            data={"provider": "mock", "matcher": "aho_corasick"},
        )
        assert response.status_code == 200, response.text

    items = client.get("/api/history").json()

    assert len(items) == 10
    assert items[0]["filename"] == "access-11.log"
    assert items[-1]["filename"] == "access-2.log"


def test_config_endpoint_exposes_masked_api_key(client: TestClient) -> None:
    get_runtime_config().update(
        provider="openai_compat",
        base_url="https://api.groq.com/openai/v1",
        api_key="sk-secret-abcd1234",
        model="llama-3.3-70b-versatile",
    )

    response = client.get("/api/config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "openai_compat"
    assert payload["base_url"] == "https://api.groq.com/openai/v1"
    assert payload["model"] == "llama-3.3-70b-versatile"
    assert payload["api_key"] == "sk-...1234"
    assert payload["has_api_key"] is True


def test_config_update_changes_runtime_state(client: TestClient) -> None:
    response = client.put(
        "/api/config",
        json={
            "llm_provider": "openai_compat",
            "llm_base_url": "https://api.groq.com/openai/v1",
            "llm_api_key": "gsk_9876543210",
            "llm_model": "llama-3.1-8b-instant",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["api_key"] == "gsk...3210"
    assert payload["has_api_key"] is True

    snapshot = get_runtime_config().snapshot()
    assert snapshot.provider == "openai_compat"
    assert snapshot.base_url == "https://api.groq.com/openai/v1"
    assert snapshot.api_key == "gsk_9876543210"
    assert snapshot.model == "llama-3.1-8b-instant"


def test_config_update_preserves_omitted_api_key(client: TestClient) -> None:
    get_runtime_config().update(api_key="sk-existing-1234")

    response = client.put(
        "/api/config",
        json={
            "llm_provider": "openai_compat",
            "llm_base_url": "https://api.openai.com/v1",
            "llm_model": "gpt-4o-mini",
        },
    )

    assert response.status_code == 200
    assert get_runtime_config().snapshot().api_key == "sk-existing-1234"


def test_scan_uses_runtime_configuration(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_runtime_config().update(
        provider="openai_compat",
        base_url="https://api.groq.com/openai/v1",
        api_key="sk-runtime-1234",
        model="llama-3.3-70b-versatile",
    )
    captured: dict[str, str | None] = {}

    def fake_build_llm_provider(
        name: str,
        model: str | None = None,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
    ) -> MockProvider:
        captured.update(
            {
                "name": name,
                "model": model,
                "base_url": base_url,
                "api_key": api_key,
            }
        )
        return MockProvider.demo()

    monkeypatch.setattr(
        "threat_triage.interfaces.api.build_llm_provider",
        fake_build_llm_provider,
    )

    response = client.post(
        "/api/scan",
        files={"file": ("access.log", RAW_LOG.encode(), "text/plain")},
        data={"matcher": "aho_corasick"},
    )

    assert response.status_code == 200, response.text
    assert captured == {
        "name": "openai_compat",
        "model": "llama-3.3-70b-versatile",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key": "sk-runtime-1234",
    }


def test_scan_requires_api_key_from_settings(client: TestClient) -> None:
    get_runtime_config().update(provider="openai_compat", api_key="")

    response = client.post(
        "/api/scan",
        files={"file": ("access.log", RAW_LOG.encode(), "text/plain")},
        data={"matcher": "aho_corasick"},
    )

    assert response.status_code == 400
    assert "Ajustes" in response.json()["detail"]


def test_scan_keeps_deterministic_results_when_llm_fails(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailingProvider:
        def triage(self, finding: Finding, event: Event) -> LLMTriage:
            raise LLMProviderError("El proveedor LLM excedió el tiempo de espera.")

    monkeypatch.setattr(
        "threat_triage.interfaces.api.build_llm_provider",
        lambda *_args, **_kwargs: FailingProvider(),
    )

    response = client.post(
        "/api/scan",
        files={"file": ("access.log", RAW_LOG.encode(), "text/plain")},
        data={"provider": "mock", "matcher": "aho_corasick"},
    )

    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["events_processed"] == 1
    assert summary["findings_detected"] == 1
    assert summary["warning"] == (
        "Detección determinista completada. El triaje con IA falló o excedió el tiempo de espera."
    )

    findings = client.get("/api/findings").json()
    assert any(item["id"].startswith("upload-access-") for item in findings)


def test_clear_data_endpoint_empties_store(client: TestClient) -> None:
    response = client.delete("/api/data")

    assert response.status_code == 200, response.text
    assert response.json() == {"cleared_events": 1, "cleared_findings": 1}

    metrics = client.get("/api/metrics/summary").json()
    assert metrics["total_events"] == 0
    assert metrics["total_findings"] == 0
    assert metrics["claims_verified"] == 0
    assert metrics["claims_rejected"] == 0
    assert client.get("/api/findings").json() == []


def _models_response(payload: dict[str, object]) -> httpx.Response:
    return httpx.Response(
        200,
        json=payload,
        request=httpx.Request("GET", "https://openrouter.ai/api/v1/models"),
    )


def test_models_endpoint_returns_only_free_models(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload: dict[str, object] = {
        "data": [
            {
                "id": "vendor/paid",
                "name": "Modelo de pago",
                "pricing": {"prompt": "0.000001", "completion": "0.000002"},
            },
            {
                "id": "vendor/free-b",
                "name": "Zeta free",
                "pricing": {"prompt": "0", "completion": "0"},
            },
            {
                "id": "vendor/free-a",
                "name": "Alfa free",
                "pricing": {"prompt": "0", "completion": "0"},
            },
            {
                "id": "vendor/partial",
                "name": "Solo prompt gratis",
                "pricing": {"prompt": "0", "completion": "0.001"},
            },
            {"id": "vendor/no-pricing", "name": "Sin precios"},
        ]
    }

    def fake_get(url: str, timeout: float) -> httpx.Response:
        assert url == "https://openrouter.ai/api/v1/models"
        assert timeout == 10.0
        return _models_response(payload)

    monkeypatch.setattr("threat_triage.interfaces.api.httpx.get", fake_get)

    response = client.get("/api/models")

    assert response.status_code == 200, response.text
    assert response.json() == [
        {"id": "vendor/free-a", "name": "Alfa free"},
        {"id": "vendor/free-b", "name": "Zeta free"},
    ]


def test_models_endpoint_returns_empty_list_on_network_error(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing_get(url: str, timeout: float) -> httpx.Response:
        raise httpx.ConnectError(
            "sin conexión",
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr("threat_triage.interfaces.api.httpx.get", failing_get)

    response = client.get("/api/models")

    assert response.status_code == 200
    assert response.json() == []


def test_models_endpoint_returns_empty_list_on_upstream_error(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "threat_triage.interfaces.api.httpx.get",
        lambda *_args, **_kwargs: httpx.Response(
            503,
            request=httpx.Request("GET", "https://openrouter.ai/api/v1/models"),
        ),
    )

    response = client.get("/api/models")

    assert response.status_code == 200
    assert response.json() == []


def test_models_endpoint_returns_empty_list_on_invalid_payload(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "threat_triage.interfaces.api.httpx.get",
        lambda *_args, **_kwargs: httpx.Response(
            200,
            json={"data": "no es una lista"},
            request=httpx.Request("GET", "https://openrouter.ai/api/v1/models"),
        ),
    )

    response = client.get("/api/models")

    assert response.status_code == 200
    assert response.json() == []


def test_legacy_v1_models_redirects_to_api_models(client: TestClient) -> None:
    response = client.get("/v1/models", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/api/models"
