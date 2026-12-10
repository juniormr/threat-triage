"""Matcher basado en el autómata Aho-Corasick.

Aho-Corasick construye un trie con enlaces de fallo a partir de todos los
patrones y después escanea el texto una sola vez. Es el matcher principal para
búsqueda multi-patrón: a diferencia de ejecutar KMP o Rabin-Karp una vez por
patrón, el coste del escaneo no depende del número de patrones.

La construcción clásica completa la función ``goto`` para todo el alfabeto,
lo que permite avanzar en O(1) por carácter. El coste de construcción es
O(sum(|patrones|) * |alfabeto|) y el de escaneo O(n + coincidencias).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from threat_triage.domain.matchers.base import (
    Match,
    PatternMatcher,
    normalize_patterns,
    sort_matches,
)


@dataclass(slots=True)
class _Automaton:
    """Autómata Aho-Corasick construido para un conjunto de patrones.

    Attributes:
        transitions: ``transitions[estado][carácter]`` es el siguiente estado.
        failures: Enlace de fallo de cada estado (el estado raíz falla en sí
            mismo).
        outputs: Patrones que terminan en cada estado, incluidos los heredados
            por enlaces de fallo.
        alphabet: Caracteres presentes en los patrones. Las transiciones se
            completan solo para este alfabeto; cualquier otro carácter vuelve
            al estado raíz.
    """

    transitions: list[dict[str, int]]
    failures: list[int]
    outputs: list[list[str]]
    alphabet: list[str]

    @classmethod
    def build(cls, patterns: list[str]) -> _Automaton:
        """Construye el trie, los enlaces de fallo y la función ``goto``.

        Args:
            patterns: Patrones no vacíos y únicos.

        Returns:
            Autómata listo para escanear texto.
        """

        alphabet = sorted({char for pattern in patterns for char in pattern})
        transitions: list[dict[str, int]] = [{}]
        failures: list[int] = [0]
        outputs: list[list[str]] = [[]]

        for pattern in patterns:
            state = 0
            for char in pattern:
                next_state = transitions[state].get(char)
                if next_state is None:
                    next_state = len(transitions)
                    transitions[state][char] = next_state
                    transitions.append({})
                    failures.append(0)
                    outputs.append([])
                state = next_state
            outputs[state].append(pattern)

        queue: deque[int] = deque()

        for char in alphabet:
            child = transitions[0].get(char)
            if child is None:
                transitions[0][char] = 0
            else:
                failures[child] = 0
                queue.append(child)

        while queue:
            state = queue.popleft()
            outputs[state].extend(outputs[failures[state]])

            for char in alphabet:
                child = transitions[state].get(char)
                if child is None:
                    transitions[state][char] = transitions[failures[state]][char]
                else:
                    failures[child] = transitions[failures[state]][char]
                    queue.append(child)

        return cls(
            transitions=transitions,
            failures=failures,
            outputs=outputs,
            alphabet=alphabet,
        )

    def scan(self, text: str) -> list[Match]:
        """Recorre ``text`` una vez y recoge todas las coincidencias.

        Args:
            text: Texto donde buscar.

        Returns:
            Coincidencias sin ordenar; el llamador aplica el orden canónico.
        """

        matches: list[Match] = []
        state = 0

        for index, char in enumerate(text):
            state = self.transitions[state].get(char, 0)

            for pattern in self.outputs[state]:
                start = index - len(pattern) + 1
                matches.append(
                    Match(
                        pattern=pattern,
                        start=start,
                        end=index + 1,
                        text=pattern,
                    )
                )

        return matches


class AhoCorasickMatcher(PatternMatcher):
    """Búsqueda multi-patrón con el autómata Aho-Corasick.

    El autómata se construye en cada llamada a ``search`` a partir de la lista
    de patrones y luego el texto se escanea una sola vez. Reporta coincidencias
    solapadas y patrones que son sufijo de otro patrón.
    """

    name = "aho_corasick"

    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todos los patrones en ``text`` con Aho-Corasick.

        Args:
            text: Texto donde buscar.
            patterns: Patrones literales, posiblemente solapados entre sí.

        Returns:
            Coincidencias ordenadas por ``(start, end, pattern)``.
        """

        normalized_patterns = normalize_patterns(patterns)
        if not normalized_patterns or not text:
            return []

        automaton = _Automaton.build(normalized_patterns)
        return sort_matches(automaton.scan(text))
