"""Pruebas de integración de la API FastAPI de la Fase 4."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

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
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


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

    findings = client.get("/api/findings").json()
    assert len(findings) == 2
    assert any(item["id"].startswith("upload-access-") for item in findings)


def test_scan_rejects_empty_upload(client: TestClient) -> None:
    response = client.post(
        "/api/scan",
        files={"file": ("empty.log", b"", "text/plain")},
    )

    assert response.status_code == 400
