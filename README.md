# Threat Triage — Motor de triaje de amenazas verificable

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/licencia-MIT-blue)

## Qué es

Los equipos de seguridad reciben cada día más eventos de los que pueden revisar.
Un WAF, un servidor nginx o un balanceador producen millones de líneas de log, y
la mayoría de las alertas requieren contexto que solo un analista humano puede
aportar. Los enfoques basados únicamente en firmas son rápidos y explicables,
pero rígidos; los enfoques que delegan todo en un LLM son flexibles, pero
opacos, caros y vulnerables a alucinaciones. Threat Triage explora ese espacio
intermedio con una premisa concreta: usar el LLM para enriquecer el juicio, no
para reemplazar la evidencia.

El proyecto implementa un motor de triaje que primero detecta amenazas de forma
determinista. Las reglas se declaran en YAML y los patrones literales se buscan
con algoritmos clásicos —Knuth-Morris-Pratt (KMP), Rabin-Karp y Aho-Corasick—
para que cada hallazgo tenga una posición, una evidencia y un algoritmo
reproducibles. Aho-Corasick es el matcher principal cuando una regla agrupa
varios patrones: construye un autómata y escanea el texto una sola vez. Sobre
ese resultado, un proveedor de LLM propone una severidad, una justificación y un
conjunto de citas del log. Nada de eso se acepta por confianza: un verificador
determinista comprueba que cada cita exista literalmente en el evento citado y
que el evento exista realmente.

La decisión final la toma una política determinista y auditable. Si el LLM
afirma que hay una amenaza crítica pero no aporta evidencia verificable, la
propuesta no escala. Si las citas son válidas, la decisión queda registrada junto
con el matcher, la regla, la evidencia y el razonamiento. El resultado es una
herramienta open source: demuestra rigor algorítmico, diseño hexagonal y una
arquitectura de IA que puede explicarse y auditarse de principio a fin.

## 🖥️ Interfaz de Usuario

| Dashboard — Modo Oscuro | Dashboard — Modo Claro |
|:---:|:---:|
| ![Dashboard Modo Oscuro](docs/images/dashboard-dark.png) | ![Dashboard Modo Claro](docs/images/dashboard-light.png) |

La interfaz se construye sobre un **sistema de diseño propio** (tokens, tipografía
y componentes reutilizables) con **modo oscuro y claro** conmutables en caliente y
persistidos en el cliente. El dashboard guía el trabajo del analista con un
**flujo de trabajo explícito**: cargar el log, ejecutar la detección determinista,
revisar los hallazgos con su evidencia y triar cada uno mostrando la decisión de la
política junto con las citas verificadas del LLM.

## Características principales

- **Rigor algorítmico medible.** KMP, Rabin-Karp y Aho-Corasick no se usan como
  decoración: se implementan desde cero, se comparan entre sí contra un oráculo
  y se someten a pruebas unitarias, diferenciales y benchmarks. Cada hallazgo
  declara qué matcher lo encontró y se puede reproducir sobre el mismo texto.
- **IA confiable por diseño.** El LLM propone, pero el verificador determinista
  decide. Las citas deben ser subcadenas literales del evento y el `event_id`
  debe existir. Las alucinaciones no se “corrigen” con otro prompt: se rechazan
  con evidencia.
- **Trazabilidad completa.** Reglas versionadas, evidencia textual, claims
  verificables, decisiones con estado y reportes agregados. El sistema está
  diseñado para responder “¿por qué se escaló esto?” sin depender de la memoria
  de un analista ni de la caja negra de un modelo.

## Arquitectura

```text
                         ┌─────────────────────────────────────┐
                         │            INTERFACES               │
                         │ CLI (Typer) · API (FastAPI) · MCP   │
                         └──────────────────┬──────────────────┘
                                            │
                         ┌──────────────────▼──────────────────┐
                         │            APLICACIÓN              │
                         │ ingest · detect · triage · report   │
                         └──────────────────┬──────────────────┘
                                            │
                         ┌──────────────────▼──────────────────┐
                         │              DOMINIO                │
                         │ models · matchers · detectors       │
                         │ verifier · policies                 │
                         └──────────────────┬──────────────────┘
                                            │
                         ┌──────────────────▼──────────────────┐
                         │            ADAPTADORES              │
                         │ nginx · LLM (OpenAI/Ollama/Mock)    │
                         │ SQLite (SQLModel)                   │
                         └─────────────────────────────────────┘
                              las dependencias apuntan
                                hacia el dominio
```

