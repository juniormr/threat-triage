"""Caso de uso: triaje asistido por LLM y verificación determinista."""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Event, Finding
from threat_triage.domain.verifier import ClaimVerifier


class TriageService:
    """Orquesta el ciclo propuesta → verificación → decisión.

    El proveedor de LLM nunca decide: solo propone una severidad y claims. El
    verificador comprueba los claims y la política determinista emite la
    decisión final.
    """

    def __init__(self, provider: LLMProvider, verifier: ClaimVerifier) -> None:
        """Inyecta el proveedor y el verificador.

        Args:
            provider: Implementación de ``LLMProvider`` (API, Ollama o mock).
            verifier: Verificador determinista de claims.
        """

        self.provider = provider
        self.verifier = verifier

    def run(self, finding: Finding, context: str, events: list[Event]) -> Finding:
        """Ejecuta el triaje completo de un hallazgo.

        Args:
            finding: Hallazgo determinista a evaluar.
            context: Contexto textual del log que se enviará al LLM.
            events: Eventos disponibles para verificar los claims.

        Returns:
            Copia del hallazgo con ``llm_triage`` y ``decision`` actualizados.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 3.
        """

        raise NotImplementedError("TriageService.run se implementará en la Fase 3.")
