"""Pruebas del almacén en memoria y su estado inicial."""

from __future__ import annotations

from threat_triage.interfaces.store import FindingStore


def test_from_defaults_starts_without_events_or_findings() -> None:
    store = FindingStore.from_defaults()

    metrics = store.metrics()
    assert metrics.total_events == 0
    assert metrics.total_findings == 0
    assert metrics.claims_verified == 0
    assert metrics.claims_rejected == 0
    assert store.list_findings() == []
