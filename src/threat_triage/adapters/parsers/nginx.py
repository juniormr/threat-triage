"""Parser de logs de acceso de nginx en formato combinado.

El adaptador transforma una línea de texto en un ``Event`` de dominio. No
detecta amenazas ni interpreta payloads: solo normaliza la estructura.

El formato combinado de nginx tiene esta forma::

    127.0.0.1 - - [08/Dec/2026:10:00:00 +0000] "GET /path?q=1 HTTP/1.1" 200 123 "-" "agent"

Las líneas que no cumplen el formato se descartan con un warning; una línea
inválida nunca detiene el procesamiento del resto del archivo.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta, timezone

from threat_triage.domain.models import Event

logger = logging.getLogger(__name__)

_MONTHS: dict[str, int] = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}

_TIMESTAMP_RE = re.compile(
    r"^(?P<day>\d{2})/(?P<month>[A-Za-z]{3})/(?P<year>\d{4}):"
    r"(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2}) "
    r"(?P<offset>[+-]\d{4})$"
)

_QUOTED_FIELD = r'(?:[^"\\]|\\.)*'
_COMBINED_RE = re.compile(
    r"^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^\]]+)\]\s+"
    rf'"(?P<request>{_QUOTED_FIELD})"\s+'
    r"(?P<status>\d{3})\s+(?P<size>\d+|-)"
    rf'(?:\s+"(?P<referer>{_QUOTED_FIELD})"\s+"(?P<user_agent>{_QUOTED_FIELD})")?'
    r"\s*$"
)


class NginxParser:
    """Convierte líneas del *combined log format* de nginx en eventos.

    Formato de referencia::

        127.0.0.1 - - [08/Dec/2026:10:00:00 +0000] "GET /path?q=1 HTTP/1.1" 200 123 "-" "agent"

    El parser tolera referer y user-agent ausentes, pero exige IP, timestamp,
    request, status y tamaño. Las líneas malformadas devuelven ``None``.
    """

    def parse_line(self, line: str, source: str = "nginx") -> Event | None:
        """Parsea una única línea de log.

        Args:
            line: Línea cruda, con o sin salto de línea final.
            source: Etiqueta de origen que se asigna al evento.

        Returns:
            Evento normalizado o ``None`` si la línea no es válida.
        """

        raw = line.rstrip("\r\n")
        if not raw.strip():
            return None

        combined = _COMBINED_RE.match(raw)
        if combined is None:
            logger.warning("Línea nginx ignorada por formato inválido: %s", raw)
            return None

        timestamp = self._parse_timestamp(combined.group("timestamp"))
        if timestamp is None:
            logger.warning("Línea nginx ignorada por timestamp inválido: %s", raw)
            return None

        request = combined.group("request")
        method, method_separator, remainder = request.partition(" ")
        target, version_separator, protocol = remainder.rpartition(" ")
        if (
            not method_separator
            or not version_separator
            or not target
            or not protocol.startswith("HTTP/")
        ):
            logger.warning("Línea nginx ignorada por request inválido: %s", raw)
            return None

        path, separator, query = target.partition("?")
        if not path:
            logger.warning("Línea nginx ignorada por ruta vacía: %s", raw)
            return None

        headers: dict[str, str] = {}
        referer = combined.group("referer")
        user_agent = combined.group("user_agent")
        if referer and referer != "-":
            headers["referer"] = referer
        if user_agent and user_agent != "-":
            headers["user-agent"] = user_agent

        event_id = f"{source}-{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:12]}"

        return Event(
            id=event_id,
            timestamp=timestamp,
            ip=combined.group("ip"),
            method=method,
            path=path,
            query=query if separator else {},
            body=None,
            headers=headers,
            raw=raw,
            source=source,
        )

    def parse_lines(self, lines: Iterable[str], source: str = "nginx") -> list[Event]:
        """Parsea un iterable de líneas, descartando las inválidas.

        Args:
            lines: Líneas crudas de log.
            source: Etiqueta de origen que se asigna a cada evento.

        Returns:
            Lista de eventos normalizados. Cada evento recibe un identificador
            estable basado en su número de línea.
        """

        events: list[Event] = []

        for line_number, line in enumerate(lines, start=1):
            event = self.parse_line(line, source)
            if event is None:
                continue
            events.append(event.model_copy(update={"id": f"{source}-{line_number:06d}"}))

        return events

    @staticmethod
    def _parse_timestamp(value: str) -> datetime | None:
        """Convierte el timestamp de nginx a un ``datetime`` en UTC.

        Se parsea manualmente el mes para no depender del locale del sistema.

        Args:
            value: Timestamp con formato ``08/Dec/2026:10:00:00 +0000``.

        Returns:
            Instante en UTC o ``None`` si el timestamp no es válido.
        """

        match = _TIMESTAMP_RE.match(value)
        if match is None:
            return None

        month = _MONTHS.get(match.group("month").title())
        if month is None:
            return None

        offset = match.group("offset")

        try:
            sign = 1 if offset[0] == "+" else -1
            tz = timezone(sign * timedelta(hours=int(offset[1:3]), minutes=int(offset[3:5])))
            parsed = datetime(
                int(match.group("year")),
                month,
                int(match.group("day")),
                int(match.group("hour")),
                int(match.group("minute")),
                int(match.group("second")),
                tzinfo=tz,
            )
        except ValueError:
            return None

        return parsed.astimezone(UTC)
