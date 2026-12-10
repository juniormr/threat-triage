"""Almacén en memoria para el MVP de la API.

La Fase 4 no usa SQLite todavía. El almacén carga ``report.json`` y
``triage.json`` si existen, cruza los hallazgos con los eventos del log
sintético y mantiene las decisiones humanas en memoria. Reemplazar esta pieza
por el adaptador SQLite no debe cambiar el contrato de la API.
"""

from __future__ import annotations

import logging
import os
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from threat_triage.adapters.rules import RuleCatalogError, load_rules
from threat_triage.domain.models import (
    Decision,
    Event,
    Finding,
    LLMTriage,
    Rule,
    Severity,
)

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_SCAN_HISTORY_LIMIT = 10


@dataclass(frozen=True, slots=True)
class ScanRecord:
    """Resumen inmutable de un escaneo ejecutado por la API."""

    id: str
    filename: str
    timestamp: datetime
    source: str
    events_count: int
    findings_count: int
    claims_verified: int
    claims_rejected: int
    by_severity: dict[str, int]
    by_decision: dict[str, int]
    warning: str | None = None


@dataclass(frozen=True, slots=True)
class FindingStats:
    """Conteos agregados calculados sobre una colección de hallazgos."""

    claims_verified: int
    claims_rejected: int
    by_severity: dict[str, int]
    by_decision: dict[str, int]


@dataclass(frozen=True, slots=True)
class Metrics:
    """Resumen global que consume el dashboard."""

    total_events: int
    total_findings: int
    claims_verified: int
    claims_rejected: int
    by_severity: dict[str, int]
    by_decision: dict[str, int]


@dataclass(slots=True)
class FindingRecord:
    """Hallazgo, evento y metadatos de regla listos para serializar."""

    finding: Finding
    event: Event
    rule: Rule | None
    decision_note: str = ""


class FindingStore:
    """Estado en memoria de eventos, hallazgos, decisiones e historial.

    Las lecturas devuelven copias para que la capa HTTP no altere el estado
    compartido. Las escrituras se serializan con un lock reentrante.
    """

    def __init__(self, rules: list[Rule]) -> None:
        self._lock = threading.RLock()
        self._rules = list(rules)
        self._rules_by_id = {rule.id: rule for rule in rules}
        self._events: dict[str, Event] = {}
        self._records: dict[str, FindingRecord] = {}
        self._history: list[ScanRecord] = []

    @classmethod
    def from_defaults(cls) -> FindingStore:
        """Carga únicamente el catálogo de reglas y arranca sin datos.

        El dashboard debe iniciar vacío: los eventos y hallazgos se cargan
        exclusivamente a través de ``POST /api/scan``. Los antiguos
        ``report.json`` y ``triage.json`` ya no se leen al arrancar el servidor.
        """

        root = _PROJECT_ROOT
        rules = _load_rules(
            _env_path("THREAT_TRIAGE_RULES_PATH", root / "rules" / "signatures.yaml")
        )
        return cls(rules)

    @classmethod
    def from_parts(
        cls,
        rules: list[Rule],
        events: list[Event],
        findings: list[Finding],
    ) -> FindingStore:
        """Construye un almacén con datos ya cargados (útil en pruebas)."""

        store = cls(rules)
        store._add(events, findings)
        return store

    @property
    def rules(self) -> list[Rule]:
        """Reglas cargadas, usadas por el endpoint de escaneo."""

        with self._lock:
            return list(self._rules)

    def list_findings(
        self,
        *,
        severity: Severity | None = None,
        decision: Decision | None = None,
    ) -> list[FindingRecord]:
        """Devuelve copias de los hallazgos, opcionalmente filtradas."""

        with self._lock:
            records = [_copy_record(record) for record in self._records.values()]

        if severity is not None:
            records = [record for record in records if record.finding.severity_base == severity]
        if decision is not None:
            records = [record for record in records if record.finding.decision == decision]
        return records

    def get(self, finding_id: str) -> FindingRecord | None:
        """Busca un hallazgo por identificador."""

        with self._lock:
            record = self._records.get(finding_id)
            return _copy_record(record) if record is not None else None

    def update_decision(
        self,
        finding_id: str,
        decision: Decision,
        note: str,
    ) -> FindingRecord | None:
        """Actualiza la decisión humana y la nota asociada."""

        with self._lock:
            record = self._records.get(finding_id)
            if record is None:
                return None
            record.finding = record.finding.model_copy(update={"decision": decision})
            record.decision_note = note
            return _copy_record(record)

    def update_triage(
        self,
        finding_id: str,
        triage: LLMTriage,
        decision: Decision,
    ) -> FindingRecord | None:
        """Guarda el resultado de un triaje reintentado sobre un hallazgo.

        Solo reemplaza la propuesta del LLM y la decisión determinista; conserva
        la nota y el resto de metadatos del hallazgo.

        Returns:
            Copia del hallazgo actualizado, o ``None`` si no existe.
        """

        with self._lock:
            record = self._records.get(finding_id)
            if record is None:
                return None
            record.finding = record.finding.model_copy(
                update={
                    "llm_triage": triage.model_copy(deep=True),
                    "decision": decision,
                }
            )
            return _copy_record(record)

    def replace_source(
        self,
        source: str,
        events: list[Event],
        findings: list[Finding],
    ) -> None:
        """Reemplaza los datos de un mismo origen de log de forma idempotente."""

        with self._lock:
            stale_event_ids = {
                event_id
                for event_id, event in self._events.items()
                if event.source == source
            }
            for event_id in stale_event_ids:
                self._events.pop(event_id, None)
            for finding_id, record in list(self._records.items()):
                if record.event.id in stale_event_ids:
                    self._records.pop(finding_id, None)

            self._add(events, findings)

    def clear(self) -> tuple[int, int]:
        """Elimina eventos, hallazgos e historial en memoria y conserva las reglas.

        Returns:
            Tupla ``(eventos_eliminados, hallazgos_eliminados)``.
        """

        with self._lock:
            cleared_events = len(self._events)
            cleared_findings = len(self._records)
            self._events.clear()
            self._records.clear()
            self._history.clear()
            return cleared_events, cleared_findings

    def record_scan(
        self,
        *,
        filename: str,
        source: str,
        events: list[Event],
        findings: list[Finding],
        warning: str | None = None,
    ) -> ScanRecord:
        """Registra un escaneo y conserva solo los más recientes.

        El historial guarda un resumen agregado: nombre del archivo, conteos y
        contexto del lote. No conserva los hallazgos originales, de modo que el
        costo en memoria queda acotado independientemente del tamaño del log.
        """

        stats = summarize_findings(findings)
        record = ScanRecord(
            id=uuid.uuid4().hex[:12],
            filename=filename,
            timestamp=datetime.now(UTC),
            source=source,
            events_count=len(events),
            findings_count=len(findings),
            claims_verified=stats.claims_verified,
            claims_rejected=stats.claims_rejected,
            by_severity=dict(stats.by_severity),
            by_decision=dict(stats.by_decision),
            warning=warning,
        )

        with self._lock:
            self._history.append(record)
            if len(self._history) > _SCAN_HISTORY_LIMIT:
                del self._history[0]
            return _copy_scan(record)

    def list_history(self, limit: int = _SCAN_HISTORY_LIMIT) -> list[ScanRecord]:
        """Devuelve los últimos escaneos, del más reciente al más antiguo."""

        with self._lock:
            recent = self._history[-limit:] if limit > 0 else []
            return [_copy_scan(record) for record in reversed(recent)]

    def metrics(self) -> Metrics:
        """Calcula el resumen global de eventos, hallazgos y claims."""

        with self._lock:
            findings = [record.finding for record in self._records.values()]
            total_events = len(self._events)
            total_findings = len(self._records)
            stats = summarize_findings(findings)

        return Metrics(
            total_events=total_events,
            total_findings=total_findings,
            claims_verified=stats.claims_verified,
            claims_rejected=stats.claims_rejected,
            by_severity=stats.by_severity,
            by_decision=stats.by_decision,
        )

    def _add(self, events: list[Event], findings: list[Finding]) -> None:
        """Inserta eventos y hallazgos; sintetiza el evento si falta."""

        with self._lock:
            for event in events:
                self._events[event.id] = event

            for finding in findings:
                resolved = self._events.get(finding.event_id)
                if resolved is None:
                    resolved = _synthetic_event(finding)
                    self._events[resolved.id] = resolved
                self._records[finding.id] = FindingRecord(
                    finding=finding,
                    event=resolved,
                    rule=self._rules_by_id.get(finding.rule_id),
                )


