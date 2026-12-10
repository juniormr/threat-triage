"""Matcher basado en el algoritmo Knuth-Morris-Pratt (KMP).

KMP preprocesa cada patrón para construir la tabla de prefijos y sufijos
propios (LPS, *longest proper prefix which is also a suffix*). Gracias a esa
tabla, cuando ocurre un desajuste el algoritmo no retrocede en el texto: salta
a la posición del prefijo más largo que sigue siendo compatible.
"""

from __future__ import annotations

from threat_triage.domain.matchers.base import (
    Match,
    PatternMatcher,
    normalize_patterns,
    sort_matches,
)


class KMPMatcher(PatternMatcher):
    """Implementación de búsqueda de patrones con KMP.

    Complejidad temporal O(n + m) por patrón, donde n es la longitud del texto
    y m la del patrón. La tabla LPS ocupa O(m) memoria adicional. El algoritmo
    es determinista y no depende de funciones hash, por lo que no sufre
    colisiones.
    """

    name = "kmp"

    def build_lps(self, pattern: str) -> list[int]:
        """Construye la tabla LPS para ``pattern``.

        ``lps[i]`` es la longitud del prefijo propio más largo de
        ``pattern[:i+1]`` que también es sufijo de esa misma subcadena. Por
        ejemplo, para ``"ababaca"`` la tabla es ``[0, 0, 1, 2, 3, 0, 1]``.

        La construcción recorre el patrón una sola vez manteniendo dos
        punteros (longitud del prefijo actual y posición escaneada), por lo que
        cuesta O(m) tiempo y O(m) espacio.

        Args:
            pattern: Patrón para el que se calcula la tabla. Si está vacío, la
                tabla también está vacía.

        Returns:
            Lista de enteros de la misma longitud que ``pattern``.
        """

        lps = [0] * len(pattern)
        prefix_length = 0
        index = 1

        while index < len(pattern):
            if pattern[index] == pattern[prefix_length]:
                prefix_length += 1
                lps[index] = prefix_length
                index += 1
            elif prefix_length:
                prefix_length = lps[prefix_length - 1]
            else:
                lps[index] = 0
                index += 1

        return lps

    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todos los patrones en ``text`` usando KMP.

        Para cada patrón se construye su tabla LPS y se escanea el texto con
        dos índices: uno sobre el texto (que nunca retrocede) y otro sobre el
        patrón (que retrocede según LPS). El coste total es O(n + m) por
        patrón y O(k * m) de memoria si se procesan k patrones en secuencia.

        Se reportan coincidencias solapadas, por ejemplo ``"aa"`` en
        ``"aaaa"`` produce tres coincidencias en las posiciones 0, 1 y 2.

        Args:
            text: Texto donde buscar.
            patterns: Patrones literales, posiblemente solapados entre sí.

        Returns:
            Coincidencias ordenadas por ``(start, end, pattern)``.
        """

        matches: list[Match] = []

        for pattern in normalize_patterns(patterns):
            pattern_length = len(pattern)
            if pattern_length > len(text):
                continue

            lps = self.build_lps(pattern)
            matched = 0

            for index, char in enumerate(text):
                while matched and char != pattern[matched]:
                    matched = lps[matched - 1]

                if char == pattern[matched]:
                    matched += 1

                if matched == pattern_length:
                    start = index - pattern_length + 1
                    matches.append(
                        Match(
                            pattern=pattern,
                            start=start,
                            end=index + 1,
                            text=pattern,
                        )
                    )
                    matched = lps[matched - 1]

        return sort_matches(matches)
