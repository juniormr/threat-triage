"""Proveedor mock determinista para pruebas y desarrollo sin red.

El mock permite ejercitar el flujo completo —propuesta, verificación y
decisión— sin API key ni modelo remoto. Además del modo "respuesta fija",
incluye un modo de demostración que siempre mezcla una cita real con una cita
inventada, para comprobar que el verificador rechaza la alucinación.
"""

from __future__ import annotations

from collections.abc import Callable

from threat_triage.adapters.llm.base import LLMProvider
from threat_triage.domain.models import Claim, Event, Finding, LLMTriage

Responder = Callable[[Finding, Event], LLMTriage]

HALLUCINATED_QUOTE = "DROP TABLE users; -- evidencia inventada por el modelo"
"""Cita que el mock usa para simular una alucinación del LLM."""


class MockProvider(LLMProvider):
    """Devuelve respuestas predecibles y configurables.

    Puede construirse de tres formas:

    - ``MockProvider(canned_response)``: devuelve siempre ese ``LLMTriage``.
    - ``MockProvider(responder=fn)``: calcula la respuesta con una función pura.
    - ``MockProvider()``: usa el modo de demostración, que propone la severidad
      base del hallazgo y devuelve una cita válida más una cita inventada.

    Al ser determinista, permite probar verificación y políticas sin depender
    de un modelo externo.
    """

    def __init__(
        self,
        canned_response: LLMTriage | None = None,
        responder: Responder | None = None,
    ) -> None:
        """Configura la respuesta fija o la función generadora.

        Args:
            canned_response: Triaje preconstruido que se retornará tal cual.
            responder: Función que fabrica el triaje a partir del hallazgo y el
                evento. Es mutuamente excluyente con ``canned_response``.

        Raises:
            ValueError: Si se proporcionan ambos mecanismos a la vez.
        """

        if canned_response is not None and responder is not None:
            raise ValueError("Usa canned_response o responder, no ambos.")

        self.canned_response = canned_response
        self._responder: Responder = responder or self._demo_response

    @classmethod
    def demo(cls) -> MockProvider:
        """Crea el mock de demostración con una cita válida y una inventada."""

        return cls()

    @classmethod
    def hallucinating(cls) -> MockProvider:
        """Alias explícito del mock que incluye una cita alucinada."""

        return cls()

    def triage(self, finding: Finding, event: Event) -> LLMTriage:
        """Devuelve la respuesta configurada, sin llamadas de red.

        Args:
            finding: Hallazgo a evaluar.
            event: Evento original contra el que se verificarán las citas.

        Returns:
            El triaje fijo configurado o el triaje generado por ``responder``.
        """

        if self.canned_response is not None:
            return self.canned_response
        return self._responder(finding, event)

    @staticmethod
    def _demo_response(finding: Finding, event: Event) -> LLMTriage:
        """Construye una respuesta reproducible con una alucinación deliberada.

        La primera cita usa la evidencia determinista del hallazgo, por lo que
        el verificador debe aceptarla. La segunda es texto inventado que no
        aparece en el evento y debe quedar marcada como no verificada.
        """

        evidence = finding.evidence or event.path or event.raw[:120]
        severity = finding.severity_base

        return LLMTriage(
            severity=severity,
            rationale=(
                f"El evento activa la regla {finding.rule_id} con la evidencia "
                f"'{evidence}'. Se incluye además una cita inventada para "
                "comprobar que el verificador no confía ciegamente en el modelo."
            ),
            claims=[
                Claim(
                    id=f"{finding.id}:claim-1",
                    event_id=event.id,
                    quote=evidence,
                ),
                Claim(
                    id=f"{finding.id}:claim-2",
                    event_id=event.id,
                    quote=HALLUCINATED_QUOTE,
                ),
            ],
        )


__all__ = ["HALLUCINATED_QUOTE", "MockProvider", "Responder"]
