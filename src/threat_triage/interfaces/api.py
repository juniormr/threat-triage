"""API HTTP con FastAPI.

La capa HTTP consume el estado en memoria de ``FindingStore``. No reimplementa
detección, verificación ni políticas: compone los casos de uso existentes y
serializa sus resultados para el dashboard.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from threat_triage.adapters.llm.base import LLMProviderError
from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.application.triage import TriageService
from threat_triage.config import get_settings
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.models import (
    Decision,
    Event,
    Finding,
    LLMTriage,
    Rule,
    Severity,
)
from threat_triage.domain.verifier import ClaimVerifier
from threat_triage.interfaces.factories import build_llm_provider, build_matcher
from threat_triage.interfaces.store import (
    FindingRecord,
    FindingStore,
    Metrics,
    summarize_findings,
)

_MAX_UPLOAD_BYTES = 5 * 1024 * 1024

app = FastAPI(
    title="Threat Triage API",
    version="0.2.0",
    description=(
        "API del motor de triaje de amenazas verificable: hallazgos, claims, "
        "métricas y decisiones humanas."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_STORE = FindingStore.from_defaults()


def get_store() -> FindingStore:
    """Dependencia inyectable del almacén, sobrescribible en pruebas."""

    return _STORE


class FindingSummary(BaseModel):
    """Fila de la tabla de hallazgos, enriquecida con datos del evento."""

    id: str
    event_id: str
    rule_id: str
    rule_name: str
    category: str
    matcher: str
    evidence: str
    severity_base: Severity
    severity_llm: Severity | None
    decision: Decision
    claims_verified: int
    claims_rejected: int
    event_ip: str
    event_method: str
    event_path: str
    event_timestamp: datetime

    @classmethod
    def from_record(cls, record: FindingRecord) -> FindingSummary:
        finding = record.finding
        triage = finding.llm_triage
        verified, rejected = _claim_counts(finding)
        rule = record.rule

        return cls(
            id=finding.id,
            event_id=finding.event_id,
            rule_id=finding.rule_id,
            rule_name=rule.name if rule is not None else finding.rule_id,
            category=rule.category.value if rule is not None else "unknown",
            matcher=finding.matcher,
            evidence=finding.evidence,
            severity_base=finding.severity_base,
            severity_llm=triage.severity if triage is not None else None,
            decision=finding.decision,
            claims_verified=verified,
            claims_rejected=rejected,
            event_ip=record.event.ip,
            event_method=record.event.method,
            event_path=record.event.path,
            event_timestamp=record.event.timestamp,
        )


class FindingDetail(FindingSummary):
    """Detalle completo: evento crudo, regla, triaje y claims verificados."""

    event: Event
    rule: Rule | None
    llm_triage: LLMTriage | None
    decision_note: str

    @classmethod
    def from_record(cls, record: FindingRecord) -> FindingDetail:
        data = FindingSummary.from_record(record).model_dump()
        data.update(
            {
                "event": record.event,
                "rule": record.rule,
                "llm_triage": record.finding.llm_triage,
                "decision_note": record.decision_note,
            }
        )
        return cls.model_validate(data)


class DecisionRequest(BaseModel):
    """Acción humana permitida sobre un hallazgo."""

    action: Literal["escalated", "dismissed", "false_positive"]
    note: str = Field(default="", max_length=2000)


class MetricsSummary(BaseModel):
    """Conteos agregados que alimentan las tarjetas del dashboard."""

    total_events: int
    total_findings: int
    claims_verified: int
    claims_rejected: int
    by_severity: dict[str, int]
    by_decision: dict[str, int]

    @classmethod
    def from_metrics(cls, metrics: Metrics) -> MetricsSummary:
        return cls(
            total_events=metrics.total_events,
            total_findings=metrics.total_findings,
            claims_verified=metrics.claims_verified,
            claims_rejected=metrics.claims_rejected,
            by_severity=metrics.by_severity,
            by_decision=metrics.by_decision,
        )


class ScanSummary(BaseModel):
    """Resultado agregado de un escaneo subido por la API."""

    filename: str
    source: str
    events_processed: int
    findings_detected: int
    claims_verified: int
    claims_rejected: int
    by_severity: dict[str, int]
    by_decision: dict[str, int]


class PublicConfig(BaseModel):
    """Configuración pública del motor, sin secretos."""

    provider: str
    model: str
    base_url: str


findings_router = APIRouter(prefix="/api/findings", tags=["findings"])
rules_router = APIRouter(prefix="/api/rules", tags=["rules"])
metrics_router = APIRouter(prefix="/api/metrics", tags=["metrics"])
scan_router = APIRouter(prefix="/api/scan", tags=["scan"])
config_router = APIRouter(prefix="/api/config", tags=["config"])


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Comprueba que el proceso HTTP está vivo."""

    return {"status": "ok"}


