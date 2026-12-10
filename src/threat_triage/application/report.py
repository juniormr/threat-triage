"""Caso de uso: generación de reportes de hallazgos."""

from __future__ import annotations

from typing import Any

from threat_triage.domain.models import Finding


class ReportService:
    """Agrega hallazgos y produce resúmenes exportables.

    Los reportes deben ser reproducibles y no incluir datos sensibles más allá
    de la evidencia estrictamente necesaria. El formato de salida se decidirá
    en la Fase 2 (JSON y Markdown como mínimo).
    """

    def build_summary(self, findings: list[Finding]) -> dict[str, Any]:
        """Construye un resumen agregado de hallazgos y decisiones.

        Args:
            findings: Hallazgos detectados y, opcionalmente, triados.

        Returns:
            Diccionario serializable con conteos por severidad, categoría,
            decisión y matcher.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("ReportService.build_summary se implementará en la Fase 2.")
