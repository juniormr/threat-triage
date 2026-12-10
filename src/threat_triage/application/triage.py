"""Caso de uso: triaje asistido por LLM y verificación determinista."""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Claim, Decision, Event, Finding, LLMTriage
from threat_triage.domain.policies import decide
from threat_triage.domain.verifier import ClaimVerifier


class TriageService:
    """Orquesta el ciclo propuesta → verificación → decisión.

    El proveedor de LLM nunca decide: solo propone una severidad y claims. El
    verificador comprueba los claims y la política determinista emite la
    decisión final. El ``Finding`` recibido se actualiza con el triaje
    enriquecido (claims verificados/rechazados) y la decisión.
    """

    def __init__(
        self,
        provider: LLMProvider | None = None,
        verifier: ClaimVerifier | None = None,
    ) -> None:
        """Inyecta el proveedor y el verificador, ambos opcionales.

        Args:
            provider: Implementación de ``LLMProvider`` (API, Ollama o mock).
            verifier: Verificador determinista de claims. Si se omite, se usa
                ``ClaimVerifier``.
        """

        self.provider = provider
        self.verifier = verifier or ClaimVerifier()

    def triage(
        self,
        finding: Finding,
        event: Event,
        provider: LLMProvider | None = None,
    ) -> tuple[LLMTriage, list[Claim], Decision]:
        """Ejecuta el triaje completo de un hallazgo.

        Pasos:

        1. El proveedor propone un ``LLMTriage``.
        2. El verificador comprueba cada claim contra el evento original.
        3. La política determinista decide usando la severidad más alta entre
           la propuesta y la severidad base del hallazgo.
        4. El ``Finding`` se actualiza con el triaje enriquecido y la decisión.

        Args:
            finding: Hallazgo determinista a evaluar.
            event: Evento original contra el que se verifican los claims.
            provider: Proveedor a usar. Si se omite, se usa el inyectado en el
                constructor.

        Returns:
            Tupla ``(triaje_propuesto, claims_verificados, decisión)``.

        Raises:
            ValueError: Si no hay ningún proveedor configurado.
            LLMProviderError: Si el proveedor falla o devuelve una salida
                inválida.
        """

        active_provider = provider or self.provider
        if active_provider is None:
            raise ValueError("TriageService requiere un LLMProvider.")

        triage = active_provider.triage(finding, event)
        claims = self.verifier.verify(triage, event)
        decision = decide(triage, claims, base_severity=finding.severity_base)

        finding.llm_triage = triage.model_copy(update={"claims": claims})
        finding.decision = decision

        return triage, claims, decision


__all__ = ["TriageService"]
