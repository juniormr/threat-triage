"""Pruebas de integración del pipeline de triaje verificable."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from threat_triage.adapters.llm.mock import HALLUCINATED_QUOTE, MockProvider
from threat_triage.application.triage import TriageService
from threat_triage.domain.models import (
    Claim,
    Decision,
    Event,
    Finding,
    LLMTriage,
    Severity,
)
from threat_triage.domain.verifier import ClaimVerifier
from threat_triage.interfaces.cli import app

RAW_LOG = (
    "198.51.100.23 - - [08/Dec/2026:10:08:01 +0000] "
    '"GET /search?q=1\' union select password from users-- HTTP/1.1" '
    '500 512 "-" "Mozilla/5.0 (X11; Linux x86_64)"'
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


def _finding(severity: Severity = Severity.HIGH) -> Finding:
    return Finding(
        id="nginx-000016:SQLI-001",
        event_id="nginx-000016",
        rule_id="SQLI-001",
        matcher="aho_corasick",
        evidence="union select",
        severity_base=severity,
    )


@pytest.mark.parametrize(
    ("severity", "expected"),
    [
        (Severity.HIGH, Decision.ESCALATED),
        (Severity.CRITICAL, Decision.ESCALATED),
        (Severity.MEDIUM, Decision.PENDING),
        (Severity.LOW, Decision.PENDING),
    ],
)
def test_mock_triage_accepts_real_claim_and_rejects_hallucination(
    severity: Severity, expected: Decision
) -> None:
    event = _event()
    finding = _finding(severity)

    triage, claims, decision = TriageService(verifier=ClaimVerifier()).triage(
        finding, event, MockProvider.demo()
    )

    assert triage.severity == severity
    assert len(claims) == 2
    assert claims[0].verified is True
    assert claims[0].quote == "union select"
    assert claims[1].verified is False
    assert claims[1].quote == HALLUCINATED_QUOTE
    assert claims[1].reason == "Cita no encontrada en el evento"
    assert decision == expected
    assert finding.decision == expected
    assert finding.llm_triage is not None
    assert [claim.verified for claim in finding.llm_triage.claims] == [True, False]


def test_triage_without_verified_claims_is_dismissed() -> None:
    event = _event()
    finding = _finding(Severity.CRITICAL)
    provider = MockProvider(
        canned_response=LLMTriage(
            severity=Severity.CRITICAL,
            rationale="El modelo inventa toda la evidencia.",
            claims=[
                Claim(
                    id="claim-only-hallucination",
                    event_id=event.id,
                    quote="root::0:0:root:/root:/bin/bash",
                )
            ],
        )
    )

    _, claims, decision = TriageService(verifier=ClaimVerifier()).triage(finding, event, provider)

    assert claims[0].verified is False
    assert decision == Decision.DISMISSED
    assert finding.decision == Decision.DISMISSED


def test_triage_cli_generates_json_with_final_decisions(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    output = tmp_path / "triage.json"
    finding = _finding(Severity.HIGH)
    report.write_text(
        json.dumps([finding.model_dump(mode="json")], ensure_ascii=False),
        encoding="utf-8",
    )

    result = CliRunner().invoke(
        app,
        [
            "triage",
            "--input",
            str(report),
            "--provider",
            "mock",
            "--output",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Claims verificados: 1; rechazados: 1." in result.output
    assert "escalated=1" in result.output

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert len(payload) == 1
    assert payload[0]["decision"] == "escalated"
    assert payload[0]["llm_triage"]["claims"][0]["verified"] is True
    assert payload[0]["llm_triage"]["claims"][1]["verified"] is False
