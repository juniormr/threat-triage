"""Caso de uso: detección determinista sobre eventos normalizados."""

from __future__ import annotations

from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.models import Event, Finding


class DetectService:
    """Coordina el detector de firmas para producir hallazgos reproducibles."""

    def __init__(self, detector: SignatureDetector) -> None:
        """Inyecta el detector configurado con el catálogo de reglas.

        Args:
            detector: Detector de firmas que aplica las reglas habilitadas.
        """

        self._detector = detector

    def detect(self, events: list[Event]) -> list[Finding]:
        """Ejecuta la detección sobre todos los eventos.

        Args:
            events: Eventos normalizados.

        Returns:
            Hallazgos ordenados de forma estable (evento y posición).
        """

        return self._detector.detect(events)


__all__ = ["DetectService"]
