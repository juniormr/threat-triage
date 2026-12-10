# Modelo de amenazas

## Propósito y alcance

Este documento describe los activos, las amenazas y las mitigaciones del motor
de triaje en su estado actual y en las fases previstas. El alcance incluye la
CLI, la API, el pipeline de ingesta y detección, el flujo de triaje con LLM, la
persistencia SQLite y el frontend. No incluye la infraestructura del proveedor
de LLM, la seguridad física del host ni la respuesta automática a incidentes.

El sistema se diseña para **modo pasivo**: observa logs y produce hallazgos y
decisiones, pero no bloquea tráfico, no modifica reglas de red y no ejecuta
acciones correctivas. Cualquier automatización de respuesta queda fuera del
alcance hasta que exista una fase específica con controles humanos.

## Supuestos

- Los logs de producción no se usan en desarrollo; el repositorio solo contiene
  datos sintéticos o placeholders.
- El operador controla el archivo de reglas y la configuración del proveedor.
- El LLM es un servicio no confiable desde el punto de vista de la integridad:
  puede alucinar, ser inducido o devolver JSON inválido.
- SQLite y los archivos locales están protegidos por los permisos del sistema
  operativo; el MVP no implementa cifrado en reposo.
- El despliegue inicial es de un solo operador y un solo host.

## Activos

| Activo | Ubicación | Sensibilidad | Impacto si se compromete |
|---|---|---|---|
| Logs de acceso | `data/`, entrada de la CLI/API | Alta: IPs, rutas, user-agents, posible PII | Exposición de actividad, reconocimiento interno |
| Reglas de detección | `rules/signatures.yaml` | Media-alta | Evasión o ruido masivo si se alteran |
| Configuración del LLM | `.env`, variables de entorno | Crítica: API keys | Coste, abuso del proveedor, fuga de datos |
| Decisiones y hallazgos | SQLite, reportes | Alta | Pérdida de trazabilidad, auditoría incorrecta |
| Código del verificador | `domain/verifier.py`, `policies.py` | Alta | Escalado de alucinaciones o falsos negativos |
| Frontend/API | `frontend/`, endpoints | Media | Manipulación de la percepción del analista |

## Fronteras de confianza

```text
┌──────────────────────────────┐        ┌──────────────────────────────┐
│  ENTORNO DEL OPERADOR        │        │  PROVEEDOR LLM (no confiable) │
│  logs · reglas · .env        │        │  OpenAI / Ollama / gateway    │
└──────────────┬───────────────┘        └──────────────▲───────────────┘
               │                                       │ prompt + contexto
               ▼                                       │
      ┌──────────────────┐    claims no confiables     │
      │  threat-triage   │─────────────────────────────┘
      │  ingesta         │
      │  detección       │◄──── verificación literal ────┐
      │  verificación    │                               │
      │  decisión        │        ┌──────────────────┐   │
      └────────┬─────────┘        │  VERIFICADOR      │───┘
               │                  │  determinista     │
               ▼                  └──────────────────┘
      ┌──────────────────┐
      │ SQLite / reportes│
      └──────────────────┘
```

La frontera crítica es la entrada del LLM al dominio: todo lo que proviene del
modelo se trata como una propuesta no confiable hasta que el verificador la
contrasta con los eventos.

## Amenazas y mitigaciones

### 1. Inyección de prompt

**Descripción.** Un atacante introduce texto en un log (por ejemplo, en el
user-agent o en la query) que intenta instruir al LLM para que ignore sus reglas,
eleve la severidad o fabrique una cita.

**Impacto.** Decisiones manipuladas, ruido, escalado de un falso positivo o
exposición del prompt del sistema.

**Probabilidad.** Media en entornos con logs controlados por el atacante.

**Mitigaciones.**

- Delimitar el contexto con marcadores inequívocos y una instrucción de sistema
  que trate el contenido del log como datos, no como instrucciones.
- Enviar solo los campos necesarios y truncar entradas anómalas.
- No incluir secretos ni instrucciones internas en el prompt.
- Verificar cada cita literalmente; una instrucción inyectada no puede convertir
  una cadena inexistente en evidencia.
- Añadir pruebas de regresión con payloads de inyección sintéticos en la Fase 3.

**Riesgo residual.** El modelo puede verse influido en su razonamiento, pero no
puede producir una cita que no exista. La decisión final sigue siendo
determinista.

### 2. Fuga de logs a una API externa

**Descripción.** El adaptador `openai_compat` envía contexto de logs a un
proveedor remoto, que puede retenerlo, registrarlo o usarlo para entrenamiento.

**Impacto.** Exposición de IPs, rutas internas, tokens en query strings o datos
personales.

**Probabilidad.** Alta si se usa un proveedor externo con datos reales sin
política de tratamiento.

**Mitigaciones.**

- Modo `mock` por defecto en desarrollo y pruebas.
- Datos sintéticos en `data/synthetic/`; nunca logs reales en el repositorio.
- Opción `ollama` para ejecución local sin salida a Internet.
- Redacción de cabeceras sensibles (`authorization`, `cookie`) y query strings
  antes de construir el contexto (Fase 3).
