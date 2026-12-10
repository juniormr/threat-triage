"""Políticas deterministas de decisión.

Las políticas convierten severidad propuesta y evidencia verificada en una
decisión auditable. No dependen del proveedor de LLM ni de aleatoriedad: son
funciones puras y cubiertas por pruebas unitarias.
"""

from __future__ import annotations

from threat_triage.domain.models import Claim, Decision, LLMTriage


def decide(triage: LLMTriage, verified_claims: list[Claim]) -> Decision:
    """Decide el destino de un hallazgo a partir de evidencia verificada.

    Política prevista para la Fase 3:

    - Si hay al menos un claim verificado y la severidad es ``high`` o
      ``critical``, el hallazgo se escala.
    - Si no hay ningún claim verificado, el hallazgo se descarta: una
      justificación sin evidencia comprobable no es accionable.
    - Si hay claims verificados pero la severidad es baja o media, se marca
      como falso positivo para revisión humana, salvo que la política
      configurada indique lo contrario.
    - ``pending`` se reserva para hallazgos que aún no pasaron por el flujo.

    La función debe ser total: cualquier combinación de entrada produce una
    ``Decision`` válida sin lanzar excepciones.

    Args:
        triage: Triaje propuesto por el LLM.
        verified_claims: Subconjunto de claims que el verificador aceptó.

    Returns:
        Decisión determinista para el hallazgo.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 3.
    """

    raise NotImplementedError("decide se implementará en la Fase 3.")
