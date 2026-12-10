"""Puerto abstracto para los algoritmos de búsqueda de patrones.

El contrato es deliberadamente pequeño: dado un texto y una lista de patrones
literales, devolver todas las coincidencias con su posición. Esto permite
intercambiar KMP y Rabin-Karp sin cambiar a los consumidores y habilita pruebas
diferenciales entre implementaciones.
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


class PatternMatcher(ABC):
    """Contrato común para los motores de búsqueda de patrones.

    Implementaciones concretas deben encontrar todas las apariciones de cada
    patrón dentro de ``text``, incluidas las solapadas, y devolverlas en orden
    de posición ascendente. El comportamiento ante patrones vacíos debe
    documentarse y probarse explícitamente.

    Complejidad esperada:
        - KMP: O(n + m) por patrón, donde n es la longitud del texto y m la
          del patrón, con O(m) de memoria auxiliar para el LPS.
        - Rabin-Karp: O(n + m) esperado por patrón, O(n * m) en el peor caso
          cuando todas las ventanas colisionan y es necesario comparar.
    """

    name: MatcherName

    @abstractmethod
    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todas las apariciones de ``patterns`` dentro de ``text``.

        Args:
            text: Texto de entrada (por ejemplo, la línea cruda de un log).
            patterns: Patrones literales que se desean localizar.

        Returns:
            Lista de coincidencias ordenadas por ``start`` ascendente. Si no
            hay coincidencias, devuelve una lista vacía.
        """

        raise NotImplementedError
