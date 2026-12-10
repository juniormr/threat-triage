# Arquitectura de Threat Triage

## Visión general

Threat Triage es un motor de triaje de amenazas con dos propiedades centrales:
la detección es determinista y el juicio del LLM es verificable. La arquitectura
se organiza en capas hexagonales para que esas propiedades no dependan de un
framework, de un proveedor de modelos ni de una base de datos concreta.

La regla de dependencia es única y estricta: **las dependencias apuntan hacia el
dominio**. El dominio no conoce HTTP, SQLite, YAML ni SDKs de LLM. La aplicación
orquesta casos de uso contra contratos. Los adaptadores implementan esos
contratos. Las interfaces traducen estímulos externos (CLI, HTTP) a llamadas de
la aplicación.

```text
                 ┌────────────────────────────────────────────┐
                 │                 INTERFACES                 │
                 │  cli.py (Typer)      api.py (FastAPI)      │
                 └──────────────────────┬─────────────────────┘
                                        │ casos de uso
                 ┌──────────────────────▼─────────────────────┐
                 │                APLICACIÓN                  │
                 │ ingest.py  detect.py  triage.py report.py  │
                 └──────────────────────┬─────────────────────┘
                                        │ contratos del dominio
                 ┌──────────────────────▼─────────────────────┐
                 │                  DOMINIO                   │
                 │ models.py      matchers/      detectors/   │
                 │ verifier.py    policies.py                 │
                 └──────────────────────▲─────────────────────┘
                                        │ implementa puertos
                 ┌──────────────────────┴─────────────────────┐
                 │                ADAPTADORES                 │
                 │ parsers/nginx  llm/*  storage/sqlite       │
                 └──────────────────────┬─────────────────────┘
                                        │
                 ┌──────────────────────▼─────────────────────┐
                 │              INFRAESTRUCTURA               │
                 │ archivos de log · API LLM · SQLite · YAML  │
                 └────────────────────────────────────────────┘
```

Las flechas de la aplicación y las interfaces describen llamadas; las de los
adaptadores describen implementaciones de contratos. Ningún archivo de `domain/`
importa un módulo de `adapters/` o `interfaces/`.

## Capas

### Dominio (`src/threat_triage/domain`)

Es el corazón del sistema y la capa con más valor de prueba. Contiene:

- **Modelos**: `Event`, `Rule`, `Finding`, `Claim`, `LLMTriage` y `Decision`.
  Pydantic v2 aporta validación estructural y serialización, sin lógica de
  negocio compleja en esta fase.
- **Matchers**: contrato `PatternMatcher` y las implementaciones KMP,
  Rabin-Karp y Aho-Corasick. Aho-Corasick es el matcher principal para reglas
  con varios patrones; KMP y Rabin-Karp sirven de comparación y oráculo. Son
  funciones puras sobre texto: reciben cadenas y devuelven coincidencias con
  posiciones. Su complejidad se documenta explícitamente.
- **Detectores**: `SignatureDetector` aplica reglas a eventos;
  `RateDetector` agrega frecuencia por ventana temporal.
- **Verificador**: `ClaimVerifier` comprueba que las citas del LLM sean
  subcadenas literales del evento correspondiente.
- **Políticas**: `decide` transforma la propuesta del LLM y sus claims
  verificados en una `Decision` determinista.

El dominio no debe leer archivos, abrir conexiones ni llamar a una red. Si una
regla de decisión necesita datos externos, esos datos entran como argumentos.

### Aplicación (`src/threat_triage/application`)

Orquesta casos de uso y define el orden del pipeline:

- `ingest.py`: líneas crudas → eventos normalizados → persistencia.
- `detect.py`: eventos + reglas → hallazgos.
- `triage.py`: hallazgo + contexto → propuesta del LLM → verificación → decisión.
- `report.py`: hallazgos → agregados serializables.

Los servicios de aplicación dependen de contratos (matcher, proveedor LLM,
verificador, almacenamiento), no de clases concretas. En la implementación final
esas dependencias se inyectan desde la composición de la CLI o la API.

### Adaptadores (`src/threat_triage/adapters`)

Traducen el mundo exterior a los contratos internos:

- `parsers/nginx.py`: formato combinado de nginx → `Event`.
- `llm/base.py`: puerto `LLMProvider`.
- `llm/openai_compat.py`: OpenAI, Groq, OpenRouter o cualquier gateway
  compatible.
- `llm/ollama.py`: ejecución local en `localhost:11434`.
- `llm/mock.py`: respuesta fija para pruebas deterministas.
- `storage/sqlite.py`: SQLModel sobre SQLite para el MVP.

Un adaptador puede fallar por red, cuotas o formato, pero esos fallos se
traducen a errores de infraestructura y nunca modifican una decisión de dominio.

### Interfaces (`src/threat_triage/interfaces`)

- `cli.py`: comandos Typer (`scan`, `triage`, `verify`, `report`, `bench`).
- `api.py`: aplicación FastAPI con routers para hallazgos, reglas, triaje,
  métricas, configuración y escaneo.

Las interfaces no contienen reglas de detección ni de decisión. Validan entrada,
delegan en la aplicación y serializan la salida.

## Flujo de datos típico

1. **Ingesta.** Un archivo de log de nginx (sintético en desarrollo) se lee
   línea a línea. El parser valida el formato y construye un `Event` normalizado:
   timestamp, IP, método, ruta, query, cuerpo, cabeceras, línea cruda y fuente.
