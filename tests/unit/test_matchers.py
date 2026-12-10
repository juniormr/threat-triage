"""Pruebas unitarias de los tres matchers de búsqueda de patrones."""

from __future__ import annotations

import pytest

from threat_triage.domain.matchers import (
    AhoCorasickMatcher,
    KMPMatcher,
    Match,
    PatternMatcher,
    RabinKarpMatcher,
)

MATCHERS: tuple[PatternMatcher, ...] = (
    KMPMatcher(),
    RabinKarpMatcher(),
    AhoCorasickMatcher(),
)
MATCHER_IDS = ("kmp", "rabin-karp", "aho-corasick")


def make_match(pattern: str, start: int) -> Match:
    """Construye la coincidencia esperada para ``pattern`` en ``start``."""

    return Match(
        pattern=pattern,
        start=start,
        end=start + len(pattern),
        text=pattern,
    )


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_match_at_start(matcher: PatternMatcher) -> None:
    """Un patrón al inicio del texto se reporta en la posición cero."""

    assert matcher.search("hello world", ["hello"]) == [make_match("hello", 0)]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_match_at_end(matcher: PatternMatcher) -> None:
    """Un patrón al final del texto se reporta con sus índices correctos."""

    assert matcher.search("hello world", ["world"]) == [make_match("world", 6)]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_match_in_middle(matcher: PatternMatcher) -> None:
    """Un patrón en el medio se reporta con el desplazamiento correcto."""

    assert matcher.search("hello world", ["lo wo"]) == [make_match("lo wo", 3)]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_multiple_occurrences(matcher: PatternMatcher) -> None:
    """Se reportan todas las apariciones, no solo la primera."""

    assert matcher.search("ababab", ["ab"]) == [
        make_match("ab", 0),
        make_match("ab", 2),
        make_match("ab", 4),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_overlapping_occurrences(matcher: PatternMatcher) -> None:
    """Las coincidencias solapadas del mismo patrón se reportan todas."""

    assert matcher.search("aaaa", ["aa"]) == [
        make_match("aa", 0),
        make_match("aa", 1),
        make_match("aa", 2),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_overlapping_patterns(matcher: PatternMatcher) -> None:
    """Patrones de distinta longitud se ordenan por inicio y longitud."""

    assert matcher.search("aaaa", ["aa", "aaa"]) == [
        make_match("aa", 0),
        make_match("aaa", 0),
        make_match("aa", 1),
        make_match("aaa", 1),
        make_match("aa", 2),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_multiple_patterns_and_suffixes(matcher: PatternMatcher) -> None:
    """Se encuentran varios patrones, incluidos los que son sufijo de otro."""

    assert matcher.search("ushers", ["he", "she", "his", "hers"]) == [
        make_match("she", 1),
        make_match("he", 2),
        make_match("hers", 2),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_multiple_patterns_in_text_order(matcher: PatternMatcher) -> None:
    """La salida de varios patrones respeta el orden de aparición."""

    assert matcher.search("the quick brown fox", ["quick", "fox", "the"]) == [
        make_match("the", 0),
        make_match("quick", 4),
        make_match("fox", 16),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_not_found(matcher: PatternMatcher) -> None:
    """Un patrón ausente produce una lista vacía."""

    assert matcher.search("hello world", ["xyz"]) == []


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_empty_text(matcher: PatternMatcher) -> None:
    """Un texto vacío no puede contener un patrón no vacío."""

    assert matcher.search("", ["a"]) == []
    assert matcher.search("", [""]) == []


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_empty_pattern_is_ignored(matcher: PatternMatcher) -> None:
    """Los patrones vacíos se ignoran en lugar de coincidir en cada posición."""

    assert matcher.search("abc", [""]) == []
    assert matcher.search("abc", ["", "b"]) == [make_match("b", 1)]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_empty_pattern_list(matcher: PatternMatcher) -> None:
    """Una lista vacía de patrones produce una lista vacía de coincidencias."""

    assert matcher.search("abc", []) == []


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_duplicate_patterns_are_deduplicated(matcher: PatternMatcher) -> None:
    """Un patrón repetido no duplica los hallazgos."""

    assert matcher.search("aba", ["a", "a"]) == [
        make_match("a", 0),
        make_match("a", 2),
    ]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_pattern_longer_than_text(matcher: PatternMatcher) -> None:
    """Un patrón más largo que el texto no produce coincidencias."""

    assert matcher.search("ab", ["abc"]) == []


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_search_is_case_sensitive(matcher: PatternMatcher) -> None:
    """La búsqueda es literal y distingue mayúsculas de minúsculas."""

    assert matcher.search("ABC", ["abc"]) == []
    assert matcher.search("ABC", ["ABC"]) == [make_match("ABC", 0)]


@pytest.mark.parametrize("matcher", MATCHERS, ids=MATCHER_IDS)
def test_unicode_text(matcher: PatternMatcher) -> None:
    """Los índices son posiciones de caracteres Unicode, no de bytes."""

    assert matcher.search("año ñandú", ["ño", "andú"]) == [
        make_match("ño", 1),
        make_match("andú", 5),
    ]


@pytest.mark.parametrize(
    ("matcher", "expected_name"),
    [
        (KMPMatcher(), "kmp"),
        (RabinKarpMatcher(), "rabin_karp"),
        (AhoCorasickMatcher(), "aho_corasick"),
    ],
)
def test_matcher_name(matcher: PatternMatcher, expected_name: str) -> None:
    """Cada implementación declara el identificador usado en los hallazgos."""

    assert matcher.name == expected_name


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("ababaca", [0, 0, 1, 2, 3, 0, 1]),
        ("aaaa", [0, 1, 2, 3]),
        ("abc", [0, 0, 0]),
        ("a", [0]),
        ("", []),
    ],
)
def test_kmp_build_lps(pattern: str, expected: list[int]) -> None:
    """La tabla LPS coincide con los valores clásicos del algoritmo."""

    assert KMPMatcher().build_lps(pattern) == expected


def test_rabin_karp_hash_is_polynomial() -> None:
    """El hash usa la definición polinómica documentada."""

    matcher = RabinKarpMatcher()
    assert matcher.hash("") == 0
    assert matcher.hash("abc") == 6_382_179
    assert 0 <= matcher.hash("texto con acentos: año") < matcher.modulus


def test_rabin_karp_handles_hash_collisions() -> None:
    """Un módulo trivial fuerza colisiones y la verificación las resuelve."""

    matcher = RabinKarpMatcher(base=1, modulus=1)

    assert matcher.search("abab", ["ab", "ba"]) == [
        make_match("ab", 0),
        make_match("ba", 1),
        make_match("ab", 2),
    ]
