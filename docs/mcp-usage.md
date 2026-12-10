# Servidor MCP — uso desde OpenCode

El proyecto incluye un servidor [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
que expone el motor de triaje como herramientas para agentes. El servidor usa
transporte **stdio**, compone los mismos casos de uso que la CLI y la API, y no
reemplaza los matchers ni el verificador: solo los publica con un contrato
tipado.

## Requisitos

El SDK de MCP es una dependencia opcional para no cargar el núcleo con
dependencias de integración:

```bash
uv sync --extra dev --extra mcp
```

El proyecto resuelve `mcp>=2.3.0,<3`. El servidor usa la API `MCPServer` del SDK
2.x (el antiguo `FastMCP` fue renombrado). Si vienes de una instalación con MCP
1.x, actualiza el entorno:

```bash
uv sync --extra mcp
```

## Arranque manual

```bash
uv run --extra mcp python -m threat_triage.adapters.mcp_server
```

El proceso queda escuchando el protocolo por `stdin`/`stdout`; no imprime nada
en stdout fuera del protocolo. Para comprobar que el módulo importa y registra
las herramientas:

```bash
uv run --extra mcp python - <<'PY'
import asyncio
from threat_triage.adapters.mcp_server import server

print([tool.name for tool in asyncio.run(server.list_tools())])
PY
```

Salida esperada:

```text
['search_logs', 'detect_threats', 'triage_finding', 'verify_claim', 'list_rules']
```

## Configuración en OpenCode (V2)

En OpenCode V2 los servidores se declaran bajo `mcp.servers`. Añade esta entrada
al `opencode.jsonc` del proyecto (o al global de OpenCode si quieres usarla en
todos los proyectos):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "threat-triage": {
        "type": "local",
        "command": [
          "uv",
          "run",
          "--extra",
          "mcp",
          "python",
          "-m",
          "threat_triage.adapters.mcp_server"
        ],
        "cwd": "."
      }
    }
  }
}
```

Notas:

- `cwd` debe ser la raíz del repositorio para que `rules/signatures.yaml`,
  `data/synthetic/access.log`, `report.json` y `triage.json` se resuelvan con
  las rutas por defecto.
- OpenCode conecta el servidor automáticamente y agrupa sus herramientas en
  Code Mode. Usa `disabled: true` para dejarlo configurado sin conectarlo.
- Si prefieres gestionarlo desde la CLI:

  ```bash
  opencode mcp add threat-triage -- uv run --extra mcp python -m threat_triage.adapters.mcp_server
  opencode mcp list
  ```

- Si el proyecto usa una ruta con caracteres no ASCII en Windows y el *editable
  install* no resuelve, ejecuta el servidor con `uv run --no-editable --extra mcp ...`
  o define `PYTHONPATH=src`.

### Variables de entorno opcionales

| Variable | Uso | Valor por defecto |
|---|---|---|
| `THREAT_TRIAGE_MCP_ROOT` | Raíz permitida para `detect_threats` | Raíz del repositorio |
| `THREAT_TRIAGE_RULES_PATH` | Catálogo YAML de reglas | `rules/signatures.yaml` |
| `THREAT_TRIAGE_LOG_PATH` | Log que carga `search_logs` | `data/synthetic/access.log` |
| `THREAT_TRIAGE_REPORT_PATH` | Reporte de hallazgos deterministas | `report.json` |
| `THREAT_TRIAGE_TRIAGE_PATH` | Reporte de hallazgos triados | `triage.json` |

OpenCode no expande variables de shell dentro de JSON; si necesitas inyectar
una, usa la sustitución `{env:THREAT_TRIAGE_MCP_ROOT}` en `environment`:

```jsonc
{
  "type": "local",
  "command": ["uv", "run", "--extra", "mcp", "python", "-m", "threat_triage.adapters.mcp_server"],
  "cwd": ".",
  "environment": {
    "THREAT_TRIAGE_MCP_ROOT": "{env:THREAT_TRIAGE_MCP_ROOT}"
  }
}
```

## Herramientas expuestas

Todas las respuestas son JSON serializado en un único bloque de texto. Los
errores también devuelven JSON con `"ok": false` para que el agente pueda
recuperarse sin interpretar una traza de Python.

| Herramienta | Argumentos | Qué hace |
|---|---|---|
| `search_logs` | `query: str`, `limit: int = 10` | Busca una cadena (sin distinguir mayúsculas) en los eventos cargados. `limit` se acota a 1–100. |
| `detect_threats` | `log_path: str` | Ingesta el log, ejecuta el detector determinista y devuelve los hallazgos. |
| `triage_finding` | `finding_id: str` | Ejecuta el triaje con `MockProvider` y el verificador; devuelve decisión y claims. |
| `verify_claim` | `event_id: str`, `quote: str` | Comprueba si la cita es una subcadena literal del evento. |
| `list_rules` | — | Devuelve el catálogo de reglas cargado. |

### Ejemplos de uso por un agente

```text
Busca "union select" en los logs cargados y muestra el evento crudo.
```

```text
Detecta amenazas en data/synthetic/access.log y resume los hallazgos por regla.
```

```text
Haz el triaje del hallazgo nginx-000016:SQLI-001 y dime qué claims fueron
rechazados.
```

```text
Verifica si la cita "union select" aparece literalmente en el evento
nginx-000016. No confíes en la severidad propuesta por el modelo sin esta
comprobación.
```

## Contrato y aislamiento

- **Solo lectura del sistema de archivos.** `detect_threats` acepta únicamente
  rutas dentro de `THREAT_TRIAGE_MCP_ROOT` (por defecto, la raíz del proyecto) y
  limita el archivo a 5 MB. Esto evita convertir la herramienta en un lector
  arbitrario de archivos cuando la invoca un agente.
- **Triaje en memoria.** `triage_finding` usa el `MockProvider` determinista y
  actualiza el estado del proceso, no los archivos `report.json` o
  `triage.json`. Para persistir resultados, usa la CLI `triage` o la API.
- **Sin red.** El servidor no llama a proveedores externos ni requiere API
  keys. Para un proveedor real, el flujo equivalente está en la CLI (`--provider
  openai_compat|ollama`).
- **Verificación obligatoria.** El LLM solo propone severidad y claims;
  `verify_claim` y el `ClaimVerifier` son la fuente de verdad. Un agente no debe
  escalar una conclusión sin claims verificados.

## Solución de problemas

| Síntoma | Causa probable | Acción |
|---|---|---|
| `ModuleNotFoundError: No module named 'mcp'` | El extra no está instalado | `uv sync --extra mcp` |
| `ModuleNotFoundError: threat_triage` | Se ejecutó fuera del entorno o del repo | Usa `uv run ...` desde la raíz o define `PYTHONPATH=src` |
| `No existe el archivo de logs` | Ruta fuera de `THREAT_TRIAGE_MCP_ROOT` o inexistente | Usa una ruta relativa a la raíz del proyecto |
| `opencode mcp list` muestra el servidor desconectado | `cwd` incorrecto o comando no encontrado | Verifica la ruta de `uv` y que `cwd` apunte a la raíz |
| El agente no usa las herramientas | Code Mode deshabilitado o permisos | Revisa `codemode` y la configuración de permisos de OpenCode |

Para inspeccionar los logs de conexión de OpenCode, consulta
`opencode mcp list` y la guía de solución de problemas de OpenCode. Los cambios
de configuración se recargan en caliente; no hace falta reiniciar OpenCode.
