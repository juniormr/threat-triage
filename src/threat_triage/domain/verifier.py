"""Verificador determinista de afirmaciones producidas por un LLM.

Principio rector: **el LLM propone, el verificador decide**. Cada cita que el
modelo usa como evidencia debe existir literalmente en el evento que referencia.
Si una cita no puede comprobarse, se marca como no verificada y no puede
sustentar una escalada.
"""

from __future__ import annotations

from threat_triage.domain.models import Claim, Event, LLMTriage


class ClaimVerifier:
    """Comprueba la fidelidad factual de los claims de un triaje.

    La verificación es puramente mecánica: no usa embeddings, similitud difusa
    ni otro LLM. Una cita se acepta solo si ``claim.quote`` es una subcadena
    literal de ``event.raw`` (o del campo del evento que corresponda) y si
    ``claim.event_id`` existe en el conjunto de eventos proporcionado.
    """

    def verify(self, triage: LLMTriage, events: list[Event]) -> list[Claim]:
        """Verifica todos los claims de ``triage`` contra ``events``.

        Reglas de verificación previstas:

        1. El ``event_id`` del claim debe existir entre los eventos recibidos.
        2. La ``quote`` debe ser una subcadena literal del evento referenciado.
        3. Una cita vacía o compuesta solo por espacios no se considera válida.

        El resultado conserva el orden original de los claims y rellena
        ``verified`` y ``reason`` sin modificar la cita original.

        Args:
            triage: Salida estructurada del proveedor de LLM.
            events: Eventos disponibles para contrastar las citas.

        Returns:
            Claims con el resultado de la verificación. Nunca lanza una
            excepción por un claim inválido: lo marca como no verificado.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 3.
        """

        raise NotImplementedError("ClaimVerifier.verify se implementará en la Fase 3.")
