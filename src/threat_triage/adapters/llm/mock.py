"""Proveedor mock determinista para pruebas y desarrollo sin red."""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Finding, LLMTriage


class MockProvider(LLMProvider):
    """Devuelve siempre la misma respuesta prefabricada.

    Es la implementación de referencia para tests de la capa de aplicación y
    para demos offline. Al ser determinista, permite probar verificación y
    políticas sin depender de un modelo externo.
    """

    def __init__(self, canned_response: LLMTriage) -> None:
        """Guarda la respuesta que se devolverá en cada llamada.

        Args:
            canned_response: Triaje preconstruido que se retornará tal cual.
        """

        self.canned_response = canned_response

    def triage(self, finding: Finding, context: str) -> LLMTriage:
        """Devuelve la respuesta prefabricada, ignorando la entrada.

        Args:
            finding: Hallazgo a evaluar (no utilizado).
            context: Contexto del log (no utilizado).

        Returns:
            La misma instancia de ``LLMTriage`` recibida en el constructor.
        """

        return self.canned_response
