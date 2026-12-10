"""Caso de uso: detección determinista sobre eventos normalizados."""

from __future__ import annotations

from threat_triage.domain.matchers.base import PatternMatcher
from threat_triage.domain.models import Event, Finding, Rule


class DetectService:
    """Coordina matchers y reglas para producir hallazgos reproducibles."""

    def __init__(self, matcher: PatternMatcher) -> None:
        """Inyecta el matcher que usará el caso de uso.

        Args:
            matcher: Algoritmo de búsqueda seleccionado (KMP o Rabin-Karp).
        """

        self.matcher = matcher

    def detect(self, events: list[Event], rules: list[Rule]) -> list[Finding]:
        """Ejecuta la detección sobre todos los eventos.

        Args:
            events: Eventos normalizados.
            rules: Reglas cargadas desde el catálogo YAML.

        Returns:
            Hallazgos ordenados de forma estable (evento y posición).

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("DetectService.detect se implementará en la Fase 2.")
