"""Almacén en memoria para el MVP de la API.

La Fase 4 no usa SQLite todavía. El almacén carga ``report.json`` y
``triage.json`` si existen, cruza los hallazgos con los eventos del log
sintético y mantiene las decisiones humanas en memoria. Reemplazar esta pieza
por el adaptador SQLite no debe cambiar el contrato de la API.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.adapters.rules import RuleCatalogError, load_rules
from threat_triage.application.ingest import IngestService
from threat_triage.domain.models import Decision, Event, Finding, Rule, Severity

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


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
    """Estado en memoria de eventos, hallazgos y decisiones humanas.

    Las lecturas devuelven copias para que la capa HTTP no altere el estado
    compartido. Las escrituras se serializan con un lock reentrante.
    """

    def __init__(self, rules: list[Rule]) -> None:
        self._lock = threading.RLock()
        self._rules = list(rules)
        self._rules_by_id = {rule.id: rule for rule in rules}
        self._events: dict[str, Event] = {}
        self._records: dict[str, FindingRecord] = {}

    @classmethod
    def from_defaults(cls) -> FindingStore:
        """Carga reglas, eventos, reporte y triaje desde las rutas por defecto.

        Las rutas pueden sobrescribirse con ``THREAT_TRIAGE_RULES_PATH``,
        ``THREAT_TRIAGE_LOG_PATH``, ``THREAT_TRIAGE_REPORT_PATH`` y
        ``THREAT_TRIAGE_TRIAGE_PATH``.
        """

        root = _PROJECT_ROOT
        rules = _load_rules(
            _env_path("THREAT_TRIAGE_RULES_PATH", root / "rules" / "signatures.yaml")
        )
        events = _load_events(
            _env_path("THREAT_TRIAGE_LOG_PATH", root / "data" / "synthetic" / "access.log")
        )
        report = _load_findings(
            _env_path("THREAT_TRIAGE_REPORT_PATH", root / "report.json")
        )
        triage = _load_findings(
            _env_path("THREAT_TRIAGE_TRIAGE_PATH", root / "triage.json")
        )

        merged: dict[str, Finding] = {finding.id: finding for finding in report}
        for finding in triage:
            merged[finding.id] = finding

        return cls.from_parts(rules, events, list(merged.values()))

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


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser() if value else default


def _load_rules(path: Path) -> list[Rule]:
    try:
        return load_rules(path)
    except RuleCatalogError as exc:
        logger.warning("No se pudo cargar el catálogo de reglas %s: %s", path, exc)
        return []


def _load_events(path: Path) -> list[Event]:
    try:
        return IngestService(NginxParser()).read_logs(path)
    except OSError as exc:
        logger.warning("No se pudo cargar el log %s: %s", path, exc)
        return []


def _load_findings(path: Path) -> list[Finding]:
    data = _read_json(path)
    if data is None:
        return []

    if isinstance(data, dict):
        data = data.get("findings")

    if not isinstance(data, list):
        logger.warning("El reporte %s no contiene una lista de hallazgos", path)
        return []

    findings: list[Finding] = []
    for item in data:
        try:
            findings.append(Finding.model_validate(item))
        except ValidationError as exc:
            logger.warning("Hallazgo inválido en %s: %s", path, exc)
    return findings


def _read_json(path: Path) -> Any:
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        logger.warning("No se pudo leer %s: %s", path, exc)
        return None

    try:
        return json.loads(contents)
    except json.JSONDecodeError as exc:
        logger.warning("JSON inválido en %s: %s", path, exc)
        return None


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
    "summarize_findings",
]
