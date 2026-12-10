"""Detector de anomalías por tasa de peticiones.

Complementa las firmas: una firma detecta *qué* se envió, mientras que este
detector observa *cuántas veces* se repite un comportamiento desde una misma
IP en una ventana temporal (por ejemplo, intentos de autenticación).
"""

from __future__ import annotations

from threat_triage.domain.models import Event, Finding


class RateDetector:
    """Detecta ráfagas de eventos compatibles con fuerza bruta o escaneo.

    La implementación de Fase 2 agrupará eventos por IP y por ventana temporal,
    y emitirá hallazgos cuando se supere un umbral configurable. El diseño debe
    ser determinista: mismo conjunto de eventos y parámetros, mismos hallazgos.
    """

    def detect(
        self,
        events: list[Event],
        window_seconds: int = 60,
        threshold: int = 20,
    ) -> list[Finding]:
        """Busca ráfagas que superen ``threshold`` eventos en ``window_seconds``.

        Args:
            events: Eventos normalizados, no necesariamente ordenados.
            window_seconds: Tamaño de la ventana deslizante en segundos.
            threshold: Número máximo de eventos permitidos por ventana antes de
                emitir un hallazgo.

        Returns:
            Hallazgos de categoría ``bruteforce`` con evidencia resumida.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("RateDetector.detect se implementará en la Fase 2.")
