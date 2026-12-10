"""Interfaz de línea de comandos basada en Typer.

Los comandos son el contrato operativo del motor. ``scan`` implementa el
pipeline determinista de la Fase 2 y ``triage`` cierra el ciclo verificable de
la Fase 3. Los comandos restantes fallan de forma explícita hasta que se
implemente su fase.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from threat_triage.adapters.llm.base import LLMProvider, LLMProviderError
from threat_triage.adapters.llm.mock import MockProvider
from threat_triage.adapters.llm.ollama import OllamaProvider
from threat_triage.adapters.llm.openai_compat import OpenAICompatProvider
from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.adapters.rules import RuleCatalogError, load_rules
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.application.triage import TriageService
from threat_triage.config import LLMProviderName, get_settings
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.domain.matchers.aho_corasick import AhoCorasickMatcher
from threat_triage.domain.matchers.base import PatternMatcher
from threat_triage.domain.matchers.kmp import KMPMatcher
from threat_triage.domain.matchers.rabin_karp import RabinKarpMatcher
from threat_triage.domain.models import Decision, Event, Finding
from threat_triage.domain.verifier import ClaimVerifier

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
    input_path: Annotated[
        Path,
        typer.Option(
            "--input",
            "-i",
            exists=True,
            dir_okay=False,
            readable=True,
            help="Reporte JSON generado por el comando scan.",
        ),
    ],
    provider: Annotated[
        str,
        typer.Option("--provider", "-p", help="Proveedor: openai_compat | ollama | mock."),
    ] = "mock",
    model: Annotated[
        str | None,
        typer.Option("--model", help="Modelo a usar (sobrescribe la configuración)."),
    ] = None,
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            dir_okay=False,
            help="Archivo JSON donde se guardan los hallazgos triados.",
        ),
    ] = Path("triage.json"),
    logs: Annotated[
        Path | None,
        typer.Option(
            "--logs",
            exists=True,
            dir_okay=False,
            readable=True,
            help=(
                "Log original opcional. Si se omite, cada evento se reconstruye "
                "con la evidencia del reporte."
            ),
        ),
    ] = None,
) -> None:
    """Solicita un triaje LLM, verifica sus claims y decide."""

    try:
        findings = _load_findings(input_path)
        events_by_id = _load_events(logs)
        llm = _build_triage_provider(provider, model)
    except (OSError, ValueError, ValidationError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    service = TriageService(provider=llm, verifier=ClaimVerifier())
    total_verified = 0
    total_rejected = 0
    decision_counts: dict[Decision, int] = {decision: 0 for decision in Decision}

    for finding in findings:
        event = events_by_id.get(finding.event_id) or _synthetic_event(finding)
        try:
            _, claims, decision = service.triage(finding, event, llm)
        except LLMProviderError as exc:
            typer.echo(f"Error del proveedor LLM: {exc}", err=True)
            raise typer.Exit(code=1) from exc

        verified = sum(1 for claim in claims if claim.verified)
        rejected = len(claims) - verified
        total_verified += verified
        total_rejected += rejected
        decision_counts[decision] += 1
        typer.echo(
            f"- {finding.id}: {decision.value} "
            f"({verified} claims verificados, {rejected} rechazados)"
        )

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

    decisions = ", ".join(
        f"{decision.value}={count}" for decision, count in decision_counts.items() if count
    )
    typer.echo(
        f"Claims verificados: {total_verified}; rechazados: {total_rejected}. "
        f"Decisiones: {decisions or 'ninguna'}."
    )
    typer.echo(f"Resultados guardados en {output}")


def _load_findings(path: Path) -> list[Finding]:
    """Carga y valida el reporte JSON producido por ``scan``.

    Se acepta tanto una lista de hallazgos como un objeto con la clave
    ``findings`` para no acoplar la CLI a un único formato de reporte.
    """

    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("findings", [])

    if not isinstance(data, list):
        raise ValueError(f"{path} no contiene una lista de hallazgos.")

    return [Finding.model_validate(item) for item in data]


def _load_events(path: Path | None) -> dict[str, Event]:
    """Carga los eventos del log original, si se proporcionó."""

    if path is None:
        return {}
    events = IngestService(NginxParser()).read_logs(path)
    return {event.id: event for event in events}


def _synthetic_event(finding: Finding) -> Event:
    """Reconstruye un evento mínimo cuando solo se dispone del reporte.

    El reporte de ``scan`` conserva la evidencia, pero no la línea cruda
    completa. Usar la evidencia como ``raw`` permite verificar citas contra lo
    que el reporte sí demuestra; para una auditoría completa debe pasarse
    ``--logs`` con el archivo original.
    """

    return Event(
        id=finding.event_id,
        timestamp=datetime(1970, 1, 1, tzinfo=UTC),
        ip="0.0.0.0",
        method="GET",
        path="",
        query={},
        body=None,
        headers={},
        raw=finding.evidence,
        source="report",
    )


def _build_triage_provider(name: str, model: str | None) -> LLMProvider:
    """Instancia el proveedor de triaje solicitado por la CLI."""

    normalized = name.lower()
    settings = get_settings()

    if normalized == LLMProviderName.MOCK.value:
        return MockProvider.demo()

    if normalized == LLMProviderName.OPENAI_COMPAT.value:
        api_key = settings.llm_api_key.get_secret_value()
        if not api_key:
            raise ValueError("LLM_API_KEY no está configurada para el proveedor openai_compat.")
        return OpenAICompatProvider(
            base_url=settings.llm_base_url,
            api_key=api_key,
            model=model or settings.llm_model,
        )

    if normalized == LLMProviderName.OLLAMA.value:
        return OllamaProvider(model=model or settings.llm_model)

    raise ValueError(f"Proveedor desconocido: {name}. Usa openai_compat, ollama o mock.")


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