La regla de dependencia es estricta: `domain` no importa FastAPI, SQLModel,
Typer ni SDKs de LLM. `application` orquesta contratos del dominio. `adapters`
implementa esos contratos y `interfaces` expone casos de uso. Esto permite
cambiar de proveedor de LLM o de base de datos sin tocar el núcleo, y probar el
verificador sin red ni servicios externos.

El detalle de capas, flujo de datos y diagrama de secuencia está en
[docs/architecture.md](docs/architecture.md).

## Stack

| Tecnología | Rol | Por qué |
|---|---|---|
| Python 3.12 + `uv` | Núcleo y gestión de dependencias | Ecosistema de IA y validación maduro; `uv` resuelve, instala y bloquea versiones con rapidez. |
| FastAPI + Pydantic v2 | API y esquemas | Tipado, validación y OpenAPI automático; los modelos de dominio se reutilizan en la API. |
| SQLite + SQLModel | Persistencia local | Cero infraestructura, tipado sobre SQLAlchemy y migración futura sencilla a PostgreSQL. |
| KMP + Rabin-Karp + Aho-Corasick | Búsqueda de patrones | Aho-Corasick escala a múltiples patrones; KMP y Rabin-Karp permiten comparar estrategias y medir rigor algorítmico real. |
| pytest + Hypothesis + pytest-benchmark | Calidad y rendimiento | Unitarias, propiedades y mediciones reproducibles en una sola suite. |
| Typer | CLI | Comandos tipados, ayuda clara y buena experiencia de desarrollo. |
| Docker + Docker Compose | Reproducibilidad | API y frontend con el mismo entorno en cualquier máquina. |
| Vite + React + TypeScript | Frontend | Arranque rápido, tipado y una base sólida para el dashboard. |
| Tailwind + shadcn/ui | Estilos y componentes | Sistema visual consistente sin ataduras a un framework de componentes pesado. |
| TanStack Query + Zod | Datos y validación en cliente | Cacheo explícito del estado del servidor y contratos validados en tiempo de ejecución. |
| MCP Python SDK 2.x | Integración con agentes | Expone el motor como herramientas stdio auditables para OpenCode y otros clientes MCP. |

## Cómo ejecutar

