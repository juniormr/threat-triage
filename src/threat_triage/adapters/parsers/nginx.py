"""Parser de logs de acceso de nginx en formato combinado.

El adaptador transforma una línea de texto en un ``Event`` de dominio. No
detecta amenazas ni interpreta payloads: solo normaliza la estructura.
"""

from __future__ import annotations

from collections.abc import Iterable

from threat_triage.domain.models import Event


class NginxParser:
    """Convierte líneas del *combined log format* de nginx en eventos.

    Formato de referencia::

        127.0.0.1 - - [08/Dec/2026:10:00:00 +0000] "GET /path?q=1 HTTP/1.1" 200 123 "-" "agent"

    La implementación de Fase 2 debe tolerar campos faltantes y líneas
    malformadas, devolviendo ``None`` en lugar de lanzar excepciones.
    """

    def parse_line(self, line: str, source: str = "nginx") -> Event | None:
        """Parsea una única línea de log.

        Args:
            line: Línea cruda, sin salto de línea.
            source: Etiqueta de origen que se asigna al evento.

        Returns:
            Evento normalizado o ``None`` si la línea no es válida.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("NginxParser.parse_line se implementará en la Fase 2.")

    def parse_lines(self, lines: Iterable[str], source: str = "nginx") -> list[Event]:
        """Parsea un iterable de líneas, descartando las inválidas.

        Args:
            lines: Líneas crudas de log.
            source: Etiqueta de origen que se asigna a cada evento.

        Returns:
            Lista de eventos normalizados.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("NginxParser.parse_lines se implementará en la Fase 2.")
