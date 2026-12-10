"""Modelos de dominio de Threat Triage.

Todos los modelos usan Pydantic v2 exclusivamente como capa de validación
estructural. Las reglas de negocio (verificación de claims, políticas de
decisión, scoring) viven en módulos separados para mantenerlos testeables y
auditables.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MatcherName = Literal["kmp", "rabin_karp", "aho_corasick"]
"""Identificador del algoritmo de búsqueda de patrones utilizado."""


class Severity(StrEnum):
    """Severidad normalizada de una regla, un hallazgo o un triaje."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Decision(StrEnum):
    """Resultado determinista del motor de políticas para un hallazgo."""

    PENDING = "pending"
    ESCALATED = "escalated"
    DISMISSED = "dismissed"
    FALSE_POSITIVE = "false_positive"


class RuleCategory(StrEnum):
    """Familias de detección soportadas por el catálogo de reglas."""

    SQLI = "sqli"
    XSS = "xss"
    TRAVERSAL = "traversal"
    SCANNER = "scanner"
    BRUTEFORCE = "bruteforce"


class Claim(BaseModel):
    """Afirmación textual extraída de un triaje de LLM y su verificación.

    Un claim representa una cita concreta del log que el modelo usa para
    justificar su severidad. El verificador determinista comprueba que la
    cita exista literalmente en el evento referenciado.
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Identificador único del claim.")
    event_id: str = Field(description="Identificador del evento al que se refiere la cita.")
    quote: str = Field(description="Fragmento textual que el LLM afirma haber observado.")
    verified: bool = Field(
        default=False,
        description="Indica si la cita fue comprobada como subcadena literal del evento.",
    )
    reason: str = Field(
        default="",
        description="Explicación legible de por qué el claim fue verificado o rechazado.",
    )


class LLMTriage(BaseModel):
    """Salida estructurada que un proveedor de LLM devuelve para un hallazgo.

    El modelo propone una severidad, una justificación y una lista de claims
    verificables. Ninguna de estas salidas se considera confiable por sí misma:
    la decisión final la toma el verificador y la política determinista.
    """

    model_config = ConfigDict(extra="forbid")

    severity: Severity = Field(description="Severidad propuesta por el LLM.")
    rationale: str = Field(
        description="Razonamiento en lenguaje natural que sustenta la severidad."
    )
    claims: list[Claim] = Field(
        default_factory=list,
        description="Citas del evento que el LLM presenta como evidencia verificable.",
    )


class Event(BaseModel):
    """Evento normalizado proveniente de un log (por ejemplo, nginx).

    Es la unidad de entrada del motor. Los adaptadores de parsing son
    responsables de transformar el formato original en esta estructura.
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Identificador único del evento.")
    timestamp: datetime = Field(description="Marca temporal del evento en UTC.")
    ip: str = Field(description="Dirección IP de origen de la petición.")
    method: str = Field(default="GET", description="Método HTTP observado.")
    path: str = Field(description="Ruta de la petición sin query string.")
    query: dict[str, str] | str = Field(
        default_factory=dict,
        description=(
            "Parámetros de query string ya decodificados o la query cruda "
            "cuando el parser aún no la ha descompuesto."
        ),
    )
    body: str | None = Field(default="", description="Cuerpo de la petición, si existe.")
    headers: dict[str, str] = Field(
        default_factory=dict,
        description="Cabeceras HTTP normalizadas a minúsculas.",
    )
    raw: str = Field(description="Línea original completa tal como llegó al ingestor.")
    source: str = Field(default="unknown", description="Origen del evento (nginx, app, test...).")


class Rule(BaseModel):
    """Regla de detección declarativa cargada desde `rules/signatures.yaml`."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Identificador único de la regla.")
    name: str = Field(description="Nombre legible de la regla.")
    category: RuleCategory = Field(description="Familia de amenaza a la que pertenece la regla.")
    severity: Severity = Field(description="Severidad base asignada por la regla.")
    patterns: list[str] = Field(description="Patrones literales que activan la regla.")
    enabled: bool = Field(default=True, description="Permite desactivar la regla sin borrarla.")
    description: str = Field(description="Explicación de qué detecta la regla y por qué importa.")


class Finding(BaseModel):
    """Hallazgo producido al aplicar una regla sobre un evento.

    Incluye la evidencia textual, el matcher utilizado, la severidad base y,
    opcionalmente, el triaje del LLM y la decisión final.
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Identificador único del hallazgo.")
    event_id: str = Field(description="Evento sobre el que se detectó el patrón.")
    rule_id: str = Field(description="Regla que produjo el hallazgo.")
    matcher: MatcherName = Field(description="Algoritmo usado: KMP, Rabin-Karp o Aho-Corasick.")
    evidence: str = Field(description="Fragmento del evento que evidencia la coincidencia.")
    severity_base: Severity = Field(description="Severidad declarada por la regla.")
    llm_triage: LLMTriage | None = Field(
        default=None,
        description="Triaje opcional del LLM; nunca es la decisión final.",
    )
    decision: Decision = Field(
        default=Decision.PENDING,
        description="Decisión determinista actual del motor de políticas.",
    )


__all__ = [
    "Claim",
    "Decision",
    "Event",
    "Finding",
    "LLMTriage",
    "MatcherName",
    "Rule",
    "RuleCategory",
    "Severity",
]
