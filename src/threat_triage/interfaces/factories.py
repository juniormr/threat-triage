"""Composición de adaptadores usada por las interfaces CLI y HTTP.

Este módulo es el punto único donde la configuración se traduce en objetos
concretos. Ni el dominio ni la aplicación importan adaptadores: solo las
interfaces construyen implementaciones a partir de contratos.
"""

from __future__ import annotations

from collections.abc import Callable

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.adapters.llm.mock import MockProvider
from threat_triage.adapters.llm.ollama import OllamaProvider
from threat_triage.adapters.llm.openai_compat import OpenAICompatProvider
from threat_triage.config import LLMProviderName, get_settings
from threat_triage.domain.matchers.aho_corasick import AhoCorasickMatcher
from threat_triage.domain.matchers.base import PatternMatcher
from threat_triage.domain.matchers.kmp import KMPMatcher
from threat_triage.domain.matchers.rabin_karp import RabinKarpMatcher

_MATCHERS: dict[str, Callable[[], PatternMatcher]] = {
    "kmp": KMPMatcher,
    "rabin_karp": RabinKarpMatcher,
    "aho_corasick": AhoCorasickMatcher,
}


def build_matcher(name: str) -> PatternMatcher:
    """Instancia el matcher solicitado.

    Args:
        name: ``kmp``, ``rabin_karp`` o ``aho_corasick``.

    Returns:
        Matcher listo para usarse.

    Raises:
        ValueError: Si el identificador no corresponde a un matcher.
    """

    factory = _MATCHERS.get(name.lower())
    if factory is None:
        raise ValueError(
            f"Matcher desconocido: {name}. Usa kmp, rabin_karp o aho_corasick."
        )
    return factory()


def build_llm_provider(
    name: str,
    model: str | None = None,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
) -> LLMProvider:
    """Instancia el proveedor de triaje solicitado.

    Args:
        name: ``openai_compat``, ``ollama`` o ``mock``.
        model: Modelo que sobrescribe la configuración, si se indica.
        base_url: Endpoint que sobrescribe la configuración, si se indica.
        api_key: Clave que sobrescribe la configuración, si se indica. Una
            cadena vacía se considera una clave ausente, no un fallback.

    Returns:
        Proveedor listo para usarse.

    Raises:
        ValueError: Si el proveedor es desconocido o falta la API key requerida.
    """

    normalized = name.lower()
    settings = get_settings()

    if normalized == LLMProviderName.MOCK.value:
        return MockProvider.demo()

    resolved_model = model or settings.llm_model

    if normalized == LLMProviderName.OPENAI_COMPAT.value:
        resolved_key = (
            api_key if api_key is not None else settings.llm_api_key.get_secret_value()
        )
        if not resolved_key.strip():
            raise ValueError(
                "La API Key del proveedor LLM no está configurada. "
                "Configúrala en Ajustes antes de ejecutar un escaneo."
            )
        return OpenAICompatProvider(
            base_url=base_url or settings.llm_base_url,
            api_key=resolved_key,
            model=resolved_model,
        )

    if normalized == LLMProviderName.OLLAMA.value:
        return OllamaProvider(model=resolved_model)

    raise ValueError(f"Proveedor desconocido: {name}. Usa openai_compat, ollama o mock.")


__all__ = ["build_llm_provider", "build_matcher"]
