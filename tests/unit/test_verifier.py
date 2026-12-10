"""Pruebas unitarias del verificador determinista de claims."""

from __future__ import annotations

from datetime import UTC, datetime

from threat_triage.domain.models import Claim, Event, LLMTriage, Severity
from threat_triage.domain.verifier import ClaimVerifier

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


def _triage() -> LLMTriage:
    return LLMTriage(
        severity=Severity.HIGH,
        rationale="Intento de inyección SQL con UNION SELECT.",
        claims=[
            Claim(id="claim-ok", event_id="nginx-000016", quote="union select"),
            Claim(id="claim-wrong-event", event_id="nginx-999999", quote="union select"),
            Claim(id="claim-hallucinated", event_id="nginx-000016", quote="drop table users"),
        ],
    )


def test_verifier_accepts_literal_quote_and_rejects_wrong_event_and_hallucination() -> None:
    triage = _triage()

    claims = ClaimVerifier().verify(triage, _event())

    assert len(claims) == 3
    assert claims[0].verified is True
    assert claims[0].reason == "Cita verificada literalmente en el evento"

    assert claims[1].verified is False
    assert claims[1].reason == "ID de evento incorrecto"

    assert claims[2].verified is False
    assert claims[2].reason == "Cita no encontrada en el evento"


def test_verifier_does_not_mutate_the_original_triage() -> None:
    triage = _triage()

    ClaimVerifier().verify(triage, _event())

    assert all(claim.verified is False for claim in triage.claims)
    assert all(claim.reason == "" for claim in triage.claims)


def test_verifier_collapses_whitespace_and_ignores_case() -> None:
    event = _event()
    triage = LLMTriage(
        severity=Severity.MEDIUM,
        rationale="Prueba de normalización.",
        claims=[
            Claim(
                id="claim-normalized",
                event_id=event.id,
                quote="UNION   SELECT",
            )
        ],
    )

    claims = ClaimVerifier().verify(triage, event)

    assert claims[0].verified is True


def test_verifier_checks_path_and_query_when_raw_is_incomplete() -> None:
    event = _event().model_copy(update={"raw": "línea sin la petición completa"})
    triage = LLMTriage(
        severity=Severity.HIGH,
        rationale="La cita está en path + query.",
        claims=[
            Claim(
                id="claim-target",
                event_id=event.id,
                quote="/search?q=1' union select password from users--",
            )
        ],
    )

    claims = ClaimVerifier().verify(triage, event)

    assert claims[0].verified is True


def test_verifier_rejects_empty_quote() -> None:
    event = _event()
    triage = LLMTriage(
        severity=Severity.HIGH,
        rationale="Cita vacía.",
        claims=[Claim(id="claim-empty", event_id=event.id, quote="   ")],
    )

    claims = ClaimVerifier().verify(triage, event)

    assert claims[0].verified is False
    assert claims[0].reason == "Cita vacía o compuesta solo por espacios"
