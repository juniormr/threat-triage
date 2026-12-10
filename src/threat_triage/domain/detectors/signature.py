"""Detector de firmas basado en coincidencia literal de patrones.

Este detector conecta el catálogo de reglas con el matcher seleccionado. No
interpreta el log ni llama a un LLM: su única responsabilidad es producir
hallazgos reproducibles a partir de evidencia textual.

El matcher por defecto es Aho-Corasick porque busca todos los patrones de todas
las reglas en una sola pasada sobre cada campo del evento.
"""

from __future__ import annotations

from threat_triage.domain.matchers.aho_corasick import AhoCorasickMatcher
from threat_triage.domain.matchers.base import Match, PatternMatcher
from threat_triage.domain.models import Event, Finding, Rule


class SignatureDetector:
    """Aplica reglas de firma sobre una colección de eventos.

    El catálogo se recibe en el constructor para precalcular los patrones y el
    mapa patrón → reglas una sola vez. Después, cada evento se escanea con el
    matcher configurado y se genera como máximo un hallazgo por regla y evento.
    """

    def __init__(self, rules: list[Rule], matcher: PatternMatcher | None = None) -> None:
        """Inicializa el detector con el catálogo de reglas.

        Args:
            rules: Reglas cargadas desde ``rules/signatures.yaml``. Las reglas
                con ``enabled=False`` se ignoran.
            matcher: Matcher a usar. Si es ``None``, se usa
                ``AhoCorasickMatcher``.
        """

        self._rules = [rule for rule in rules if rule.enabled]
        self._matcher: PatternMatcher = matcher or AhoCorasickMatcher()
        self._patterns: list[str] = []
        self._rules_by_pattern: dict[str, list[Rule]] = {}

        for rule in self._rules:
            for pattern in rule.patterns:
                if not pattern:
                    continue
                if pattern not in self._rules_by_pattern:
                    self._rules_by_pattern[pattern] = []
                    self._patterns.append(pattern)
                self._rules_by_pattern[pattern].append(rule)

    def detect(self, events: list[Event]) -> list[Finding]:
        """Detecta coincidencias de las reglas habilitadas en los eventos.

        Se inspecciona la línea cruda y, si aporta información adicional, la
        ruta con su query string. Para cada evento se conserva la primera
        coincidencia de cada regla, de modo que un patrón repetido no duplica
        el hallazgo.

        Args:
            events: Eventos normalizados a analizar.

        Returns:
            Hallazgos deterministas, sin triaje de LLM y con decisión
            ``pending``.
        """

        findings: list[Finding] = []

        for event in events:
            matched_by_rule: dict[str, Match] = {}

            for haystack in self._haystacks(event):
                for match in self._matcher.search(haystack, self._patterns):
                    for rule in self._rules_by_pattern.get(match.pattern, []):
                        matched_by_rule.setdefault(rule.id, match)

            for rule in self._rules:
                first_match = matched_by_rule.get(rule.id)
                if first_match is None:
                    continue
                findings.append(
                    Finding(
                        id=f"{event.id}:{rule.id}",
                        event_id=event.id,
                        rule_id=rule.id,
                        matcher=self._matcher.name,
                        evidence=first_match.text,
                        severity_base=rule.severity,
                    )
                )

        return findings

    @staticmethod
    def _haystacks(event: Event) -> list[str]:
        """Devuelve los textos del evento que se deben escanear.

        Se usa la línea cruda como fuente principal. La ruta + query solo se
        añade cuando no está contenida literalmente en ``raw``, para evitar
        escanear dos veces el mismo texto.
        """

        target = event.path
        if isinstance(event.query, dict):
            query = "&".join(f"{key}={value}" for key, value in event.query.items())
        else:
            query = event.query

        if query:
            target = f"{event.path}?{query}"

        haystacks: list[str] = []
        if event.raw:
            haystacks.append(event.raw)
        if target and target not in event.raw:
            haystacks.append(target)

        return haystacks