Requisitos: Python 3.12, [uv](https://docs.astral.sh/uv/) y Node.js 20 o superior.
Docker es opcional para el flujo con contenedores.

```bash
# 1. Instalar dependencias de desarrollo y el extra MCP (crea .venv y uv.lock)
uv sync --extra dev --extra mcp

# 2. Crear configuración local
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env

# 3. Verificar la instalación
uv run pytest
uv run threat-triage --help

# 4. Ejecutar la CLI como módulo (con el entorno virtual activo)
#    Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
python -m threat_triage.interfaces.cli --help

# 5. Escanear el log sintético y generar report.json
python -m threat_triage.interfaces.cli scan \
  --input data/synthetic/access.log \
  --output report.json

# 6. Levantar la API
uv run uvicorn threat_triage.interfaces.api:app --reload --port 8000

# 7. Levantar el frontend
cd frontend
npm install
npm run dev

# 8. Alternativa reproducible con Docker Compose
docker compose up --build
```

`scan` y `triage` implementan el pipeline completo: ingesta nginx, carga de
reglas YAML, detección con Aho-Corasick, salida JSON, triaje con proveedores
LLM y verificación determinista de claims. La API FastAPI expone los endpoints
de hallazgos, reglas, métricas y escaneo que consume el frontend React, y los
benchmarks comparativos se ejecutan con `benchmarks/bench_matchers.py`; los
resultados están en [docs/benchmarks.md](docs/benchmarks.md).

> **Nota para Windows:** si la ruta del proyecto contiene caracteres no ASCII
> (por ejemplo, `ñ`), el archivo `.pth` del *editable install* puede no
> resolverse. En ese caso ejecuta `uv sync --no-editable --extra dev` o define
> `PYTHONPATH=src` antes de usar `python -m ...`. La suite de pruebas no se ve
> afectada porque `pyproject.toml` declara `pythonpath`.

| Recurso | URL |
|---|---|
| API | <http://localhost:8000> |
| Documentación OpenAPI | <http://localhost:8000/docs> |
| Frontend | <http://localhost:5173> |

Comandos de calidad:

```bash
make test      # pytest
make lint      # ruff check
make format    # ruff format + fixes
make bench     # benchmark comparativo
make up        # docker compose up --build
make down      # docker compose down
```

El benchmark de matchers también puede ejecutarse directamente:

```bash
python benchmarks/bench_matchers.py          # matriz completa (10^3 a 10^6)
python benchmarks/bench_matchers.py --quick  # solo 10^3 y 10^4
```

## Benchmarks

El rendimiento de los tres matchers se mide con `benchmarks/bench_matchers.py`
sobre textos de 10³ a 10⁶ caracteres y 1, 10 y 50 patrones. Los resultados
completos, el entorno de medición y la metodología están en
[docs/benchmarks.md](docs/benchmarks.md).

| Texto | Patrones | KMP | Rabin-Karp | Aho-Corasick |
|---:|---:|---:|---:|---:|
| 10⁶ | 1 | 59.8 ms | 319.6 ms | 92.9 ms |
| 10⁶ | 10 | 594.9 ms | 2 620.3 ms | 93.0 ms |
| 10⁶ | 50 | 2 986.3 ms | 3 063.4 ms | 94.2 ms |

Con un solo patrón KMP es el más rápido; con muchos patrones Aho-Corasick
escanea el texto una sola vez y domina, manteniendo ≈ 10 MB/s frente a la caída
de KMP y Rabin-Karp a ≈ 0.3 MB/s con 50 patrones.

## Integración con OpenCode (MCP)

Además de CLI y API, el proyecto es una **herramienta MCP**
que otros agentes pueden descubrir y usar. El servidor
[`src/threat_triage/adapters/mcp_server.py`](src/threat_triage/adapters/mcp_server.py)
habla el protocolo por stdio y expone cinco herramientas auditables:

| Herramienta | Qué permite |
|---|---|
| `search_logs(query, limit)` | Buscar eventos en el log cargado. |
| `detect_threats(log_path)` | Ejecutar el detector determinista sobre un archivo. |
| `triage_finding(finding_id)` | Triar un hallazgo con el proveedor mock y verificar sus claims. |
| `verify_claim(event_id, quote)` | Comprobar si una cita es literal en el evento. |
| `list_rules()` | Consultar el catálogo YAML cargado. |

Arranque local del servidor:

```bash
uv run --extra mcp python -m threat_triage.adapters.mcp_server
```

Configuración para OpenCode V2 en `opencode.jsonc` (las herramientas se agrupan
en Code Mode):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "threat-triage": {
        "type": "local",
        "command": [
          "uv", "run", "--extra", "mcp",
          "python", "-m", "threat_triage.adapters.mcp_server"
        ],
        "cwd": "."
      }
    }
  }
}
```

Comprueba la conexión con `opencode mcp list`. La guía completa de arranque,
variables de entorno, aislamiento de rutas y solución de problemas está en
[docs/mcp-usage.md](docs/mcp-usage.md).

El proyecto incluye además un generador de mutantes en
[`tests/mutants/generator.py`](tests/mutants/generator.py). El test
`tests/integration/test_mutants.py` genera 100 variantes de SQLi y 100 de XSS
con URL encoding, variación de mayúsculas e inyección de comentarios, las pasa
por el detector real y publica la tasa de falsos negativos. Es una medición de
robustez, no un test que deba fallar cuando una firma literal es evadida.

## Decisiones de arquitectura

Los ADR documentan el porqué de las decisiones estructurales:

- [ADR 0001 — Python para el núcleo](docs/adr/0001-python-core.md)
- [ADR 0002 — Arquitectura hexagonal](docs/adr/0002-hexagonal-architecture.md)
- [ADR 0003 — Abstracción de proveedor LLM](docs/adr/0003-llm-provider-abstraction.md)
- [ADR 0004 — Verificador determinista](docs/adr/0004-deterministic-verifier.md)

También están el [modelo de amenazas](docs/threat-model.md), la
[metodología y resultados de benchmarks](docs/benchmarks.md) y la
[guía de uso del servidor MCP](docs/mcp-usage.md).

## Licencia

Distribuido bajo licencia MIT. Consulta [LICENSE](LICENSE).
