"""Matcher basado en Rabin-Karp con rolling hash.

Rabin-Karp compara hashes de ventanas de texto del mismo tamaño que el patrón.
El hash de la ventana siguiente se actualiza en O(1) eliminando el carácter que
sale y añadiendo el que entra (rolling hash), lo que da O(n + m) esperado por
patrón. Las colisiones de hash se resuelven comparando la ventana con el patrón
carácter a carácter.
"""

from __future__ import annotations

from threat_triage.domain.matchers.base import (
    Match,
    PatternMatcher,
    normalize_patterns,
    sort_matches,
)


class RabinKarpMatcher(PatternMatcher):
    """Búsqueda de patrones con hash rodante y verificación de colisiones.

    El módulo debe ser primo y suficientemente grande para reducir colisiones.
    Aun así, la corrección no puede depender del hash: toda ventana cuyo hash
    coincida debe compararse con el patrón antes de reportar un match.
    """

    name = "rabin_karp"

    def __init__(self, base: int = 256, modulus: int = 1_000_000_007) -> None:
        """Inicializa los parámetros del hash rodante.

        Args:
            base: Base del polinomio de hash (habitualmente 256 para bytes).
            modulus: Número primo usado para mantener el hash acotado.
        """

        self.base = base
        self.modulus = modulus

    def hash(self, text: str) -> int:
        """Calcula el hash polinómico de ``text``.

        El hash se define como
        ``sum(ord(c) * base**(len(text)-1-i)) mod modulus``. Para ventanas de
        igual longitud, este valor puede actualizarse en O(1) al desplazarse.

        Args:
            text: Cadena a hashear.

        Returns:
            Entero en ``[0, modulus)``.
        """

        value = 0
        for char in text:
            value = (value * self.base + ord(char)) % self.modulus
        return value

    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todos los patrones en ``text`` con Rabin-Karp.

        Se agrupan los patrones por longitud para reutilizar el hash rodante de
        cada tamaño de ventana. Cuando el hash de una ventana coincide con el de
        algún patrón, se compara la subcadena completa para descartar
        colisiones. La complejidad esperada es O(n + m) por patrón; el peor caso
        es O(n * m) si todas las ventanas colisionan.

        Se reportan coincidencias solapadas y se ordenan por
        ``(start, end, pattern)``.

        Args:
            text: Texto donde buscar.
            patterns: Patrones literales, posiblemente de distinta longitud.

        Returns:
            Coincidencias ordenadas por ``(start, end, pattern)``.
        """

        matches: list[Match] = []
        text_length = len(text)
        patterns_by_length: dict[int, list[str]] = {}

        for pattern in normalize_patterns(patterns):
            patterns_by_length.setdefault(len(pattern), []).append(pattern)

        for pattern_length, same_length_patterns in patterns_by_length.items():
            if pattern_length > text_length:
                continue

            high_power = pow(self.base, pattern_length - 1, self.modulus)
            patterns_by_hash: dict[int, list[str]] = {}

            for pattern in same_length_patterns:
                patterns_by_hash.setdefault(self.hash(pattern), []).append(pattern)

            window_hash = self.hash(text[:pattern_length])

            for start in range(text_length - pattern_length + 1):
                for pattern in patterns_by_hash.get(window_hash, []):
                    if text[start : start + pattern_length] == pattern:
                        matches.append(
                            Match(
                                pattern=pattern,
                                start=start,
                                end=start + pattern_length,
                                text=pattern,
                            )
                        )

                if start < text_length - pattern_length:
                    outgoing = ord(text[start])
                    incoming = ord(text[start + pattern_length])
                    window_hash = (
                        (window_hash - outgoing * high_power) * self.base + incoming
                    ) % self.modulus

        return sort_matches(matches)