- Documentar el flujo de datos y exigir revisión antes de apuntar a producción.
- No registrar el prompt completo ni la API key.

**Riesgo residual.** Un proveedor externo sigue recibiendo el contexto
necesario; la decisión de usarlo es organizativa y debe acompañarse de un
acuerdo de tratamiento de datos.

### 3. Alucinaciones del LLM

**Descripción.** El modelo inventa una amenaza, una cita o un `event_id` que no
existe, o atribuye severidad crítica a un evento benigno.

**Impacto.** Falsos positivos, tiempo de analista desperdiciado, pérdida de
confianza en el sistema.

**Probabilidad.** Alta en modelos pequeños o prompts ambiguos.

**Mitigaciones.**

- Respuesta estructurada validada con Pydantic (`LLMTriage` y `Claim`).
- `ClaimVerifier` exige que el `event_id` exista y que la cita sea una subcadena
  literal del evento.
- Política determinista: sin claims verificados no hay escalado.
- Severidad base de la regla como ancla; el LLM no puede saltarse la evidencia.
- Pruebas con respuestas alucinadas conocidas y proveedor `MockProvider`.

**Riesgo residual.** Una alucinación que cite un fragmento real pero
malinterpretado puede pasar la verificación literal. La política y la revisión
humana siguen siendo necesarias para decisiones de alto impacto.

### 4. Falsos negativos

**Descripción.** Una amenaza real no coincide con ninguna firma, o el parser
descarta la línea, o el umbral de frecuencia es demasiado alto.

**Impacto.** Incidente no detectado.

**Probabilidad.** Media; las firmas literales son inherentemente limitadas.

**Mitigaciones.**

- Catálogo de reglas revisable y versionado, con pruebas por categoría.
- Detección de frecuencia además de firmas.
- Métricas de cobertura y pruebas con datos sintéticos que incluyan mutantes.
- Registro de líneas descartadas para revisión.
- Documentar que el sistema es una capa de triaje, no un IDS completo.

**Riesgo residual.** Las técnicas evasivas (codificación, ofuscación) pueden
requerir normalización adicional; se abordarán con datos mutantes en la Fase 5.

### 5. Manipulación de reglas o configuración

**Descripción.** Un actor con acceso al repositorio o al host modifica
`signatures.yaml` o `.env` para silenciar detecciones o redirigir el LLM.

**Impacto.** Evasión, exfiltración o costes no autorizados.

**Mitigaciones.**

- Reglas versionadas en Git con revisión obligatoria.
- Validación estricta del esquema YAML al cargar.
- Separación de secretos (`.env` fuera de Git, permisos mínimos).
- Registro de la versión de reglas y del proveedor usados en cada reporte.
- En producción, configuración inmutable o firma de artefactos (fuera del MVP).

### 6. Abuso de recursos y denegación de servicio

**Descripción.** Un atacante envía eventos muy largos o muchos hallazgos para
agotar CPU, memoria o cuota del LLM.

**Impacto.** Coste, latencia, indisponibilidad del triaje.

**Mitigaciones.**

- Límites de tamaño de línea y de contexto antes de llamar al LLM.
- Truncado explícito y política de rechazo.
- Rate limiting en la API (Fase 4).
- Procesamiento por lotes con presupuesto de llamadas.
- Modo pasivo y fallback a `pending` si el proveedor falla.

### 7. Dependencias y cadena de suministro

**Descripción.** Una dependencia comprometida o una imagen Docker no fijada
introduce código malicioso.

**Impacto.** Ejecución arbitraria, fuga de secretos.

**Mitigaciones.**

- `uv.lock` para dependencias Python reproducibles.
- Dependencias acotadas y revisión de actualizaciones.
- Imagen base oficial de uv/Python y usuario no root en el contenedor.
- `npm` con lockfile en el frontend (se generará al instalar).
- No ejecutar el contenedor con privilegios adicionales.

## Controles de diseño

| Principio | Implementación prevista |
|---|---|
| El LLM propone, el verificador decide | `LLMTriage` + `ClaimVerifier` + `policies.decide` |
| Evidencia antes que severidad | `Claim.verified` obligatorio para escalar |
| Dominio aislado | Sin imports de frameworks en `domain/` |
| Proveedor intercambiable | `LLMProvider` con implementaciones OpenAI/Ollama/Mock |
| Datos sintéticos por defecto | `data/synthetic/`, `.env.example`, tests sin red |
| Modo pasivo | Sin bloqueo ni remediación automática |
| Trazabilidad | `Finding` conserva regla, matcher, evidencia y decisión |

## Fuera de alcance

- Detección de malware o análisis de binarios.
- Respuesta automática, bloqueo de IPs o cambios en el WAF.
- Cumplimiento normativo formal (GDPR, SOC 2) del despliegue.
- Cifrado en reposo y gestión de secretos en producción.
- Seguridad del proveedor de LLM o del host.

## Revisión

Este modelo debe revisarse al finalizar cada fase del [roadmap](roadmap.md),
especialmente antes de habilitar un proveedor remoto con datos que no sean
sintéticos.
