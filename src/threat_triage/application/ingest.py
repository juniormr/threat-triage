"""Caso de uso: ingesta y normalización de logs.

La capa de aplicación no conoce el formato nginx: delega en un parser del
adaptador correspondiente y devuelve eventos de dominio listos para detección.
"""

from __future__ import annotations

from collections.abc import Iterable

from threat_triage.domain.models import Event


class IngestService:
    """Orquesta la lectura y normalización de líneas de log."""

    def ingest(self, raw_lines: Iterable[str], source: str = "nginx") -> list[Event]:
        """Convierte líneas crudas en eventos de dominio.

        Se ignorarán líneas vacías o malformadas, registrando el descarte para
        que sea auditable. El parser concreto se inyectará en la Fase 2.

        Args:
            raw_lines: Líneas de log sin procesar.
            source: Identificador del origen de los logs.

        Returns:
            Eventos normalizados y ordenados por timestamp.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("IngestService.ingest se implementará en la Fase 2.")
