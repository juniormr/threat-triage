"""Generador de mutantes para medir falsos negativos de las reglas YAML.

El generador toma los patrones de ``rules/signatures.yaml`` y aplica tres
estrategias de ofuscación deliberadamente simples:

1. **URL encoding**: codifica los caracteres especiales del payload.
2. **Case variation**: alterna mayúsculas y minúsculas de forma aleatoria.
3. **Comment injection**: inserta comentarios SQL o HTML dentro del payload.

El objetivo no es construir exploits funcionales, sino comprobar si el detector
literal sigue reconociendo variantes que un atacante podría usar para evadir
firmas. Un mutante que no produce ningún hallazgo cuenta como falso negativo.

Este módulo vive en ``tests/`` a propósito: es una herramienta experimental de
calidad, no parte del producto. No modifica matchers, reglas ni triaje.
"""

from __future__ import annotations

import random
import string
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from urllib.parse import quote

from threat_triage.adapters.rules import load_rules
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.models import Event, Finding, Rule, RuleCategory

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[2] / "rules" / "signatures.yaml"

_URL_SAFE = frozenset(string.ascii_letters + string.digits)


class MutationStrategy(StrEnum):
    """Estrategias de mutación soportadas por el generador."""

    URL_ENCODING = "url_encoding"
    CASE_VARIATION = "case_variation"
    COMMENT_INJECTION = "comment_injection"


@dataclass(frozen=True, slots=True)
class Mutant:
    """Una variante de un patrón de regla y su procedencia."""

    payload: str
    category: RuleCategory
    strategy: MutationStrategy
    source_rule_id: str
    base_pattern: str


@dataclass(frozen=True, slots=True)
class MutantOutcome:
    """Resultado de pasar un mutante por el detector."""

    mutant: Mutant
    detected: bool
    finding_rule_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MutantReport:
    """Agregado de resultados para imprimir y analizar falsos negativos."""

    outcomes: tuple[MutantOutcome, ...]

    @property
    def total(self) -> int:
        """Número total de mutantes evaluados."""

        return len(self.outcomes)

    @property
    def detected(self) -> int:
        """Mutantes que activaron la misma regla que los originó."""

        return sum(1 for outcome in self.outcomes if outcome.detected)

    @property
    def escaped(self) -> int:
        """Mutantes que no produjeron ningún hallazgo de su regla origen."""

        return self.total - self.detected

    @property
    def detection_rate(self) -> float:
        """Porcentaje de mutantes detectados (0-100)."""

        return (self.detected / self.total * 100) if self.total else 0.0

    @property
    def false_negative_rate(self) -> float:
        """Porcentaje de mutantes que se escaparon (0-100)."""

        return 100.0 - self.detection_rate if self.total else 0.0

    def breakdown(self, field: str) -> dict[str, tuple[int, int]]:
        """Agrupa ``(detectados, total)`` por categoría o estrategia."""

        totals: Counter[str] = Counter()
        detected: Counter[str] = Counter()

        for outcome in self.outcomes:
            key = (
                outcome.mutant.category.value
                if field == "category"
                else outcome.mutant.strategy.value
            )
            totals[key] += 1
            if outcome.detected:
                detected[key] += 1

        return {key: (detected[key], totals[key]) for key in sorted(totals)}

    def escaped_examples(self, limit: int = 6) -> list[Mutant]:
        """Devuelve una muestra de mutantes no detectados."""

        return [outcome.mutant for outcome in self.outcomes if not outcome.detected][:limit]

    def render(self) -> str:
        """Genera un reporte legible para la salida de pytest."""

        lines = [
            "Reporte de mutantes (falsos negativos de reglas)",
            (
                f"Total: {self.total} | Detectados: {self.detected} "
                f"({self.detection_rate:.1f}%) | Escapados: {self.escaped} "
                f"({self.false_negative_rate:.1f}%)"
            ),
            "Por categoría:",
        ]

        for category, (detected, total) in self.breakdown("category").items():
            escaped = total - detected
            rate = escaped / total * 100 if total else 0.0
            lines.append(
                f"  {category:<10} {total:>3} mutantes | "
                f"{detected:>3} detectados | {escaped:>3} escapados ({rate:.1f}%)"
            )

        lines.append("Por estrategia:")
        for strategy, (detected, total) in self.breakdown("strategy").items():
            escaped = total - detected
            rate = escaped / total * 100 if total else 0.0
            lines.append(
                f"  {strategy:<18} {total:>3} mutantes | "
                f"{detected:>3} detectados | {escaped:>3} escapados ({rate:.1f}%)"
            )

        examples = self.escaped_examples()
        if examples:
            lines.append("Ejemplos escapados:")
            for mutant in examples:
                lines.append(
                    f"  [{mutant.category.value}/{mutant.strategy.value}] "
                    f"{mutant.base_pattern!r} -> {mutant.payload!r}"
                )

        return "\n".join(lines)


