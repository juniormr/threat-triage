"""Detector de firmas basado en coincidencia literal de patrones.

Este detector conecta el catálogo de reglas con el matcher seleccionado. No
interpreta el log ni llama a un LLM: su única responsabilidad es producir
hallazgos reproducibles a partir de evidencia textual.
"""

from __future__ import annotations

from threat_triage.domain.matchers.base import PatternMatcher
from threat_triage.domain.models import Event, Finding, Rule


class SignatureDetector:
    """Aplica reglas de firma sobre una colección de eventos.

    La implementación de Fase 2 recorrerá las reglas habilitadas, llamará al
    matcher configurado (KMP o Rabin-Karp) y construirá un ``Finding`` por cada
    coincidencia, conservando la evidencia y la severidad base de la regla.
    """

    def __init__(self, matcher: PatternMatcher) -> None:
        """Inyecta el matcher que se usará para todas las reglas.

        Args:
            matcher: Implementación concreta de ``PatternMatcher``.
        """

        self.matcher = matcher

    def detect(self, events: list[Event], rules: list[Rule]) -> list[Finding]:
        """Detecta coincidencias de las reglas habilitadas en los eventos.

        Args:
            events: Eventos normalizados a analizar.
            rules: Catálogo de reglas; se ignoran las que tengan
                ``enabled=False``.

        Returns:
            Hallazgos deterministas, sin triaje de LLM y con decisión
            ``pending``.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("SignatureDetector.detect se implementará en la Fase 2.")
