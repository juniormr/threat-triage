"""Matcher basado en el algoritmo Knuth-Morris-Pratt (KMP).

KMP preprocesa cada patrón para construir la tabla de prefijos y sufijos
propios (LPS, *longest proper prefix which is also a suffix*). Gracias a esa
tabla, cuando ocurre un desajuste el algoritmo no retrocede en el texto: salta
a la posición del prefijo más largo que sigue siendo compatible.
"""

from __future__ import annotations

from threat_triage.domain.matchers.base import Match, PatternMatcher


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
            pattern: Patrón no vacío para el que se calcula la tabla.

        Returns:
            Lista de enteros de la misma longitud que ``pattern``.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 1.
        """

        raise NotImplementedError("KMPMatcher.build_lps se implementará en la Fase 1.")

    def search(self, text: str, patterns: list[str]) -> list[Match]:
        """Busca todos los patrones en ``text`` usando KMP.

        Para cada patrón se construye su tabla LPS y se escanea el texto con
        dos índices: uno sobre el texto (que nunca retrocede) y otro sobre el
        patrón (que retrocede según LPS). El coste total es O(n + m) por
        patrón y O(k * m) de memoria si se procesan k patrones en secuencia.

        Deben reportarse coincidencias solapadas, por ejemplo ``"aa"`` en
        ``"aaaa"`` produce tres coincidencias en las posiciones 0, 1 y 2.

        Args:
            text: Texto donde buscar.
            patterns: Patrones literales, posiblemente solapados entre sí.

        Returns:
            Coincidencias ordenadas por posición de inicio ascendente.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 1.
        """

        raise NotImplementedError("KMPMatcher.search se implementará en la Fase 1.")
