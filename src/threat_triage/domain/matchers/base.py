"""Puerto abstracto para los algoritmos de búsqueda de patrones.

El contrato es deliberadamente pequeño: dado un texto y una lista de patrones
literales, devolver todas las coincidencias con su posición. Esto permite
intercambiar KMP, Rabin-Karp y Aho-Corasick sin cambiar a los consumidores y
habilita pruebas diferenciales entre implementaciones.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from threat_triage.domain.models import MatcherName


@dataclass(frozen=True, slots=True)
class Match:
    """Coincidencia literal encontrada dentro de un texto.

    Attributes:
        pattern: Patrón que produjo la coincidencia.
        start: Índice inclusivo del inicio en el texto.
        end: Índice exclusivo del final en el texto.
        text: Subcadena coincidente (``text[start:end]``).
    """

    pattern: str
    start: int
    end: int
    text: str


def normalize_patterns(patterns: list[str]) -> list[str]:
    """Normaliza la lista de patrones según el contrato del matcher.

    Se descartan los patrones vacíos y los duplicados, preservando el orden de
    la primera aparición. Un patrón vacío coincidiría en todas las posiciones
    del texto y no aporta evidencia útil para el triaje; los duplicados solo
    generarían hallazgos repetidos.

    Args:
        patterns: Patrones literales recibidos por el matcher.

    Returns:
        Patrones no vacíos y únicos, en su orden original.
    """

    return list(dict.fromkeys(pattern for pattern in patterns if pattern))


def sort_matches(matches: list[Match]) -> list[Match]:
    """Ordena las coincidencias de forma canónica.

    El orden es ``(start, end, pattern)``. Ordenar solo por ``start`` deja
    empates sin resolver cuando varios patrones comienzan en la misma posición,
    lo que impide comparar exactamente las salidas de dos matchers.

    Args:
        matches: Coincidencias producidas por un matcher.

    Returns:
        La misma lista, ordenada en sitio.
    """

    matches.sort(key=lambda match: (match.start, match.end, match.pattern))
    return matches


class PatternMatcher(ABC):
    """Contrato común para los motores de búsqueda de patrones.

    Implementaciones concretas deben encontrar todas las apariciones de cada
    patrón dentro de ``text``, incluidas las solapadas. Los patrones vacíos se
    ignoran y los duplicados se procesan una sola vez. Las coincidencias se
    devuelven ordenadas por ``(start, end, pattern)``.

    Complejidad esperada:
        - KMP: O(n + m) por patrón, donde n es la longitud del texto y m la
          del patrón, con O(m) de memoria auxiliar para el LPS.
        - Rabin-Karp: O(n + m) esperado por patrón, O(n * m) en el peor caso
          cuando todas las ventanas colisionan y es necesario comparar.
        - Aho-Corasick: O(sum(|p|) * |alfabeto|) para construir el autómata y
          O(n + coincidencias) para escanear el texto una sola vez.
    """

    name: MatcherName

    @abstractmethod
    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todas las apariciones de ``patterns`` dentro de ``text``.

        Args:
            text: Texto de entrada (por ejemplo, la línea cruda de un log).
            patterns: Patrones literales que se desean localizar.

        Returns:
            Lista de coincidencias ordenadas por ``(start, end, pattern)``. Si
            no hay coincidencias, devuelve una lista vacía.
        """

        ...
