"""Políticas deterministas de decisión.

Las políticas convierten severidad propuesta y evidencia verificada en una
decisión auditable. No dependen del proveedor de LLM ni de aleatoriedad: son
funciones puras y cubiertas por pruebas unitarias.
"""

from __future__ import annotations

from threat_triage.domain.models import Claim, Decision, LLMTriage, Severity

_SEVERITY_RANK: dict[Severity, int] = {
    Severity.LOW: 0,
    Severity.MEDIUM: 1,
    Severity.HIGH: 2,
    Severity.CRITICAL: 3,
}

_ESCALATION_SEVERITIES = frozenset({Severity.HIGH, Severity.CRITICAL})


def decide(
    triage: LLMTriage,
    verified_claims: list[Claim],
    *,
    base_severity: Severity | None = None,
) -> Decision:
    """Decide el destino de un hallazgo a partir de evidencia verificada.

    Reglas (en orden):

    1. Si no hay ningún claim verificado, el hallazgo se descarta: una
       justificación sin evidencia comprobable no es accionable.
    2. Se toma la severidad más alta entre la propuesta por el LLM y la
       severidad base del hallazgo, cuando esta última se proporciona.
    3. Con evidencia verificada y severidad efectiva ``high`` o ``critical``,
       el hallazgo se escala.
    4. Con evidencia verificada y severidad efectiva ``low`` o ``medium``, el
       hallazgo queda ``pending`` para revisión humana.

    La función es total: cualquier combinación de entrada produce una
    ``Decision`` válida sin lanzar excepciones.

    Args:
        triage: Triaje propuesto por el LLM.
        verified_claims: Claims que el verificador aceptó. Solo cuentan los que
            tengan ``verified=True``.
        base_severity: Severidad declarada por la regla de detección. Si se
            omite, se usa únicamente la severidad del LLM.

    Returns:
        Decisión determinista para el hallazgo.
    """

    usable = [claim for claim in verified_claims if claim.verified]
    if not usable:
        return Decision.DISMISSED

    effective = _max_severity(triage.severity, base_severity)
    if effective in _ESCALATION_SEVERITIES:
        return Decision.ESCALATED
    return Decision.PENDING


def _max_severity(proposed: Severity, base: Severity | None) -> Severity:
    """Devuelve la severidad más alta entre la propuesta y la base."""

    if base is None:
        return proposed
    return proposed if _SEVERITY_RANK[proposed] >= _SEVERITY_RANK[base] else base


__all__ = ["decide"]
