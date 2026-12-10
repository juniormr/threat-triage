"""Configuración mutable del proveedor LLM en memoria.

La configuración de ``.env`` solo se usa como valor inicial. La API puede
sobrescribirla en caliente desde la pantalla de Ajustes sin reiniciar el
proceso. Este módulo concentra el estado compartido y su protección para que
la capa HTTP no manipule variables globales sueltas.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, replace

from threat_triage.config import Settings, get_settings


def mask_api_key(api_key: str) -> str:
    """Enmascara una API Key conservando solo un prefijo y los últimos 4.

    Examples:
        ``sk-1234567890abcd`` se expone como ``sk-...abcd``.
        Una clave muy corta se oculta por completo.
    """

    key = api_key.strip()
    if not key:
        return ""
    if len(key) <= 8:
        return "*" * len(key)

    return f"{key[:3]}...{key[-4:]}"


@dataclass(frozen=True, slots=True)
class LLMRuntimeConfig:
    """Valores efectivos del proveedor LLM en un instante concreto."""

    provider: str
    base_url: str
    api_key: str
    model: str

    @classmethod
    def from_settings(cls, settings: Settings) -> LLMRuntimeConfig:
        """Construye la configuración inicial a partir de Pydantic Settings."""

        return cls(
            provider=settings.llm_provider.value,
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key.get_secret_value(),
            model=settings.llm_model,
        )

    @property
    def has_api_key(self) -> bool:
        """Indica si hay una clave utilizable configurada."""

        return bool(self.api_key.strip())

    @property
    def masked_api_key(self) -> str:
        """Representación segura de la clave para exponerla por HTTP."""

        return mask_api_key(self.api_key)


class RuntimeConfigStore:
    """Contenedor thread-safe de la configuración efectiva del LLM."""

    def __init__(self, initial: LLMRuntimeConfig) -> None:
        self._lock = threading.RLock()
        self._config = initial

    @classmethod
    def from_settings(cls) -> RuntimeConfigStore:
        """Crea el almacén con los valores actuales de ``.env``/entorno."""

        return cls(LLMRuntimeConfig.from_settings(get_settings()))

    def snapshot(self) -> LLMRuntimeConfig:
        """Devuelve una copia inmutable de la configuración actual."""

        with self._lock:
            return self._config

    def update(
        self,
        *,
        provider: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> LLMRuntimeConfig:
        """Actualiza solo los campos proporcionados y devuelve el resultado.

        Un valor ``None`` conserva el campo actual. Una cadena vacía sí se
        aplica, lo que permite borrar una clave previamente configurada.
        """

        with self._lock:
            self._config = replace(
                self._config,
                provider=provider if provider is not None else self._config.provider,
                base_url=base_url if base_url is not None else self._config.base_url,
                api_key=api_key if api_key is not None else self._config.api_key,
                model=model if model is not None else self._config.model,
            )
            return self._config

    def reset(self, config: LLMRuntimeConfig) -> None:
        """Reemplaza el estado completo (útil en pruebas y reinicios)."""

        with self._lock:
            self._config = config


_RUNTIME_CONFIG = RuntimeConfigStore.from_settings()


def get_runtime_config() -> RuntimeConfigStore:
    """Devuelve el almacén global usado por la interfaz HTTP."""

    return _RUNTIME_CONFIG


def reset_runtime_config() -> None:
    """Restaura la configuración global desde el entorno actual."""

    _RUNTIME_CONFIG.reset(LLMRuntimeConfig.from_settings(get_settings()))


__all__ = [
    "LLMRuntimeConfig",
    "RuntimeConfigStore",
    "get_runtime_config",
    "mask_api_key",
    "reset_runtime_config",
]
