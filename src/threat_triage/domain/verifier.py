"""Verificador determinista de afirmaciones producidas por un LLM.

Principio rector: **el LLM propone, el verificador decide**. Cada cita que el
modelo usa como evidencia debe existir literalmente en el evento que referencia.
Si una cita no puede comprobarse, se marca como no verificada y no puede
sustentar una escalada.

La verificación es puramente mecánica: no usa embeddings, similitud difusa ni
otro LLM. La única tolerancia es colapsar espacios en blanco y comparar sin
distinguir mayúsculas y minúsculas.
"""

from __future__ import annotations

import re

from threat_triage.domain.models import Claim, Event, LLMTriage

_WHITESPACE_RE = re.compile(r"\s+")

_REASON_WRONG_EVENT = "ID de evento incorrecto"
_REASON_NOT_FOUND = "Cita no encontrada en el evento"
_REASON_EMPTY = "Cita vacía o compuesta solo por espacios"
_REASON_VERIFIED = "Cita verificada literalmente en el evento"


class ClaimVerifier:
    """Comprueba la fidelidad factual de los claims de un triaje.

    Una cita se acepta solo si ``claim.event_id`` coincide con el evento
    recibido y si ``claim.quote`` es una subcadena literal del texto original
    (``event.raw`` o ``event.path`` + query), tras colapsar espacios y sin
    distinguir mayúsculas.
    """

    def verify(self, triage: LLMTriage, event: Event) -> list[Claim]:
        """Verifica todos los claims de ``triage`` contra ``event``.

        El resultado conserva el orden original de los claims y rellena
        ``verified`` y ``reason`` sin modificar la cita original ni el triaje
        de entrada.

        Args:
            triage: Salida estructurada del proveedor de LLM.
            event: Evento original contra el que se contrastan las citas.

        Returns:
            Claims con el resultado de la verificación. Nunca lanza una
            excepción por un claim inválido: lo marca como no verificado.
        """

        haystacks: list[str] = []
        for text in _event_texts(event):
            normalized = _normalize(text)
            if normalized:
                haystacks.append(normalized)

        verified_claims: list[Claim] = []

        for claim in triage.claims:
            if claim.event_id != event.id:
                verified_claims.append(_mark(claim, verified=False, reason=_REASON_WRONG_EVENT))
                continue

            quote = _normalize(claim.quote)
            if not quote:
                verified_claims.append(_mark(claim, verified=False, reason=_REASON_EMPTY))
                continue

            if any(quote in haystack for haystack in haystacks):
                verified_claims.append(_mark(claim, verified=True, reason=_REASON_VERIFIED))
            else:
                verified_claims.append(_mark(claim, verified=False, reason=_REASON_NOT_FOUND))

        return verified_claims


def _normalize(text: str) -> str:
    """Colapsa espacios en blanco y aplica una comparación case-insensitive."""

    return _WHITESPACE_RE.sub(" ", text).strip().casefold()


def _event_texts(event: Event) -> list[str]:
    """Devuelve las representaciones textuales verificables del evento.

    Se usa la línea cruda como fuente principal y, además, ``path`` + query
    para eventos cuyo parser no conserva la petición completa en ``raw``.
    """

    if isinstance(event.query, dict):
        query = "&".join(f"{key}={value}" for key, value in event.query.items())
    else:
        query = event.query

    target = f"{event.path}?{query}" if query else event.path
    return [event.raw, target]


def _mark(claim: Claim, *, verified: bool, reason: str) -> Claim:
    """Devuelve una copia del claim con el resultado de su verificación."""

    return claim.model_copy(update={"verified": verified, "reason": reason})


__all__ = ["ClaimVerifier"]