def summarize_findings(findings: Iterable[Finding]) -> FindingStats:
    """Calcula conteos de severidad, decisión y claims para un conjunto."""

    by_severity = {severity.value: 0 for severity in Severity}
    by_decision = {decision.value: 0 for decision in Decision}
    claims_verified = 0
    claims_rejected = 0

    for finding in findings:
        by_severity[finding.severity_base.value] += 1
        by_decision[finding.decision.value] += 1

        triage = finding.llm_triage
        if triage is None:
            continue
        for claim in triage.claims:
            if claim.verified:
                claims_verified += 1
            else:
                claims_rejected += 1

    return FindingStats(
        claims_verified=claims_verified,
        claims_rejected=claims_rejected,
        by_severity=by_severity,
        by_decision=by_decision,
    )


def _copy_record(record: FindingRecord) -> FindingRecord:
    """Copia profunda para aislar el estado compartido del almacén."""

    return FindingRecord(
        finding=record.finding.model_copy(deep=True),
        event=record.event.model_copy(deep=True),
        rule=record.rule.model_copy(deep=True) if record.rule is not None else None,
        decision_note=record.decision_note,
    )


def _copy_scan(record: ScanRecord) -> ScanRecord:
    """Copia defensiva de un resumen de escaneo."""

    return ScanRecord(
        id=record.id,
        filename=record.filename,
        timestamp=record.timestamp,
        source=record.source,
        events_count=record.events_count,
        findings_count=record.findings_count,
        claims_verified=record.claims_verified,
        claims_rejected=record.claims_rejected,
        by_severity=dict(record.by_severity),
        by_decision=dict(record.by_decision),
        warning=record.warning,
    )


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser() if value else default


def _load_rules(path: Path) -> list[Rule]:
    try:
        return load_rules(path)
    except RuleCatalogError as exc:
        logger.warning("No se pudo cargar el catálogo de reglas %s: %s", path, exc)
        return []


def _synthetic_event(finding: Finding) -> Event:
    """Evento mínimo cuando el reporte no incluye la línea cruda."""

    return Event(
        id=finding.event_id,
        timestamp=datetime(1970, 1, 1, tzinfo=UTC),
        ip="0.0.0.0",
        method="GET",
        path="",
        query={},
        body=None,
        headers={},
        raw=finding.evidence,
        source="report",
    )


__all__ = [
    "FindingRecord",
    "FindingStats",
    "FindingStore",
    "Metrics",
    "ScanRecord",
    "summarize_findings",
]
