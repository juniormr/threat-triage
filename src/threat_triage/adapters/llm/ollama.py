"""Proveedor local basado en Ollama.

Ollama expone una API compatible con OpenAI en ``http://localhost:11434/v1``,
por lo que el adaptador puede reutilizar el mismo esquema de respuesta que
``OpenAICompatProvider`` sin enviar logs a terceros.
"""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Finding, LLMTriage


class OllamaProvider(LLMProvider):
    """Cliente de triaje contra una instancia local de Ollama.

    Pensado para desarrollo y para despliegues con requisitos de privacidad: el
    log nunca abandona la máquina. La implementación de Fase 3 reutilizará el
    SDK de OpenAI apuntando al endpoint local.
    """

    def __init__(
        self,
        model: str = "llama3.1",
        base_url: str = "http://localhost:11434/v1",
        api_key: str = "ollama",
    ) -> None:
        """Configura el modelo y el endpoint local.

        Args:
            model: Modelo disponible en la instancia de Ollama.
            base_url: Endpoint compatible con OpenAI expuesto por Ollama.
            api_key: Valor simbólico requerido por el SDK; Ollama lo ignora.
        """

        self.model = model
        self.base_url = base_url
        self.api_key = api_key

    def triage(self, finding: Finding, context: str) -> LLMTriage:
        """Solicita al modelo local un triaje estructurado.

        Args:
            finding: Hallazgo a evaluar.
            context: Contexto del log delimitado.

        Returns:
            Triaje validado como ``LLMTriage``.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 3.
        """

        raise NotImplementedError("OllamaProvider.triage se implementará en la Fase 3.")
