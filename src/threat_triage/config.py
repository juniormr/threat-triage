"""Configuración tipada de la aplicación mediante Pydantic Settings.

Los valores se leen de variables de entorno y, si existe, del archivo `.env`
en la raíz del proyecto. Los secretos se representan con ``SecretStr`` para
evitar que se impriman accidentalmente en logs.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProviderName(StrEnum):
    """Proveedores de LLM soportados por el adaptador de configuración."""

    OPENAI_COMPAT = "openai_compat"
    OLLAMA = "ollama"
    MOCK = "mock"


class Settings(BaseSettings):
    """Configuración completa del motor.

    Las variables de entorno se mapean sin distinguir mayúsculas: por ejemplo,
    ``LLM_PROVIDER`` alimenta ``llm_provider``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    llm_provider: LLMProviderName = Field(
        default=LLMProviderName.OPENAI_COMPAT,
        description="Proveedor de LLM: openai_compat, ollama o mock.",
    )
    llm_base_url: str = Field(
        default="https://api.openai.com/v1",
        description="Endpoint compatible con OpenAI usado por el proveedor.",
    )
    llm_api_key: SecretStr = Field(
        default=SecretStr(""),
        description="Clave de API del proveedor; vacía para Ollama o mock.",
    )
    llm_model: str = Field(
        default="gpt-4o-mini",
        description="Identificador del modelo que se invocará.",
    )
    db_path: Path = Field(
        default=Path("./data/threat_triage.db"),
        description="Ruta al archivo SQLite del MVP.",
    )
    rules_path: Path = Field(
        default=Path("./rules/signatures.yaml"),
        description="Ruta al catálogo YAML de reglas.",
    )
    report_path: Path = Field(
        default=Path("./report.json"),
        description="Reporte determinista generado por el comando `scan`.",
    )
    triage_path: Path = Field(
        default=Path("./triage.json"),
        description="Reporte enriquecido generado por el comando `triage`.",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve una instancia única de configuración.

    Returns:
        Configuración cargada desde entorno y `.env`.
    """

    return Settings()


__all__ = ["LLMProviderName", "Settings", "get_settings"]
