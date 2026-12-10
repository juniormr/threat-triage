# ADR 0001 — Python para el núcleo

- **Estado:** Aceptado
- **Fecha:** 2026-12-08
- **Decisores:** Autor del proyecto
- **Contexto técnico:** Motor de triaje con algoritmos de búsqueda, API HTTP,
  validación de esquemas y adaptadores de LLM.

## Contexto

El proyecto necesita implementar KMP, Rabin-Karp y Aho-Corasick con fines
demostrativos, exponer una API tipada, persistir hallazgos y hablar con
proveedores de LLM heterogéneos. El objetivo es de portafolio y aprendizaje:
importa la claridad de los algoritmos, la calidad de las pruebas y la velocidad
para iterar, no el rendimiento de un servicio de escala masiva.

Python 3.12 ofrece tipado moderno, un ecosistema de validación y pruebas muy
maduro, y los SDKs de LLM mejor mantenidos. Sin embargo, la búsqueda de patrones
es CPU-bound y Python tiene un coste por operación alto en comparación con Rust,
Go o C++. La decisión debe reconocer ese límite desde el principio.

## Decisión

Usar **Python 3.12** como lenguaje del núcleo, la API, la CLI y las pruebas.

- Gestionar el proyecto con **uv** y `pyproject.toml`.
- Implementar KMP, Rabin-Karp y Aho-Corasick en Python puro en la Fase 1, con
  tipos y docstrings que hagan explícita la complejidad.
- Medir con `pytest-benchmark` antes de considerar cualquier optimización.
- Mantener la interfaz `PatternMatcher` estable para poder sustituir una
  implementación por una extensión nativa sin cambiar el dominio.

## Motivos

1. **Ecosistema de IA y validación.** Pydantic v2, FastAPI, el SDK de OpenAI y
   las herramientas de pruebas reducen el código de infraestructura y permiten
   concentrar el esfuerzo en el verificador y los algoritmos.
2. **Velocidad de desarrollo.** Un solo lenguaje para dominio, API, CLI, tests y
   benchmarks simplifica el proyecto y la incorporación de colaboradores.
3. **Legibilidad para el propósito del portafolio.** KMP, Rabin-Karp y
   Aho-Corasick se leen como algoritmos, no como adaptaciones de bajo nivel. Los
   benchmarks y las pruebas diferenciales demuestran el rigor sin ocultarlo tras
   un framework.
4. **Suficiente para el MVP.** Un lote de logs sintéticos y un servidor local no
   justifican la complejidad operativa de un segundo lenguaje.

## Consecuencias

**Positivas**

- Iteración rápida y una única cadena de herramientas.
- Pruebas de propiedades y diferenciales sencillas con Hypothesis.
- Integración natural con FastAPI, SQLModel y Typer.
- Migración futura posible gracias al contrato de matcher.

**Negativas**

- Los benchmarks de Python no representan el máximo rendimiento alcanzable.
- El GIL limita el paralelismo CPU-bound; habrá que usar procesos o extensiones
  nativas si el volumen crece.
- Es necesario vigilar el rendimiento de las operaciones por carácter.

## Alternativas consideradas

- **Rust o Go para todo el núcleo.** Mejor rendimiento, pero mucho más coste de
  desarrollo y un ecosistema de LLM/validación menos directo para este caso.
- **Python para la API y Rust para los matchers desde el día uno.** Excelente
  rendimiento, pero introduce FFI, compilación cruzada y complejidad de build
  antes de tener medidas que lo justifiquen.
- **Node/TypeScript para todo.** Buen frontend, pero menos adecuado para el
  análisis de datos y los algoritmos clásicos que se quieren demostrar.

## Cuándo mover un módulo a nativo

La migración se evaluará solo con evidencia de profiling y umbrales acordados:

1. Un benchmark representativo muestra que el matcher es el cuello de botella y
   supera el presupuesto de latencia objetivo (por ejemplo, p95 > 250 ms para un
   lote de 10 MB en hardware de referencia).
2. El coste de la llamada al LLM ya no domina el tiempo total y la detección
   pasa a ser el factor limitante.
3. Existe una implementación nativa que respeta exactamente el contrato
   `PatternMatcher`, incluida la semántica de índices y coincidencias solapadas.
4. Las pruebas diferenciales contra la versión Python siguen pasando al 100 %.

El primer candidato sería una extensión Rust (PyO3) o Cython para los matchers.
La API, el dominio de decisión y los adaptadores permanecerían en Python.

## Revisión

Revisar al finalizar la Fase 5, cuando existan benchmarks comparativos y datos
sintéticos con mutantes. Cualquier cambio debe acompañarse de un nuevo ADR.