@findings_router.get("", response_model=list[FindingSummary])
def list_findings(
    store: Annotated[FindingStore, Depends(get_store)],
    severity: Annotated[Severity | None, Query(description="Filtra por severidad base.")] = None,
    decision: Annotated[Decision | None, Query(description="Filtra por decisión.")] = None,
) -> list[FindingSummary]:
    """Lista los hallazgos combinando detección y triaje."""

    records = store.list_findings(severity=severity, decision=decision)
    return [FindingSummary.from_record(record) for record in records]


@findings_router.get("/{finding_id}", response_model=FindingDetail)
def get_finding(
    finding_id: str,
    store: Annotated[FindingStore, Depends(get_store)],
) -> FindingDetail:
    """Devuelve el detalle auditable de un hallazgo."""

    record = store.get(finding_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Hallazgo no encontrado.")
    return FindingDetail.from_record(record)


@findings_router.post("/{finding_id}/decision", response_model=FindingDetail)
def update_decision(
    finding_id: str,
    request: DecisionRequest,
    store: Annotated[FindingStore, Depends(get_store)],
) -> FindingDetail:
    """Registra una decisión humana sobre un hallazgo."""

    record = store.update_decision(
        finding_id,
        Decision(request.action),
        request.note.strip(),
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Hallazgo no encontrado.")
    return FindingDetail.from_record(record)


@metrics_router.get("/summary", response_model=MetricsSummary)
def get_metrics(
    store: Annotated[FindingStore, Depends(get_store)],
) -> MetricsSummary:
    """Devuelve el resumen de eventos, hallazgos, severidades y claims."""

    return MetricsSummary.from_metrics(store.metrics())


@rules_router.get("", response_model=list[Rule])
def list_rules(
    store: Annotated[FindingStore, Depends(get_store)],
) -> list[Rule]:
    """Lista el catálogo de reglas cargado por el motor."""

    return store.rules


@config_router.get("", response_model=PublicConfig)
def get_public_config() -> PublicConfig:
    """Expone la configuración no sensible del proveedor activo."""

    settings = get_settings()
    return PublicConfig(
        provider=settings.llm_provider.value,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )


@scan_router.post("", response_model=ScanSummary)
async def start_scan(
    store: Annotated[FindingStore, Depends(get_store)],
    file: Annotated[UploadFile, File(description="Log nginx en formato combinado.")],
    provider: Annotated[str, Form(description="Proveedor de triaje.")] = "mock",
    matcher: Annotated[str, Form(description="Algoritmo de búsqueda.")] = "aho_corasick",
) -> ScanSummary:
    """Ejecuta ingesta, detección y triaje sobre un log subido."""

    raw_bytes = await file.read(_MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > _MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="El archivo supera el límite de 5 MB.")
    if not raw_bytes.strip():
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    filename = file.filename or "upload.log"
    source = _source_for_filename(filename)
    raw = raw_bytes.decode("utf-8", errors="replace")
    events = IngestService(NginxParser()).ingest(raw.splitlines(), source)
    if not events:
        raise HTTPException(
            status_code=400,
            detail="No se pudo parsear ningún evento nginx válido.",
        )

    try:
        detector = SignatureDetector(store.rules, matcher=build_matcher(matcher))
        findings = DetectService(detector).detect(events)
        llm = build_llm_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    events_by_id = {event.id: event for event in events}
    service = TriageService(provider=llm, verifier=ClaimVerifier())
    try:
        for finding in findings:
            service.triage(finding, events_by_id[finding.event_id], llm)
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    store.replace_source(source, events, findings)
    stats = summarize_findings(findings)

    return ScanSummary(
        filename=filename,
        source=source,
        events_processed=len(events),
        findings_detected=len(findings),
        claims_verified=stats.claims_verified,
        claims_rejected=stats.claims_rejected,
        by_severity=stats.by_severity,
        by_decision=stats.by_decision,
    )


def _claim_counts(finding: Finding) -> tuple[int, int]:
    """Devuelve ``(verificados, rechazados)`` para un hallazgo."""

    triage = finding.llm_triage
    if triage is None:
        return 0, 0
    verified = sum(1 for claim in triage.claims if claim.verified)
    return verified, len(triage.claims) - verified


def _source_for_filename(filename: str) -> str:
    """Genera una fuente estable y segura a partir del nombre del archivo."""

    stem = Path(filename).stem.lower()
    safe = re.sub(r"[^a-z0-9_-]+", "-", stem).strip("-") or "upload"
    return f"upload-{safe[:48]}"


app.include_router(findings_router)
app.include_router(rules_router)
app.include_router(metrics_router)
app.include_router(scan_router)
app.include_router(config_router)
