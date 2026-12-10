"""Proveedor para cualquier API compatible con OpenAI.

El mismo adaptador sirve para OpenAI, Groq, OpenRouter, Together, vLLM o
cualquier gateway que exponga ``/chat/completions`` con el esquema de OpenAI.
Solo cambian ``base_url``, ``api_key`` y ``model``.
"""

from __future__ import annotations

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Finding, LLMTriage


class OpenAICompatProvider(LLMProvider):
    """Cliente de triaje contra un endpoint compatible con OpenAI.

    La implementación de Fase 3 usará ``openai.OpenAI(base_url=...)`` y
    solicitará una respuesta estructurada (JSON schema) que se validará como
    ``LLMTriage`` antes de devolverla.
    """

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        """Configura el endpoint y las credenciales.

        Args:
            base_url: URL base del endpoint, por ejemplo
                ``https://api.openai.com/v1`` o ``https://api.groq.com/openai/v1``.
            api_key: Clave de API del proveedor.
            model: Identificador del modelo a invocar.
        """

        self.base_url = base_url
        self.api_key = api_key
        self.model = model

    def triage(self, finding: Finding, context: str) -> LLMTriage:
        """Solicita al endpoint un triaje estructurado del hallazgo.

        Args:
            finding: Hallazgo a evaluar.
            context: Contexto del log, delimitado antes de enviarlo.

        Returns:
            Triaje validado como ``LLMTriage``.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 3.
        """

        # TODO(Fase 3): construir openai.OpenAI(base_url=self.base_url,
        # api_key=self.api_key) y solicitar una respuesta con JSON schema.
        raise NotImplementedError("OpenAICompatProvider.triage se implementará en la Fase 3.")
