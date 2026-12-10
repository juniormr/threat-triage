# ADR 0003 — Abstracción de proveedor LLM

- **Estado:** Aceptado
- **Fecha:** 2026-12-08
- **Decisores:** Autor del proyecto
- **Contexto técnico:** Triaje asistido por modelos locales y remotos.

## Contexto

El triaje necesita un LLM, pero el proyecto no debe quedar atado a un proveedor.
Los servicios compatibles con la API de OpenAI (OpenAI, Groq, OpenRouter, vLLM,
LM Studio) comparten una forma de invocación, mientras que Ollama ofrece una API
compatible en local y un ecosistema distinto. Las pruebas no pueden depender de
red, latencia, cuotas ni de la variabilidad de un modelo real.

También hay requisitos de seguridad: una API key no debe filtrarse a logs, y el
contexto enviado a un proveedor remoto debe ser una decisión explícita. El
modelo nunca debe recibir la capacidad de escribir directamente una decisión.

## Decisión

Definir el puerto `LLMProvider` en
`src/threat_triage/adapters/llm/base.py`:

```python
class LLMProvider(ABC):
    @abstractmethod
    def triage(self, finding: Finding, context: str) -> LLMTriage: ...
```

Contrato:

- Entrada: un `Finding` (regla, evidencia, severidad base) y un contexto textual
  del log, delimitado por el llamador.
- Salida: un `LLMTriage` validado con Pydantic, con severidad, justificación y
  claims.
- El proveedor **no** decide, no persiste y no conoce la política. Solo propone.

Implementaciones:

1. **`OpenAICompatProvider(base_url, api_key, model)`** — usa el SDK de OpenAI
   apuntando a `base_url`. Sirve para OpenAI, Groq, OpenRouter, vLLM, LM Studio
   o un gateway interno compatible.
2. **`OllamaProvider(model="llama3.1")`** — usa el endpoint compatible con
   OpenAI de Ollama en `http://localhost:11434/v1`. Mantiene el tráfico en local.
3. **`MockProvider(canned_response)`** — devuelve una respuesta fija. Es la
   implementación por defecto en tests y permite probar el verificador y las
   políticas sin red.

La selección se realiza en la composición (CLI/API) a partir de
`LLM_PROVIDER` (`openai_compat`, `ollama`, `mock`) en `config.py`.

## Motivos

- **Migración sin tocar el núcleo.** El dominio y la aplicación solo ven
  `LLMProvider`. Cambiar de la nube a local es un cambio de configuración y de
  composición.
- **Pruebas deterministas.** `MockProvider` elimina la no determinación del
  modelo y permite comprobar que el verificador rechaza citas fabricadas.
- **Seguridad explícita.** El adaptador remoto es una elección consciente; el
  modo local y el mock son alternativas de primera clase.
- **Portabilidad de formato.** Todos los proveedores devuelven el mismo
  `LLMTriage`; el parsing y la validación no se duplican.

## Consecuencias

**Positivas**

- Un único contrato para nube, local y tests.
- La API key queda encapsulada en el adaptador y se carga desde el entorno.
- Es posible añadir un proveedor nuevo sin modificar detectores, verificador ni
  políticas.
- El modo `mock` permite CI sin secretos ni red.

**Negativas**

- Los proveedores tienen diferencias sutiles (soporte de salida estructurada,
  límites de contexto, formato de errores) que el adaptador debe normalizar.
- Una interfaz demasiado genérica puede ocultar capacidades específicas; se
  prefieren extensiones explícitas antes que un parámetro comodín.
- El coste y la latencia siguen dependiendo del proveedor elegido.

## Manejo de errores

- Timeout, error HTTP o cuota agotada → excepción de infraestructura; el
  hallazgo permanece `pending` y no se inventa una decisión.
- JSON inválido o campos faltantes → error de validación Pydantic; se registra y
  se descarta la propuesta.
- Claims inventados → no son un error del proveedor, sino un caso esperado que
  el verificador marca como no verificado.

## Alternativas consideradas

- **Acoplarse directamente al SDK de OpenAI.** Menos código, pero obliga a
  reescribir la aplicación para Ollama y dificulta los tests sin red.
- **Usar LangChain u otro framework de orquestación.** Añade una dependencia
  grande y oculta el contrato que el proyecto quiere demostrar.
- **Un único adaptador con `if provider == ...`.** Mezcla configuración con
  implementación y complica el testing; se prefiere polimorfismo explícito.

## Criterios de cumplimiento

- `domain/` y `application/` no importan SDKs de LLM.
- `MockProvider` permite ejecutar el flujo de triaje completo en tests.
- Cambiar `LLM_PROVIDER` no requiere editar código de dominio.
- La API key nunca aparece en logs, reportes ni respuestas de la API.

## Revisión

Revisar al añadir un proveedor con capacidades no cubiertas (herramientas,
streaming, embeddings). Cualquier cambio de contrato debe reflejarse en este ADR
y en las pruebas de contrato.