class MutantGenerator:
    """Genera variantes deterministas a partir de los patrones del catálogo."""

    def __init__(
        self,
        rules: Sequence[Rule] | None = None,
        *,
        seed: int = 2026,
    ) -> None:
        """Configura el catálogo y la semilla aleatoria.

        Args:
            rules: Reglas a mutar. Si se omite, se carga ``signatures.yaml``.
            seed: Semilla que hace reproducibles las variaciones de caso.
        """

        self._rules = list(rules) if rules is not None else load_rules(DEFAULT_RULES_PATH)
        self._rng = random.Random(seed)

    def generate(self, category: RuleCategory, count: int) -> list[Mutant]:
        """Genera ``count`` mutantes para una categoría de reglas.

        Los patrones y las estrategias se recorren en round-robin para cubrir
        todas las combinaciones sin depender de la aleatoriedad.

        Args:
            category: Familia de reglas a mutar (por ejemplo, SQLi o XSS).
            count: Número de mutantes a generar.

        Returns:
            Mutantes en el orden de generación.

        Raises:
            ValueError: Si no hay patrones habilitados en la categoría.
        """

        seeds = [
            (rule, pattern)
            for rule in self._rules
            if rule.enabled and rule.category == category
            for pattern in rule.patterns
            if pattern
        ]
        if not seeds:
            raise ValueError(f"No hay patrones habilitados para la categoría {category}.")

        strategies = list(MutationStrategy)
        mutants: list[Mutant] = []

        for index in range(count):
            rule, pattern = seeds[index % len(seeds)]
            strategy = strategies[index % len(strategies)]
            mutants.append(
                Mutant(
                    payload=self.mutate(pattern, strategy, category),
                    category=category,
                    strategy=strategy,
                    source_rule_id=rule.id,
                    base_pattern=pattern,
                )
            )

        return mutants

    def mutate(
        self,
        payload: str,
        strategy: MutationStrategy,
        category: RuleCategory,
    ) -> str:
        """Aplica una estrategia concreta a un payload."""

        if strategy is MutationStrategy.URL_ENCODING:
            return self._url_encode(payload)
        if strategy is MutationStrategy.CASE_VARIATION:
            return self._case_variation(payload)
        return self._comment_injection(payload, category)

    @staticmethod
    def _url_encode(payload: str) -> str:
        """Codifica todos los caracteres no alfanuméricos del payload."""

        encoded = "".join(
            character if character in _URL_SAFE else _percent_encode(character)
            for character in payload
        )

        if encoded == payload:
            for index, character in enumerate(payload):
                if character.isalnum():
                    return payload[:index] + _percent_encode(character) + payload[index + 1 :]

        return encoded

    def _case_variation(self, payload: str) -> str:
        """Alterna mayúsculas y minúsculas con una semilla reproducible."""

        mutated = "".join(
            character.swapcase() if character.isalpha() and self._rng.random() < 0.5 else character
            for character in payload
        )

        if mutated == payload:
            for index, character in enumerate(payload):
                if character.isalpha():
                    return payload[:index] + character.swapcase() + payload[index + 1 :]

        return mutated

    def _comment_injection(self, payload: str, category: RuleCategory) -> str:
        """Inserta un comentario SQL o HTML en una posición aleatoria."""

        marker = "/**/" if category is RuleCategory.SQLI else "<!-- -->"
        position = self._rng.randint(1, max(1, len(payload) - 1))
        return payload[:position] + marker + payload[position:]


def _percent_encode(character: str) -> str:
    """Codifica un carácter como escape porcentual ASCII o UTF-8."""

    if ord(character) < 128:
        return f"%{ord(character):02X}"
    return quote(character, safe="")


def mutant_event(mutant: Mutant, index: int) -> Event:
    """Construye el evento normalizado que el detector escaneará."""

    target = f"/search?q={mutant.payload}"
    return Event(
        id=f"mutant-{index:04d}",
        timestamp=datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC),
        ip="127.0.0.1",
        method="GET",
        path="/search",
        query=f"q={mutant.payload}",
        body=None,
        headers={"user-agent": "threat-triage-mutants"},
        raw=f"GET {target} HTTP/1.1",
        source="mutants",
    )


def evaluate_mutants(rules: Sequence[Rule], mutants: Sequence[Mutant]) -> MutantReport:
    """Pasa los mutantes por el detector real y agrega los resultados.

    Un mutante se considera detectado solo si activa la misma regla que aportó
    el patrón original. Así se mide la robustez de la firma concreta y no la de
    una regla distinta que pueda coincidir por casualidad.
    """

    detector = SignatureDetector(list(rules))
    events = [mutant_event(mutant, index) for index, mutant in enumerate(mutants)]
    findings = detector.detect(events)

    by_event: dict[str, list[Finding]] = defaultdict(list)
    for finding in findings:
        by_event[finding.event_id].append(finding)

    outcomes: list[MutantOutcome] = []
    for index, mutant in enumerate(mutants):
        event_id = f"mutant-{index:04d}"
        rule_ids = tuple(
            finding.rule_id
            for finding in by_event.get(event_id, [])
            if finding.rule_id == mutant.source_rule_id
        )
        outcomes.append(
            MutantOutcome(
                mutant=mutant,
                detected=bool(rule_ids),
                finding_rule_ids=rule_ids,
            )
        )

    return MutantReport(outcomes=tuple(outcomes))


def baseline_detection(rules: Sequence[Rule]) -> tuple[int, int]:
    """Ejecuta el detector sobre los patrones sin mutar.

    Returns:
        Tupla ``(detectados, total)`` para comparar la línea base contra la
        tasa de detección de los mutantes.
    """

    detector = SignatureDetector(list(rules))
    total = 0
    events: list[Event] = []
    for rule in rules:
        if not rule.enabled or rule.category not in (RuleCategory.SQLI, RuleCategory.XSS):
            continue
        for pattern in rule.patterns:
            if not pattern:
                continue
            mutant = Mutant(
                payload=pattern,
                category=rule.category,
                strategy=MutationStrategy.CASE_VARIATION,
                source_rule_id=rule.id,
                base_pattern=pattern,
            )
            events.append(mutant_event(mutant, total))
            total += 1

    findings = detector.detect(events)
    detected = len({finding.event_id for finding in findings})
    return detected, total


__all__ = [
    "DEFAULT_RULES_PATH",
    "Mutant",
    "MutantGenerator",
    "MutantOutcome",
    "MutantReport",
    "MutationStrategy",
    "baseline_detection",
    "evaluate_mutants",
    "mutant_event",
]
