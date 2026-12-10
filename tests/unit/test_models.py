"""Pruebas unitarias de los modelos de dominio."""

from datetime import UTC, datetime

from threat_triage.domain.models import Event


def test_event_can_be_instantiated() -> None:
    """Un evento completo se construye y conserva sus valores."""
    event = Event(
        id="evt-001",
        timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        ip="192.0.2.10",
        method="GET",
        path="/login",
        query="user=demo",
        body=None,
        headers={"user-agent": "synthetic-client"},
        raw='192.0.2.10 - - [01/Jan/2026:12:00:00 +0000] "GET /login?user=demo HTTP/1.1"',
        source="synthetic",
    )

    assert event.source == "synthetic"
    assert event.method == "GET"
    assert event.headers["user-agent"] == "synthetic-client"