2. **Detección.** Las reglas habilitadas de `rules/signatures.yaml` se cargan
   como `Rule`. El `SignatureDetector` busca sus patrones con el matcher
   seleccionado. Cada coincidencia se convierte en un `Finding` con evidencia,
   severidad base y matcher. El `RateDetector` puede añadir hallazgos por ráfagas
   temporales.
3. **Triaje.** Para cada hallazgo seleccionado, la aplicación construye un
   contexto delimitado y llama a `LLMProvider.triage`. El proveedor devuelve un
   `LLMTriage` con severidad sugerida, justificación y claims.
4. **Verificación.** `ClaimVerifier.verify` recibe el triaje y los eventos
   candidatos. Para cada claim comprueba que el `event_id` exista y que la cita
   sea una subcadena literal del evento. Marca `verified` y deja un motivo
   explícito.
5. **Decisión.** `decide` aplica la política determinista sobre la severidad
   propuesta y los claims verificados. La decisión resultante
   (`pending`, `escalated`, `dismissed`, `false_positive`) se guarda junto al
   hallazgo y se expone en reportes y métricas.

Invariantes del flujo:

- Un `Finding` no puede pasar a `escalated` sin al menos un claim verificado.
- Una cita vacía, un `event_id` inexistente o una cita que no sea subcadena
  literal no cuentan como evidencia.
- El LLM nunca escribe la decisión final; solo produce una propuesta.
- La misma entrada, reglas, matcher y configuración deben producir los mismos
  hallazgos y decisiones.
- La evidencia se conserva aunque la decisión sea descartar el hallazgo.

## Diagrama de secuencia

```text
  Operador        CLI/API        Aplicación      Detector      LLM        Verificador   Política      SQLite
     │               │               │              │           │             │           │            │
     │ scan ────────►│               │              │           │             │           │            │
     │               │ ingest ──────►│              │           │             │           │            │
     │               │               │ parse ──────►│           │             │           │            │
     │               │               │◄── events ───│           │             │           │            │
     │               │               │ detect ─────►│           │             │           │            │
     │               │               │              │ AC/KMP/RK │             │           │            │
     │               │               │◄── findings ─│           │             │           │            │
     │               │               │ triage ─────────────────►│             │           │            │
     │               │               │◄── LLMTriage ────────────│             │           │            │
     │               │               │ verify ──────────────────────────────►│           │            │
     │               │               │◄── claims verificados ────────────────│           │            │
     │               │               │ decide ──────────────────────────────────────────►│            │
     │               │               │◄── Decision ─────────────────────────────────────│            │
     │               │               │ persist ───────────────────────────────────────────────────────►│
     │◄── reporte ───│◄── resumen ───│              │           │             │           │            │
```

En la Fase 3, el triaje podrá ejecutarse en lote o por hallazgo. En la Fase 4,
la API expondrá el mismo flujo sin duplicar reglas: la interfaz solo cambiará el
medio de entrada y salida.

## Fronteras y dependencias permitidas

| Desde | Puede depender de | No puede depender de |
|---|---|---|
| `domain` | Biblioteca estándar, Pydantic | FastAPI, Typer, SQLModel, SDK de OpenAI |
| `application` | `domain` y contratos abstractos | Adaptadores concretos, frameworks HTTP |
| `adapters` | `domain`, `application` y librerías externas | Reglas de decisión del dominio |
| `interfaces` | `application`, `adapters` (composición) | Lógica de detección o verificación |

La composición de dependencias concretas ocurre en los bordes (CLI, API,
scripts de arranque). Es el único lugar donde se elige `KMPMatcher`,
`RabinKarpMatcher` o `AhoCorasickMatcher`, `OpenAICompatProvider` u
`OllamaProvider`, y `SQLiteStorage`.

## Modos de fallo y estrategia

- **LLM no disponible:** el hallazgo queda `pending`; no se inventa una decisión.
- **Respuesta inválida del LLM:** Pydantic rechaza el objeto y se registra el
  error; no se contamina el dominio.
- **Cita no verificable:** la claim queda `verified=False` y la política no
  permite escalar con ella.
- **Línea de log malformada:** el parser la descarta o la reporta; no detiene el
  lote completo.
- **Regla inválida:** la carga de YAML debe fallar de forma explícita antes de
  procesar eventos.

Estas decisiones se amplían en [threat-model.md](threat-model.md).

## Estado actual

La Fase 1 implementa los tres matchers (`KMPMatcher`, `RabinKarpMatcher` y
`AhoCorasickMatcher`) con pruebas unitarias, diferenciales y un benchmark
comparativo. La Fase 2 añade el parser nginx, la carga validada del catálogo
YAML, el `SignatureDetector` y el comando `scan`, que genera hallazgos JSON de
forma determinista. `RateDetector`, la persistencia, el verificador, las
políticas y los adaptadores LLM siguen siendo stubs con `NotImplementedError`
intencional. La CLI y la API funcionan como esqueletos: `--help`, OpenAPI y
endpoints de estado están disponibles; la lógica de negocio restante se
implementará en las fases siguientes.

La arquitectura y las decisiones estructurales se documentan en los ADR de
`docs/adr/`, junto con sus criterios de aceptación.
