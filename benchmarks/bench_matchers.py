"""Benchmark comparativo de KMP, Rabin-Karp y Aho-Corasick.

El script genera textos sinteticos de 10^3, 10^4, 10^5 y 10^6 caracteres y
prueba cada matcher con 1, 10 y 50 patrones simultaneos. Antes de medir,
verifica que las tres implementaciones producen exactamente las mismas
coincidencias; un benchmark sobre resultados distintos no seria comparable.

Uso:
    python benchmarks/bench_matchers.py
    python benchmarks/bench_matchers.py --quick
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from threat_triage.domain.matchers import (  # noqa: E402
    AhoCorasickMatcher,
    KMPMatcher,
    Match,
    PatternMatcher,
    RabinKarpMatcher,
)

ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 /?=&.-_"
SIZES = (1_000, 10_000, 100_000, 1_000_000)
PATTERN_COUNTS = (1, 10, 50)
MATCHERS: tuple[tuple[str, PatternMatcher], ...] = (
    ("KMP", KMPMatcher()),
    ("Rabin-Karp", RabinKarpMatcher()),
    ("Aho-Corasick", AhoCorasickMatcher()),
)


def make_text(rng: random.Random, size: int) -> str:
    """Genera un texto aleatorio reproducible del tamano solicitado."""

    return "".join(rng.choice(ALPHABET) for _ in range(size))


def make_patterns(rng: random.Random, text: str, count: int) -> list[str]:
    """Extrae ``count`` subcadenas unicas del texto como patrones."""

    patterns: list[str] = []
    seen: set[str] = set()

    while len(patterns) < count:
        length = rng.randint(4, 12)
        start = rng.randint(0, len(text) - length)
        pattern = text[start : start + length]
        if pattern not in seen:
            seen.add(pattern)
            patterns.append(pattern)

    return patterns


def measure(
    matcher: PatternMatcher,
    text: str,
    patterns: list[str],
    repetitions: int,
) -> tuple[float, list[Match]]:
    """Mide el tiempo medio de una busqueda y devuelve sus coincidencias."""

    started = time.perf_counter()
    matches: list[Match] = []

    for _ in range(repetitions):
        matches = matcher.search(text, patterns)

    elapsed = time.perf_counter() - started
    return elapsed / repetitions, matches


def repetitions_for(size: int) -> int:
    """Reduce las repeticiones en textos grandes para acotar el coste."""

    if size <= 1_000:
        return 5
    if size <= 10_000:
        return 3
    if size <= 100_000:
        return 2
    return 1


def main() -> None:
    """Ejecuta la matriz de benchmarks e imprime una tabla por consola."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=2026, help="Semilla aleatoria.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Ejecuta solo los tamanos de 10^3 y 10^4 caracteres.",
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    sizes = SIZES[:2] if args.quick else SIZES

    warmup_text = "warmup " * 100
    for _, matcher in MATCHERS:
        matcher.search(warmup_text, ["warmup", "up"])

    print("Benchmark de matchers: KMP vs Rabin-Karp vs Aho-Corasick")
    print(f"Semilla: {args.seed} | Patrones: {PATTERN_COUNTS}")
    print("-" * 92)
    print(
        f"{'Texto':>10} {'Patrones':>9} {'KMP (ms)':>12} {'RK (ms)':>12} "
        f"{'AC (ms)':>12} {'Matches':>8}"
    )
    print("-" * 92)

    for size in sizes:
        text = make_text(rng, size)

        for pattern_count in PATTERN_COUNTS:
            patterns = make_patterns(rng, text, pattern_count)
            repetitions = repetitions_for(size)
            timings: dict[str, float] = {}
            results: dict[str, list[Match]] = {}

            for label, matcher in MATCHERS:
                elapsed, matches = measure(matcher, text, patterns, repetitions)
                timings[label] = elapsed * 1_000
                results[label] = matches

            kmp_matches = results["KMP"]
            if results["Rabin-Karp"] != kmp_matches or results["Aho-Corasick"] != kmp_matches:
                raise RuntimeError(
                    f"Los matchers discrepan para texto={size}, patrones={pattern_count}"
                )

            print(
                f"{size:>10} {pattern_count:>9} "
                f"{timings['KMP']:>12.3f} {timings['Rabin-Karp']:>12.3f} "
                f"{timings['Aho-Corasick']:>12.3f} {len(kmp_matches):>8}"
            )

    print("-" * 92)
    print("Tiempos medios por busqueda. RK = Rabin-Karp, AC = Aho-Corasick.")


if __name__ == "__main__":
    main()
