"""Pruebas de robustez de las reglas con mutantes de SQLi y XSS.

El test no falla cuando un mutante evade el detector: el objetivo es medir y
publicar la tasa de falsos negativos, no exigir que un matcher literal detecte
ofuscaciones que cambian los bytes del patrón. La línea base sin mutar sí se
comprueba para asegurar que el arnés de evaluación funciona.
"""

from __future__ import annotations

from pathlib import Path

from tests.mutants.generator import (
    MutantGenerator,
    baseline_detection,
    evaluate_mutants,
)

from threat_triage.adapters.rules import load_rules
from threat_triage.domain.models import RuleCategory

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "signatures.yaml"
MUTANTS_PER_CATEGORY = 100


def test_mutation_report_for_sqli_and_xss() -> None:
    """Genera 100 mutantes por categoría y reporta cuántos escapan."""

    rules = load_rules(RULES)
    generator = MutantGenerator(rules, seed=2026)
    mutants = generator.generate(RuleCategory.SQLI, MUTANTS_PER_CATEGORY)
    mutants += generator.generate(RuleCategory.XSS, MUTANTS_PER_CATEGORY)

    report = evaluate_mutants(rules, mutants)
    baseline_detected, baseline_total = baseline_detection(rules)

    print(report.render())
    print(f"Línea base sin mutar: {baseline_detected}/{baseline_total} patrones detectados")

    assert report.total == 2 * MUTANTS_PER_CATEGORY
    assert baseline_detected == baseline_total

    # Los escapes son el hallazgo experimental, no un fallo del test. El
    # reporte impreso arriba documenta la tasa por categoría y estrategia.
