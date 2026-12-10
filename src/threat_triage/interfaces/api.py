"""API HTTP con FastAPI.

La capa HTTP consume el estado en memoria de ``FindingStore``. No reimplementa
detección, verificación ni políticas: compone los casos de uso existentes y
serializa sus resultados para el dashboard.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from threat_triage.adapters.llm.base import LLMProviderError
from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.application.triage import TriageService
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
from threat_triage.interfaces.runtime_config import (
    LLMRuntimeConfig,
    get_runtime_config,
)
from threat_triage.interfaces.store import (
    FindingRecord,
    FindingStore,
    Metrics,
    ScanRecord,
    summarize_findings,
)

_MAX_UPLOAD_BYTES = 5 * 1024 * 1024
_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
_OPENROUTER_MODELS_URL = f"{_OPENROUTER_BASE_URL}/models"
_MODELS_TIMEOUT_SECONDS = 10.0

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
    allow_origins=["*"],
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
    # Advertencia no bloqueante, por ejemplo si el triaje con IA falló.
    warning: str | None = None


class PublicConfig(BaseModel):
    """Configuración pública del motor, con la API Key enmascarada."""

    provider: str
    model: str
    base_url: str
    api_key: str
    has_api_key: bool

    @classmethod
    def from_runtime(cls, config: LLMRuntimeConfig) -> PublicConfig:
        return cls(
            provider=config.provider,
            model=config.model,
            base_url=config.base_url,
            api_key=config.masked_api_key,
            has_api_key=config.has_api_key,
        )


class ConfigUpdateRequest(BaseModel):
    """Cambios de configuración enviados desde la pantalla de Ajustes.

    Los campos usan el prefijo ``llm_`` para reflejar las variables de
    entorno. Los campos omitidos conservan su valor actual.
    """

    llm_provider: Literal["openai_compat", "ollama", "mock"] | None = None
    llm_base_url: str | None = Field(default=None, max_length=500)
    llm_api_key: str | None = Field(default=None, max_length=500)
    llm_model: str | None = Field(default=None, max_length=200)


class DataResetSummary(BaseModel):
    """Conteos eliminados por un reset manual del estado en memoria."""

    cleared_events: int
    cleared_findings: int


class LLMModelOption(BaseModel):
    """Modelo seleccionable desde la pantalla de Ajustes."""

    id: str
    name: str


class ScanHistoryItem(BaseModel):
    """Resumen de un escaneo para el historial del menú lateral."""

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

    @classmethod
    def from_record(cls, record: ScanRecord) -> ScanHistoryItem:
        return cls(
            id=record.id,
            filename=record.filename,
            timestamp=record.timestamp,
            source=record.source,
            events_count=record.events_count,
            findings_count=record.findings_count,
            claims_verified=record.claims_verified,
            claims_rejected=record.claims_rejected,
            by_severity=record.by_severity,
            by_decision=record.by_decision,
            warning=record.warning,
        )


findings_router = APIRouter(prefix="/api/findings", tags=["findings"])
rules_router = APIRouter(prefix="/api/rules", tags=["rules"])
metrics_router = APIRouter(prefix="/api/metrics", tags=["metrics"])
scan_router = APIRouter(prefix="/api/scan", tags=["scan"])
history_router = APIRouter(prefix="/api/history", tags=["history"])
config_router = APIRouter(prefix="/api/config", tags=["config"])
data_router = APIRouter(prefix="/api/data", tags=["data"])
models_router = APIRouter(prefix="/api/models", tags=["models"])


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


@findings_router.post("/{finding_id}/triage", response_model=FindingDetail)
def retry_finding_triage(
    finding_id: str,
    store: Annotated[FindingStore, Depends(get_store)],
) -> FindingDetail:
    """Reintenta el triaje con IA de un hallazgo con la configuración actual.

    Usa el proveedor configurado en memoria (OpenRouter, Ollama o mock) y
    persiste la propuesta verificada. El endpoint es síncrono a propósito: el
    cliente del LLM es bloqueante y FastAPI lo ejecuta en el *threadpool*, igual
    que el escaneo, para no congelar el bucle de eventos.
    """

    record = store.get(finding_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Hallazgo no encontrado.")

    runtime_config = get_runtime_config().snapshot()
    try:
        llm = build_llm_provider(
            runtime_config.provider,
            runtime_config.model,
            base_url=runtime_config.base_url,
            api_key=runtime_config.api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = TriageService(provider=llm, verifier=ClaimVerifier())
    try:
        proposed, claims, decision = service.triage(record.finding, record.event, llm)
    except LLMProviderError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    updated = store.update_triage(
        finding_id,
        proposed.model_copy(update={"claims": claims}),
        decision,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Hallazgo no encontrado.")
    return FindingDetail.from_record(updated)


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
    """Expone la configuración efectiva con la API Key enmascarada."""

    return PublicConfig.from_runtime(get_runtime_config().snapshot())


@data_router.delete("", response_model=DataResetSummary)
def reset_data(
    store: Annotated[FindingStore, Depends(get_store)],
) -> DataResetSummary:
    """Elimina eventos y hallazgos en memoria para reiniciar el dashboard."""

    cleared_events, cleared_findings = store.clear()
    return DataResetSummary(
        cleared_events=cleared_events,
        cleared_findings=cleared_findings,
    )


@history_router.get("", response_model=list[ScanHistoryItem])
def list_scan_history(
    store: Annotated[FindingStore, Depends(get_store)],
) -> list[ScanHistoryItem]:
    """Devuelve los últimos diez escaneos, del más reciente al más antiguo."""

    return [ScanHistoryItem.from_record(record) for record in store.list_history()]


@config_router.put("", response_model=PublicConfig)
def update_public_config(request: ConfigUpdateRequest) -> PublicConfig:
    """Actualiza el proveedor LLM en memoria sin reiniciar el proceso."""

    snapshot = get_runtime_config().update(
        provider=request.llm_provider,
        base_url=(
            request.llm_base_url.strip()
            if request.llm_base_url is not None
            else None
        ),
        api_key=(
            request.llm_api_key.strip()
            if request.llm_api_key is not None
            else None
        ),
        model=(
            request.llm_model.strip() if request.llm_model is not None else None
        ),
    )
    return PublicConfig.from_runtime(snapshot)


@app.get("/v1/models", include_in_schema=False)
def legacy_models_redirect() -> RedirectResponse:
    """Redirige clientes antiguos que aún llaman a ``/v1/models``.

    El frontend usa ``/api/models``. Este alias evita un 404 mientras se
    refresca un bundle en caché o un proceso uvicorn anterior.
    """

    return RedirectResponse(url="/api/models", status_code=307)


@models_router.get("", response_model=list[LLMModelOption])
def list_models() -> list[LLMModelOption]:
    """Lista los modelos gratuitos publicados por OpenRouter.

    El catálogo se consulta en vivo para que la pantalla de Ajustes no dependa
    de un identificador fijo que puede retirarse. Cualquier fallo de red o de
    formato se traduce en una lista vacía: el frontend ofrece entonces la
    entrada manual como alternativa.
    """

    return _fetch_openrouter_free_models()


def _fetch_openrouter_free_models() -> list[LLMModelOption]:
    """Consulta OpenRouter y filtra los modelos sin coste de prompt/completion."""

    try:
        response = httpx.get(_OPENROUTER_MODELS_URL, timeout=_MODELS_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload: Any = response.json()
    except (httpx.HTTPError, ValueError):
        return []

    if not isinstance(payload, dict):
        return []

    entries = payload.get("data")
    if not isinstance(entries, list):
        return []

    models: list[LLMModelOption] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        pricing = entry.get("pricing")
        if not isinstance(pricing, dict):
            continue
        if pricing.get("prompt") != "0" or pricing.get("completion") != "0":
            continue
        model_id = entry.get("id")
        if not isinstance(model_id, str) or not model_id.strip():
            continue
        name = entry.get("name")
        display_name = name.strip() if isinstance(name, str) and name.strip() else model_id
        models.append(LLMModelOption(id=model_id, name=display_name))

    models.sort(key=lambda option: option.name.casefold())
    return models


@scan_router.post("", response_model=ScanSummary)
def start_scan(
    store: Annotated[FindingStore, Depends(get_store)],
    file: Annotated[UploadFile, File(description="Log nginx en formato combinado.")],
    provider: Annotated[
        str | None,
        Form(description="Proveedor de triaje; si se omite, usa la configuración actual."),
    ] = None,
    matcher: Annotated[str, Form(description="Algoritmo de búsqueda.")] = "aho_corasick",
) -> ScanSummary:
    """Ejecuta ingesta, detección y triaje sobre un log subido.

    El endpoint es síncrono a propósito: el cliente de OpenAI es bloqueante y
    FastAPI lo ejecuta en un hilo del *threadpool*, de modo que una llamada
    lenta al LLM no congela el bucle de eventos ni el resto de la API.
    """

    raw_bytes = file.file.read(_MAX_UPLOAD_BYTES + 1)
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

    runtime_config = get_runtime_config().snapshot()
    resolved_provider = provider or runtime_config.provider

    try:
        detector = SignatureDetector(store.rules, matcher=build_matcher(matcher))
        findings = DetectService(detector).detect(events)
        llm = build_llm_provider(
            resolved_provider,
            runtime_config.model,
            base_url=runtime_config.base_url,
            api_key=runtime_config.api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    events_by_id = {event.id: event for event in events}
    service = TriageService(provider=llm, verifier=ClaimVerifier())
    warning: str | None = None
    try:
        for finding in findings:
            service.triage(finding, events_by_id[finding.event_id], llm)
    except LLMProviderError:
        # Un fallo del LLM no debe descartar la detección determinista ni
        # devolver un 5xx: los hallazgos se guardan con su severidad base y el
        # frontend recibe una advertencia clara.
        warning = (
            "Detección determinista completada. "
            "El triaje con IA falló o excedió el tiempo de espera."
        )

    store.replace_source(source, events, findings)
    stats = summarize_findings(findings)
    store.record_scan(
        filename=filename,
        source=source,
        events=events,
        findings=findings,
        warning=warning,
    )

    return ScanSummary(
        filename=filename,
        source=source,
        events_processed=len(events),
        findings_detected=len(findings),
        claims_verified=stats.claims_verified,
        claims_rejected=stats.claims_rejected,
        by_severity=stats.by_severity,
        by_decision=stats.by_decision,
        warning=warning,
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
app.include_router(history_router)
app.include_router(config_router)
app.include_router(data_router)
app.include_router(models_router)
