"""Interfaz de línea de comandos basada en Typer.

Los comandos son el contrato operativo del motor. En esta fase exponen la
superficie completa con stubs: `--help` funciona y cada comando falla de forma
explícita hasta que se implemente la fase correspondiente.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(
    name="threat-triage",
    help="Motor de triaje verificable con KMP, Rabin-Karp, Aho-Corasick e IA auditable.",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def scan(
    log_file: Annotated[
        Path,
        typer.Argument(help="Archivo de logs a escanear (nginx combined format)."),
    ],
    rules: Annotated[
        Path,
        typer.Option("--rules", "-r", help="Catálogo YAML de reglas de detección."),
    ] = Path("rules/signatures.yaml"),
    matcher: Annotated[
        str,
        typer.Option(
            "--matcher",
            "-m",
            help="Algoritmo de búsqueda: kmp | rabin_karp | aho_corasick.",
        ),
    ] = "kmp",
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Archivo JSON de salida (opcional)."),
    ] = None,
) -> None:
    """Escanea logs y genera hallazgos deterministas.

    Raises:
        NotImplementedError: La implementación corresponde a la Fase 2.
    """

    raise NotImplementedError("El comando 'scan' se implementará en la Fase 2.")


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
