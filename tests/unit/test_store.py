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
    assert store.list_history() == []


def test_record_scan_keeps_only_the_last_ten_newest_first() -> None:
    store = FindingStore([])

    for index in range(12):
        store.record_scan(
            filename=f"scan-{index}.log",
            source=f"source-{index}",
            events=[],
            findings=[],
        )

    history = store.list_history()

    assert len(history) == 10
    assert history[0].filename == "scan-11.log"
    assert history[-1].filename == "scan-2.log"
    assert len({record.id for record in history}) == 10


def test_clear_also_empties_scan_history() -> None:
    store = FindingStore([])
    store.record_scan(filename="scan.log", source="source", events=[], findings=[])

    store.clear()

    assert store.list_history() == []
