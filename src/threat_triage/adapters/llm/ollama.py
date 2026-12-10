"""Proveedor local basado en Ollama.

Ollama expone una API compatible con OpenAI en ``http://localhost:11434/v1``,
por lo que el adaptador reutiliza ``OpenAICompatProvider`` sin enviar logs a
terceros.
"""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.adapters.llm.openai_compat import OpenAICompatProvider
from threat_triage.domain.models import Event, Finding, LLMTriage


class OllamaProvider(LLMProvider):
    """Cliente de triaje contra una instancia local de Ollama.

    Pensado para desarrollo y para despliegues con requisitos de privacidad: el
    log nunca abandona la máquina. Toda la lógica de prompt, llamada y
    validación se delega en ``OpenAICompatProvider``.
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
        self._delegate = OpenAICompatProvider(base_url=base_url, api_key=api_key, model=model)

    def triage(self, finding: Finding, event: Event) -> LLMTriage:
        """Solicita al modelo local un triaje estructurado.

        Args:
            finding: Hallazgo a evaluar.
            event: Evento original delimitado como dato no confiable.

        Returns:
            Triaje validado como ``LLMTriage``.

        Raises:
            LLMProviderError: Si la instancia local no responde o devuelve una
                salida inválida.
        """

        return self._delegate.triage(finding, event)


__all__ = ["OllamaProvider"]
