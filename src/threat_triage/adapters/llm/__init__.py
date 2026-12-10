"""Proveedores de triaje basados en LLM.

Todos implementan el puerto ``LLMProvider``. El dominio no sabe si detrás hay
una API remota, Ollama local o un mock de tests.
"""

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.adapters.llm.mock import MockProvider
from threat_triage.adapters.llm.ollama import OllamaProvider
from threat_triage.adapters.llm.openai_compat import OpenAICompatProvider

__all__ = ["LLMProvider", "MockProvider", "OllamaProvider", "OpenAICompatProvider"]
