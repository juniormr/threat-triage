"""Caso de uso: ingesta y normalización de logs.

La capa de aplicación no conoce el formato nginx: delega en un parser que
cumple el protocolo ``LogParser`` y devuelve eventos de dominio listos para
detección. La composición concreta ocurre en la CLI.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from threat_triage.domain.models import Event


class LogParser(Protocol):
    """Contrato mínimo que debe cumplir un parser de logs."""

    def parse_lines(self, lines: Iterable[str], source: str = "nginx") -> list[Event]:
        """Convierte líneas crudas en eventos, descartando las inválidas.

        Args:
            lines: Líneas de log sin procesar.
            source: Identificador del origen de los logs.

        Returns:
            Eventos normalizados.
        """

        ...


class IngestService:
    """Orquesta la lectura y normalización de líneas de log."""

    def __init__(self, parser: LogParser) -> None:
        """Inyecta el parser concreto usado para normalizar las líneas.

        Args:
            parser: Implementación de ``LogParser`` (por ejemplo,
                ``NginxParser``).
        """

        self._parser = parser

    def ingest(self, raw_lines: Iterable[str], source: str = "nginx") -> list[Event]:
        """Convierte líneas crudas en eventos de dominio.

        Se ignoran las líneas vacías o malformadas; el parser es responsable
        de registrarlas para que el descarte sea auditable.

        Args:
            raw_lines: Líneas de log sin procesar.
            source: Identificador del origen de los logs.

        Returns:
            Eventos normalizados en el orden en que aparecen en la entrada.
        """

        return self._parser.parse_lines(raw_lines, source)

    def read_logs(self, filepath: Path | str, source: str = "nginx") -> list[Event]:
        """Lee un archivo de logs y devuelve sus eventos normalizados.

        Args:
            filepath: Ruta al archivo de logs.
            source: Identificador del origen de los logs.

        Returns:
            Eventos normalizados en el orden del archivo.

        Raises:
            FileNotFoundError: Si la ruta no existe.
            OSError: Si el archivo no se puede leer.
        """

        contents = Path(filepath).read_text(encoding="utf-8", errors="replace")
        return self.ingest(contents.splitlines(), source)
