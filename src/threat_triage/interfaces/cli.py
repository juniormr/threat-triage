"""Interfaz de línea de comandos basada en Typer.

Los comandos son el contrato operativo del motor. ``scan`` implementa el
pipeline determinista de la Fase 2; el resto de comandos expone la superficie
completa y falla de forma explícita hasta que se implemente su fase.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import typer

from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.adapters.rules import RuleCatalogError, load_rules
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.matchers.aho_corasick import AhoCorasickMatcher
from threat_triage.domain.matchers.base import PatternMatcher
from threat_triage.domain.matchers.kmp import KMPMatcher
from threat_triage.domain.matchers.rabin_karp import RabinKarpMatcher

app = typer.Typer(
    name="threat-triage",
    help="Motor de triaje verificable con KMP, Rabin-Karp, Aho-Corasick e IA auditable.",
    no_args_is_help=True,
    add_completion=False,
)

_MATCHERS: dict[str, Callable[[], PatternMatcher]] = {
    "kmp": KMPMatcher,
    "rabin_karp": RabinKarpMatcher,
    "aho_corasick": AhoCorasickMatcher,
}


def _build_matcher(name: str) -> PatternMatcher:
    """Instancia el matcher solicitado por la CLI.

    Args:
        name: Identificador del algoritmo (``kmp``, ``rabin_karp`` o
            ``aho_corasick``).

    Returns:
        Matcher listo para usarse.

    Raises:
        typer.BadParameter: Si el identificador no corresponde a un matcher.
    """

    factory = _MATCHERS.get(name.lower())
    if factory is None:
        raise typer.BadParameter(
            f"Matcher desconocido: {name}. Usa kmp, rabin_karp o aho_corasick."
        )
    return factory()


@app.command()
def scan(
    input_path: Annotated[
        Path,
        typer.Option(
            "--input",
            "-i",
            exists=True,
            dir_okay=False,
            readable=True,
            help="Archivo de logs a escanear (nginx combined format).",
        ),
    ],
    rules: Annotated[
        Path,
        typer.Option(
            "--rules",
            "-r",
            exists=True,
            dir_okay=False,
            readable=True,
            help="Catálogo YAML de reglas de detección.",
        ),
    ] = Path("rules/signatures.yaml"),
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            dir_okay=False,
            help="Archivo JSON donde se guardan los hallazgos.",
        ),
    ] = Path("report.json"),
    matcher: Annotated[
        str,
        typer.Option(
            "--matcher",
            "-m",
            help="Algoritmo de búsqueda: kmp | rabin_karp | aho_corasick.",
        ),
    ] = "aho_corasick",
) -> None:
    """Escanea logs y genera hallazgos deterministas en JSON."""

    try:
        catalog = load_rules(rules)
        events = IngestService(NginxParser()).read_logs(input_path)
    except (RuleCatalogError, OSError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    detector = SignatureDetector(catalog, matcher=_build_matcher(matcher))
    findings = DetectService(detector).detect(events)

    payload = json.dumps(
        [finding.model_dump(mode="json") for finding in findings],
        indent=2,
        ensure_ascii=False,
    )
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + "\n", encoding="utf-8")
    except OSError as exc:
        typer.echo(f"Error al escribir {output}: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"{len(events)} eventos procesados, {len(findings)} hallazgos encontrados.")
    typer.echo(f"Resultados guardados en {output}")


@app.command()
def triage(
    finding_id: Annotated[
        str,
        typer.Argument(help="Identificador del hallazgo a triar."),
    ],
    provider: Annotated[
        str,
        typer.Option("--provider", "-p", help="Proveedor: openai_compat | ollama | mock."),
    ] = "mock",
    model: Annotated[
        str | None,
        typer.Option("--model", help="Modelo a usar (sobrescribe la configuración)."),
    ] = None,
) -> None:
    """Solicita un triaje LLM y verifica sus claims.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 3.
    """

    raise NotImplementedError("El comando 'triage' se implementará en la Fase 3.")


@app.command()
def verify(
    finding_id: Annotated[
        str,
        typer.Argument(help="Identificador del hallazgo cuyo triaje se verificará."),
    ],
    db: Annotated[
        Path,
        typer.Option("--db", help="Ruta a la base de datos SQLite."),
    ] = Path("data/threat_triage.db"),
) -> None:
    """Verifica de forma determinista los claims de un triaje guardado.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 3.
    """

    raise NotImplementedError("El comando 'verify' se implementará en la Fase 3.")


@app.command()
def report(
    format: Annotated[
        str,
        typer.Option("--format", "-f", help="Formato de salida: json | markdown."),
    ] = "markdown",
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Archivo de salida (por defecto, stdout)."),
    ] = None,
) -> None:
    """Genera un reporte agregado de hallazgos y decisiones.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 3.
    """

    raise NotImplementedError("El comando 'report' se implementará en la Fase 3.")


@app.command()
def bench(
    matcher: Annotated[
        str,
        typer.Option(
            "--matcher",
            "-m",
            help="Algoritmo a medir: kmp | rabin_karp | aho_corasick | all.",
        ),
    ] = "all",
    size: Annotated[
        int,
        typer.Option("--size", "-s", help="Longitud del texto sintético de entrada."),
    ] = 100_000,
) -> None:
    """Ejecuta benchmarks comparativos entre KMP, Rabin-Karp y Aho-Corasick.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 1.
    """

    raise NotImplementedError("El comando 'bench' se implementará en la Fase 1.")


def main() -> None:
    """Punto de entrada instalado como script ``threat-triage``."""

    app()


if __name__ == "__main__":
    main()
