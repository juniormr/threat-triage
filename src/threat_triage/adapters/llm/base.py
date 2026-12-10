"""Puerto abstracto para proveedores de triaje con LLM.

El contrato aísla al núcleo del proveedor concreto. La salida siempre es un
``LLMTriage`` estructurado y validado por Pydantic, nunca texto libre.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from threat_triage.domain.models import Event, Finding, LLMTriage


class LLMProvider(ABC):
    """Contrato de un proveedor capaz de triar un hallazgo.

    Implementaciones esperadas: APIs compatibles con OpenAI, Ollama local y un
    mock determinista para pruebas. El proveedor recibe el hallazgo y el evento
    original, y devuelve un ``LLMTriage`` con severidad, justificación y claims
    verificables.

    Consideraciones de seguridad:
        - El evento debe delimitarse explícitamente en el prompt para reducir
          inyecciones.
        - Nunca se debe confiar en la salida del modelo sin pasar por el
          verificador determinista.
    """

    @abstractmethod
    def triage(self, finding: Finding, event: Event) -> LLMTriage:
        """Propone un triaje estructurado para ``finding``.

        Args:
            finding: Hallazgo determinista que se desea evaluar.
            event: Evento original del que se extraerán las citas verificables.

        Returns:
            Triaje estructurado con severidad, rationale y claims.

        Raises:
            LLMProviderError: Si el proveedor no responde o devuelve una salida
                que no se puede validar.
        """

        raise NotImplementedError


class LLMProviderError(RuntimeError):
    """Error de infraestructura al comunicarse con un proveedor de LLM."""


__all__ = ["LLMProvider", "LLMProviderError"]
