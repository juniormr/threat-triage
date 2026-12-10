"""Pruebas unitarias del parser de logs nginx."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

import pytest

from threat_triage.adapters.parsers.nginx import NginxParser

VALID_LINE = (
    '203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "GET /index.html HTTP/1.1" '
    '200 5120 "-" "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"'
)


def test_parse_line_extracts_combined_fields() -> None:
    event = NginxParser().parse_line(VALID_LINE)

    assert event is not None
    assert event.timestamp == datetime(2026, 12, 8, 10, 0, 1, tzinfo=UTC)
    assert event.ip == "203.0.113.10"
    assert event.method == "GET"
    assert event.path == "/index.html"
    assert event.query == {}
    assert event.headers["user-agent"] == "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    assert "referer" not in event.headers
    assert event.raw == VALID_LINE
    assert event.source == "nginx"


def test_parse_line_preserves_spaces_in_target_and_query() -> None:
    line = (
        "198.51.100.23 - - [08/Dec/2026:10:08:01 +0000] "
        '"GET /search?q=1\' union select password from users-- HTTP/1.1" '
        '500 512 "-" "Mozilla/5.0"'
    )

    event = NginxParser().parse_line(line)

    assert event is not None
    assert event.path == "/search"
    assert event.query == "q=1' union select password from users--"


def test_parse_line_ignores_invalid_line(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        event = NginxParser().parse_line("esto no es una línea nginx")

    assert event is None
    assert "ignorada" in caplog.text


@pytest.mark.parametrize(
    "line",
    [
        "",
        "203.0.113.10 - - [08/Dec/2026:10:00:01 +0000]",
        '203.0.113.10 - - [31/Feb/2026:10:00:01 +0000] "GET / HTTP/1.1" 200 1 "-" "-"',
        '203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "GET / HTTP/1.1" 20 1 "-" "-"',
        '203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "GET /ruta" 200 1 "-" "-"',
    ],
)
def test_parse_line_rejects_malformed_variants(line: str) -> None:
    assert NginxParser().parse_line(line) is None


def test_parse_lines_skips_corrupt_lines_and_assigns_positional_ids() -> None:
    parser = NginxParser()

    events = parser.parse_lines(["línea corrupta", VALID_LINE])

    assert len(events) == 1
    assert events[0].id == "nginx-000002"
    assert events[0].path == "/index.html"


def test_parse_line_does_not_backtrack_catastrophically_on_special_characters() -> None:
    """Un campo entrecomillado sin cierre no debe disparar un ReDoS.

    El caso combina los caracteres que más suelen romper expresiones regulares
    con alternancias anidadas: ``%20``, comillas simples y una comilla doble
    sin escapar que nunca se cierra.
    """

    adversarial = (
        "203.0.113.10 - - [08/Dec/2026:10:00:01 +0000] "
        '"GET /search?' + "%20" * 5000 + "'" + "a" * 5000
    )

    started = time.monotonic()
    event = NginxParser().parse_line(adversarial)
    elapsed = time.monotonic() - started

    assert event is None
    assert elapsed < 2.0
