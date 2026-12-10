# ADR 0004 — Verificador determinista

- **Estado:** Aceptado
- **Fecha:** 2026-12-08
- **Decisores:** Autor del proyecto
- **Contexto técnico:** Triaje de hallazgos con propuestas de LLM y evidencia de
  logs.

## Contexto

Un LLM puede producir una justificación convincente sin que las citas existan.
En un sistema de seguridad, aceptar esa salida significa mezclar evidencia real
con texto generado y perder la posibilidad de auditar una decisión. Los prompts
pueden reducir el problema, pero no lo eliminan: el modelo sigue siendo una
fuente no confiable.

El proyecto necesita un mecanismo que permita aprovechar la capacidad de
síntesis del LLM sin delegarle la decisión. Ese mecanismo debe ser determinista,
barato, fácil de probar y comprensible para un analista.

## Decisión

Establecer el principio **“el LLM propone, el verificador decide”** y
implementarlo en dos piezas de dominio:

1. `ClaimVerifier.verify(triage, events) -> list[Claim]`
2. `decide(triage, verified_claims) -> Decision`

### Cómo funciona `verify`

Para cada `Claim` del `LLMTriage`:

1. Buscar el evento cuyo `id` coincide con `claim.event_id`.
2. Si no existe, marcar `verified=False` con un motivo explícito.
3. Si existe, comprobar que `claim.quote` es una subcadena literal de la
   representación auditable del evento.
4. Si la cita está vacía o no aparece, marcar `verified=False`.
5. Si ambas comprobaciones pasan, marcar `verified=True` y conservar el motivo.

La verificación es **sintáctica y de grounding**, no semántica. No decide si la
interpretación del LLM es correcta; decide si la cita en la que se apoya existe
realmente. Esa distinción es deliberada: un verificador semántico volvería a
introducir un modelo no determinista en el camino crítico.

### Cómo decide la política

`policies.decide` aplica una tabla explícita y reproducible:

- Claims verificados con severidad alta o crítica → `escalated`.
- Sin claims verificados → `dismissed`.
- Severidad alta propuesta sin evidencia verificable → no escala; se trata como
  propuesta no sustentada.
- Casos restantes → tabla determinista documentada y cubierta por tests.

La política no llama a un LLM, no lee la base de datos y no depende del tiempo.
La misma entrada produce siempre la misma salida.

## Ejemplo

```text
Evento evt-42:
  GET /search?q=union%20select%20password%20from%20users

LLMTriage:
  severity: critical
  rationale: "Intento de exfiltración SQL."
  claims:
    - event_id: evt-42
      quote: "union select password from users"     → verified = true
    - event_id: evt-99
      quote: "drop table users"                       → verified = false (evento inexistente)
    - event_id: evt-42
      quote: "acceso confirmado desde 10.0.0.5"       → verified = false (cita inventada)
```

Con un claim verificado de severidad crítica, la política puede escalar. Los
claims falsos quedan registrados y no contribuyen a la decisión. Si todos los
claims fallan, el resultado es `dismissed` aunque el LLM haya pedido severidad
crítica.

## Motivos

- **Auditabilidad.** Cada decisión se puede reconstruir a partir de un evento,
  una cita y una regla.
- **Resistencia a alucinaciones.** Una cita inventada no se convierte en
  evidencia por mucho que el modelo insista.
- **Testabilidad.** La verificación se prueba con cadenas y eventos; no requiere
  red ni proveedor real.
- **Separación de responsabilidades.** El LLM aporta contexto y lenguaje; el
  dominio aporta criterio y evidencia.
- **Diferencial del proyecto.** Es la idea que distingue este motor de un
  wrapper de LLM: la confianza no se pide, se verifica.

## Consecuencias

**Positivas**

- Las decisiones son reproducibles y explicables.
- El sistema puede usar modelos pequeños o remotos sin ceder el control.
- Los falsos positivos por alucinación se reducen de forma medible.
- El reporte puede mostrar qué claims fallaron y por qué.

**Negativas**

- La verificación literal es estricta: una cita parafraseada o normalizada se
  rechaza aunque sea semánticamente correcta.
- El prompt debe pedir citas exactas y el modelo debe copiar el texto.
- Un atacante que controle el log puede insertar una cita literal real pero
  engañosa; el verificador no juzga intención.
- Requiere conservar el evento original y su representación auditable.

## Alternativas consideradas

- **Confiar en el LLM y usar un segundo LLM como juez.** No es determinista, es
  más caro y traslada el problema de confianza.
- **Verificación semántica con embeddings.** Útil para similitud, pero no prueba
  que la cita exista y añade otra caja negra.
- **Solo reglas, sin LLM.** Máxima determinación, pero pierde la capacidad de
  explicar y priorizar hallazgos con lenguaje natural.
- **Validar únicamente el esquema JSON.** Evita errores de formato, no
  alucinaciones de contenido.

## Invariantes

- Ningún hallazgo pasa a `escalated` sin al menos un `Claim.verified == True`.
- El verificador nunca modifica la cita original; solo añade el resultado.
- La decisión se calcula después de la verificación, nunca antes.
- Un `event_id` inexistente es siempre un claim no verificado.
- La política es pura: no accede a red, reloj, entorno ni base de datos.

## Criterios de aceptación (Fase 3)

- Tests unitarios para cita válida, cita inexistente, evento inexistente, cita
  vacía, cita duplicada y cita con distinta capitalización o espacios.
- Property tests que generen eventos y citas y comprueben que
  `verified == (quote in event_text and event_id in events)`.
- Test de integración con `MockProvider` que demuestre que una propuesta crítica
  sin evidencia no escala.
- Cobertura del 100 % de las ramas de `decide`.

## Revisión

Revisar si en el futuro se añade verificación de rangos de bytes, normalización
Unicode o evidencia estructurada (por ejemplo, offsets). Cualquier extensión debe
mantener el determinismo y documentarse en un nuevo ADR.
