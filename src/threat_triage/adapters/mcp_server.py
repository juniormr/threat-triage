"""Servidor MCP (Model Context Protocol) para Threat Triage.

Expone el motor como un conjunto de herramientas auditables que cualquier
agente compatible con MCP puede invocar. El servidor usa el transporte stdio y
no reimplementa detección, triaje ni verificación: compone los mismos casos de
uso que la CLI y la API.

Arranque local::

    python -m threat_triage.adapters.mcp_server

Variables de entorno opcionales:

- ``THREAT_TRIAGE_MCP_ROOT``: raíz permitida para ``detect_threats``.
- ``THREAT_TRIAGE_RULES_PATH``: catálogo YAML de reglas.
- ``THREAT_TRIAGE_LOG_PATH``: log de eventos cargado por ``search_logs``.
- ``THREAT_TRIAGE_REPORT_PATH``: reporte JSON de hallazgos.
- ``THREAT_TRIAGE_TRIAGE_PATH``: reporte JSON de hallazgos triados.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from threat_triage.adapters.llm.mock import MockProvider
from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.adapters.rules import RuleCatalogError, load_rules
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.application.triage import TriageService
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.models import Claim, Event, Finding, LLMTriage, Rule, Severity
from threat_triage.domain.verifier import ClaimVerifier

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_MAX_SEARCH_LIMIT = 100
_MAX_FILE_BYTES = 5 * 1024 * 1024


@dataclass(slots=True)
class _State:
    """Estado en memoria que comparten las herramientas del servidor MCP."""

    root: Path
    rules: list[Rule]
    events: list[Event]
    findings: dict[str, Finding]
    events_by_id: dict[str, Event] = field(init=False)

    def __post_init__(self) -> None:
        self.events_by_id = {event.id: event for event in self.events}

    def add_event(self, event: Event) -> None:
        """Registra un evento sintético para hallazgos sin log original."""

        self.events.append(event)
        self.events_by_id[event.id] = event

    @property
    def rules_by_id(self) -> dict[str, Rule]:
        """Índice de reglas por identificador."""

        return {rule.id: rule for rule in self.rules}


_state: _State | None = None


def _project_root() -> Path:
    """Devuelve la raíz permitida, configurable por entorno."""

    configured = os.getenv("THREAT_TRIAGE_MCP_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    return _PROJECT_ROOT


def _env_path(name: str, default: Path) -> Path:
    """Resuelve una ruta de configuración con la variable de entorno indicada."""

    value = os.getenv(name)
    return Path(value).expanduser() if value else default


def _load_rules(path: Path) -> list[Rule]:
    """Carga las reglas sin impedir que el servidor arranque si faltan."""

    try:
        return load_rules(path)
    except RuleCatalogError as exc:
        logger.warning("No se pudo cargar el catálogo de reglas %s: %s", path, exc)
        return []


def _load_events(path: Path) -> list[Event]:
    """Carga el log de trabajo del servidor MCP."""

    try:
        return IngestService(NginxParser()).read_logs(path)
    except OSError as exc:
        logger.warning("No se pudo cargar el log %s: %s", path, exc)
        return []


def _load_findings(path: Path) -> list[Finding]:
    """Lee un reporte JSON de hallazgos, tolerando archivos ausentes o inválidos."""

    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as exc:
        logger.warning("No se pudo leer %s: %s", path, exc)
        return []

    try:
        data: Any = json.loads(contents)
    except json.JSONDecodeError as exc:
        logger.warning("JSON inválido en %s: %s", path, exc)
        return []

    if isinstance(data, dict):
        data = data.get("findings", [])

    if not isinstance(data, list):
        logger.warning("El reporte %s no contiene una lista de hallazgos", path)
        return []

    findings: list[Finding] = []
    for item in data:
        try:
            findings.append(Finding.model_validate(item))
        except ValueError as exc:
            logger.warning("Hallazgo inválido en %s: %s", path, exc)
    return findings


def _synthetic_event(finding: Finding) -> Event:
    """Reconstruye un evento mínimo cuando el reporte no incluye el log crudo."""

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


def _load_state() -> _State:
    """Carga reglas, eventos, reportes y hallazgos en un único estado."""

    root = _project_root()
    rules = _load_rules(_env_path("THREAT_TRIAGE_RULES_PATH", root / "rules" / "signatures.yaml"))
    events = _load_events(
        _env_path("THREAT_TRIAGE_LOG_PATH", root / "data" / "synthetic" / "access.log")
    )

    detector = SignatureDetector(rules)
    detected = DetectService(detector).detect(events)

    merged: dict[str, Finding] = {finding.id: finding for finding in detected}
    for finding in _load_findings(_env_path("THREAT_TRIAGE_REPORT_PATH", root / "report.json")):
        merged[finding.id] = finding
    for finding in _load_findings(_env_path("THREAT_TRIAGE_TRIAGE_PATH", root / "triage.json")):
        merged[finding.id] = finding

    state = _State(root=root, rules=rules, events=events, findings=merged)
    for finding in merged.values():
        if finding.event_id not in state.events_by_id:
            state.add_event(_synthetic_event(finding))
    return state


def _get_state() -> _State:
    """Devuelve el estado compartido, cargándolo de forma perezosa."""

    global _state
    if _state is None:
        _state = _load_state()
    return _state


def _reset_state() -> None:
    """Descarta el estado cacheado (útil en pruebas y recargas)."""

    global _state
    _state = None


def _dump(payload: object) -> str:
    """Serializa una respuesta de herramienta como JSON legible."""

    return json.dumps(payload, indent=2, ensure_ascii=False)


def _error(tool: str, message: str) -> str:
    """Devuelve un error estructurado sin romper el transporte MCP."""

    return _dump({"ok": False, "tool": tool, "error": message})


def _event_payload(event: Event) -> dict[str, object]:
    """Serializa un evento para las respuestas de las herramientas."""

    return {
        "id": event.id,
        "timestamp": event.timestamp.isoformat(),
        "ip": event.ip,
        "method": event.method,
        "path": event.path,
        "query": event.query,
        "body": event.body,
        "headers": event.headers,
        "raw": event.raw,
        "source": event.source,
    }


def _finding_payload(finding: Finding, rules_by_id: dict[str, Rule]) -> dict[str, Any]:
    """Serializa un hallazgo y añade el nombre legible de su regla."""

    payload = finding.model_dump(mode="json")
    rule = rules_by_id.get(finding.rule_id)
    payload["rule_name"] = rule.name if rule is not None else finding.rule_id
    payload["category"] = rule.category.value if rule is not None else "unknown"
    return payload


def _event_haystack(event: Event) -> str:
    """Construye el texto completo sobre el que busca ``search_logs``."""

    query = event.query if isinstance(event.query, str) else json.dumps(event.query)
    headers = json.dumps(event.headers, ensure_ascii=False)
    return " ".join(
        part
        for part in (
            event.id,
            event.ip,
            event.method,
            event.path,
            query,
            event.body or "",
            headers,
            event.raw,
        )
        if part
    )


def _resolve_log_path(log_path: str) -> Path:
    """Resuelve ``log_path`` y lo confina a la raíz configurada.

    El servidor MCP puede recibir rutas de un agente; permitir cualquier ruta
    convertiría la herramienta en un lector arbitrario de archivos. Por
    defecto solo se aceptan archivos dentro del proyecto.
    """

    root = _project_root()
    candidate = Path(log_path).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()

    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"La ruta debe estar dentro de {root}; recibida: {log_path}") from exc

    if not resolved.is_file():
        raise FileNotFoundError(f"No existe el archivo de logs: {resolved}")

    if resolved.stat().st_size > _MAX_FILE_BYTES:
        raise ValueError(
            f"El archivo supera el límite de {_MAX_FILE_BYTES // (1024 * 1024)} MB: {resolved}"
        )

    return resolved


server = MCPServer(
    name="threat-triage",
    title="Threat Triage",
    version="0.1.0",
    instructions=(
        "Motor de triaje de amenazas verificable. Las herramientas son de solo "
        "lectura salvo triage_finding, que añade un triaje del proveedor mock "
        "en memoria. Toda severidad propuesta por el LLM debe contrastarse con "
        "verify_claim antes de confiar en ella."
    ),
)


@server.tool()
def search_logs(query: str, limit: int = 10) -> str:
    """Busca una cadena en los eventos de log cargados.

    Args:
        query: Texto a buscar, sin distinguir mayúsculas y minúsculas. Una
            cadena vacía devuelve los primeros eventos.
        limit: Número máximo de resultados (1-100).

    Returns:
        JSON con los eventos coincidentes, truncados a ``limit``.
    """

    safe_limit = max(1, min(limit, _MAX_SEARCH_LIMIT))
    needle = query.strip().casefold()
    state = _get_state()

    results: list[dict[str, object]] = []
    for event in state.events:
        if needle and needle not in _event_haystack(event).casefold():
            continue
        results.append(_event_payload(event))
        if len(results) >= safe_limit:
            break

    return _dump(
        {
            "ok": True,
            "query": query,
            "limit": safe_limit,
            "count": len(results),
            "results": results,
        }
    )


@server.tool()
def detect_threats(log_path: str) -> str:
    """Ejecuta el detector determinista sobre un archivo de logs.

    Args:
        log_path: Ruta al log nginx, relativa a la raíz o absoluta dentro de
            ella.

    Returns:
        JSON con el número de eventos procesados y los hallazgos detectados.
    """

    state = _get_state()
    try:
        path = _resolve_log_path(log_path)
        events = IngestService(NginxParser()).read_logs(path)
    except (OSError, ValueError) as exc:
        return _error("detect_threats", str(exc))

    detector = SignatureDetector(state.rules)
    findings = DetectService(detector).detect(events)
    rules_by_id = state.rules_by_id

    return _dump(
        {
            "ok": True,
            "log_path": str(path),
            "events_processed": len(events),
            "findings_detected": len(findings),
            "findings": [_finding_payload(finding, rules_by_id) for finding in findings],
        }
    )


@server.tool()
def triage_finding(finding_id: str) -> str:
    """Ejecuta el triaje LLM (mock) y la verificación de un hallazgo.

    Args:
        finding_id: Identificador del hallazgo, por ejemplo
            ``nginx-000016:SQLI-001``.

    Returns:
        JSON con la decisión, los claims verificados y el hallazgo enriquecido.
    """

    state = _get_state()
    finding = state.findings.get(finding_id)
    if finding is None:
        return _error(
            "triage_finding",
            f"Hallazgo desconocido: {finding_id}. Usa detect_threats para generarlo.",
        )

    event = state.events_by_id.get(finding.event_id)
    if event is None:
        event = _synthetic_event(finding)
        state.add_event(event)

    provider = MockProvider.demo()
    service = TriageService(provider=provider, verifier=ClaimVerifier())
    _, claims, decision = service.triage(finding, event, provider)
    state.findings[finding_id] = finding

    verified = sum(1 for claim in claims if claim.verified)
    rules_by_id = state.rules_by_id

    return _dump(
        {
            "ok": True,
            "finding_id": finding.id,
            "decision": decision.value,
            "claims_verified": verified,
            "claims_rejected": len(claims) - verified,
            "claims": [claim.model_dump(mode="json") for claim in claims],
            "finding": _finding_payload(finding, rules_by_id),
        }
    )


@server.tool()
def verify_claim(event_id: str, quote: str) -> str:
    """Verifica si una cita es una subcadena literal de un evento.

    Args:
        event_id: Identificador del evento contra el que se comprueba la cita.
        quote: Texto que se quiere verificar.

    Returns:
        JSON con ``verified`` y la razón determinista de la verificación.
    """

    state = _get_state()
    event = state.events_by_id.get(event_id)
    if event is None:
        return _error("verify_claim", f"Evento desconocido: {event_id}")

    triage = LLMTriage(
        severity=Severity.LOW,
        rationale="Verificación directa de una cita solicitada por un cliente MCP.",
        claims=[Claim(id=f"mcp-verify:{event_id}", event_id=event_id, quote=quote)],
    )
    claim = ClaimVerifier().verify(triage, event)[0]

    return _dump(
        {
            "ok": True,
            "event_id": event_id,
            "quote": claim.quote,
            "verified": claim.verified,
            "reason": claim.reason,
        }
    )


@server.tool()
def list_rules() -> str:
    """Devuelve el catálogo de reglas cargado por el motor."""

    state = _get_state()
    return _dump(
        {
            "ok": True,
            "count": len(state.rules),
            "rules": [rule.model_dump(mode="json") for rule in state.rules],
        }
    )


def main() -> None:
    """Punto de entrada del servidor MCP por stdio."""

    server.run("stdio")


if __name__ == "__main__":
    main()
