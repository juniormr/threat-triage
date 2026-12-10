"""Pruebas diferenciales entre los matchers.

KMP se usa como oráculo porque su tabla LPS garantiza corrección sin depender
de hashes ni de una construcción multi-patrón. Aho-Corasick y Rabin-Karp deben
producir exactamente la misma lista de coincidencias, incluido el orden.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from threat_triage.domain.matchers import (
    AhoCorasickMatcher,
    KMPMatcher,
    Match,
    RabinKarpMatcher,
)

pytestmark = pytest.mark.differential

PRINTABLE_ASCII = st.characters(min_codepoint=32, max_codepoint=126)
TEXT_STRATEGY = st.text(alphabet=PRINTABLE_ASCII, max_size=200)
PATTERN_LIST_STRATEGY = st.lists(
    st.text(alphabet=PRINTABLE_ASCII, max_size=8),
    max_size=12,
)


def assert_valid_matches(text: str, matches: list[Match]) -> None:
    """Comprueba los invariantes comunes de una lista de coincidencias."""

    for match in matches:
        assert 0 <= match.start < match.end <= len(text)
        assert match.text == text[match.start : match.end]
        assert match.pattern == match.text

    assert matches == sorted(
        matches,
        key=lambda match: (match.start, match.end, match.pattern),
    )
    assert len(matches) == len(set(matches))


@settings(max_examples=200, deadline=None)
@given(text=TEXT_STRATEGY, patterns=PATTERN_LIST_STRATEGY)
def test_aho_corasick_agrees_with_kmp(text: str, patterns: list[str]) -> None:
    """Aho-Corasick y KMP encuentran exactamente las mismas coincidencias."""

    expected = KMPMatcher().search(text, patterns)
    actual = AhoCorasickMatcher().search(text, patterns)

    assert actual == expected
    assert_valid_matches(text, actual)


@settings(max_examples=200, deadline=None)
@given(text=TEXT_STRATEGY, patterns=PATTERN_LIST_STRATEGY)
def test_rabin_karp_agrees_with_kmp(text: str, patterns: list[str]) -> None:
    """Rabin-Karp y KMP encuentran exactamente las mismas coincidencias."""

    expected = KMPMatcher().search(text, patterns)
    actual = RabinKarpMatcher().search(text, patterns)

    assert actual == expected
    assert_valid_matches(text, actual)


@settings(max_examples=100, deadline=None)
@given(text=TEXT_STRATEGY, patterns=PATTERN_LIST_STRATEGY)
def test_rabin_karp_with_collisions_agrees_with_kmp(
    text: str,
    patterns: list[str],
) -> None:
    """La corrección se mantiene cuando todas las ventanas colisionan."""

    expected = KMPMatcher().search(text, patterns)
    actual = RabinKarpMatcher(base=1, modulus=1).search(text, patterns)

    assert actual == expected
    assert_valid_matches(text, actual)


@settings(max_examples=50, deadline=None)
@given(patterns=PATTERN_LIST_STRATEGY)
def test_all_matchers_agree_on_empty_text(patterns: list[str]) -> None:
    """Con texto vacío, los tres matchers devuelven una lista vacía."""

    assert KMPMatcher().search("", patterns) == []
    assert RabinKarpMatcher().search("", patterns) == []
    assert AhoCorasickMatcher().search("", patterns) == []
