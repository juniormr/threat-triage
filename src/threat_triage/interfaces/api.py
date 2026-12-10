"""API HTTP con FastAPI.

Expone la superficie mínima del producto. Todos los endpoints son stubs que
devuelven ``{"status": "not_implemented"}``; se implementarán en la Fase 4.
"""

from __future__ import annotations

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Threat Triage API",
    version="0.1.0",
    description=(
        "API del motor de triaje de amenazas verificable. Estado actual: esqueleto (Fase 1)."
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


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Comprueba que el proceso HTTP está vivo.

    Es un endpoint de infraestructura usado por Docker Compose; no ejecuta
    lógica de negocio ni toca la base de datos.

    Returns:
        Estado ``ok`` si el proceso responde.
    """

    return {"status": "ok"}


findings_router = APIRouter(prefix="/findings", tags=["findings"])
rules_router = APIRouter(prefix="/rules", tags=["rules"])
triage_router = APIRouter(prefix="/triage", tags=["triage"])
metrics_router = APIRouter(prefix="/metrics", tags=["metrics"])
config_router = APIRouter(prefix="/config", tags=["config"])
scan_router = APIRouter(prefix="/scan", tags=["scan"])


@findings_router.get("")
def list_findings() -> dict[str, str]:
    """Lista los hallazgos almacenados.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@findings_router.get("/{finding_id}")
def get_finding(finding_id: str) -> dict[str, str]:
    """Obtiene el detalle de un hallazgo.

    Args:
        finding_id: Identificador del hallazgo.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@rules_router.get("")
def list_rules() -> dict[str, str]:
    """Lista las reglas activas del catálogo.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@triage_router.post("")
def run_triage() -> dict[str, str]:
    """Ejecuta el triaje asistido por LLM y su verificación.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@metrics_router.get("")
def get_metrics() -> dict[str, str]:
    """Devuelve métricas agregadas del motor.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@config_router.get("")
def get_config() -> dict[str, str]:
    """Expone la configuración pública (sin secretos).

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


@scan_router.post("")
def start_scan() -> dict[str, str]:
    """Inicia un escaneo de logs bajo demanda.

    Returns:
        Stub con estado ``not_implemented`` hasta la Fase 4.
    """

    return {"status": "not_implemented"}


app.include_router(findings_router)
app.include_router(rules_router)
app.include_router(triage_router)
app.include_router(metrics_router)
app.include_router(config_router)
app.include_router(scan_router)
