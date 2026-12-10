# Roadmap

Cinco fases incrementales. Cada una produce algo ejecutable, verificable y
documentado; no se avanza con stubs silenciosos. El estado se actualiza al
cerrar cada fase.

## Estado actual

- **Fase 1 completada en su núcleo.** Estructura hexagonal, configuración,
  contratos, documentación, tooling y esqueleto de frontend completados. Los
  tres matchers están implementados con pruebas unitarias, diferenciales y un
  benchmark comparativo. Quedan pendientes el comando `bench` de la CLI y la
  publicación de mediciones en `docs/benchmarks.md`.
- **Fase 2 en curso.** Cargador YAML, parser nginx, detector de firmas,
  servicios de ingesta y detección, y comando `scan` implementados. Faltan
  `RateDetector`, persistencia y reportes.
- Las fases 3–5 están planificadas y sin implementar.

## Fase 1 — Núcleo algorítmico

**Objetivo:** implementar KMP, Rabin-Karp y Aho-Corasick desde cero, demostrar
su corrección y medir su comportamiento.

### Entregables

- [x] `Match` y contrato `PatternMatcher` estables, con orden canónico y
  tratamiento explícito de patrones vacíos y duplicados.
- [x] `KMPMatcher.build_lps` y `KMPMatcher.search` con complejidad `O(n+m)`.
- [x] `RabinKarpMatcher.hash` y `RabinKarpMatcher.search` con rolling hash y
  verificación de colisiones.
- [x] `AhoCorasickMatcher` con trie, enlaces de fallo y escaneo único del texto.
- [x] Pruebas unitarias: patrón vacío, texto vacío, coincidencia al inicio, al
  final, solapada, repetida, Unicode y sin coincidencias.
- [ ] Pruebas de propiedades con Hypothesis contra una referencia ingenua
  (`str.find` o búsqueda exhaustiva).
- [x] Pruebas diferenciales KMP vs Rabin-Karp vs Aho-Corasick sobre corpus
  generados, incluido Rabin-Karp con colisiones forzadas.
- [x] Benchmark comparativo en `benchmarks/bench_matchers.py` para 10^3–10^6
  caracteres y 1, 10 y 50 patrones.
- [ ] Comando `threat-triage bench` funcional con salida legible.
- [ ] `docs/benchmarks.md` actualizado con mediciones reales.

### Done cuando

- Todos los tests pasan en local y en CI.
- KMP, Rabin-Karp y Aho-Corasick devuelven exactamente las mismas
  coincidencias que la referencia en los casos generados.
- No queda ningún `NotImplementedError` en `domain/matchers/`.
- Existe una tabla de benchmarks reproducible con entorno y commit.
- La complejidad está documentada y contrastada con las mediciones.

## Fase 2 — Detección determinista

**Objetivo:** convertir eventos y reglas YAML en hallazgos reproducibles y
exponerlos por CLI.

### Entregables

- [x] Cargador de `rules/signatures.yaml` con validación Pydantic y errores
  claros.
- [x] `SignatureDetector` que use el matcher seleccionado y genere `Finding`
  deterministas.
- [ ] `RateDetector` con ventana temporal y umbral configurables.
- [x] `NginxParser` para el formato combinado, con fixtures sintéticos.
- [ ] Persistencia SQLModel: tablas de eventos, reglas y hallazgos; inicialización
  idempotente.
- [x] `IngestService` y `DetectService` implementados con inyección de
  dependencias.
- [x] Comando `threat-triage scan` funcional con salida JSON o tabla.
- [x] Tests unitarios, de integración y de propiedades sobre detección.
- [x] Datos sintéticos en `data/synthetic/` con casos benignos y maliciosos.

### Done cuando

- `scan` procesa un archivo sintético y genera hallazgos estables entre
  ejecuciones.
- Las reglas inválidas fallan antes de procesar el lote.
- Las líneas malformadas no detienen el resto del archivo.
- Los hallazgos se persisten y pueden recuperarse.
- La cobertura de los detectores y del parser es adecuada y los tests no
  requieren red.

## Fase 3 — Triaje verificable

**Objetivo:** cerrar el ciclo “LLM propone, verificador decide” con proveedores
reales y un mock determinista.

### Entregables

- [ ] `OpenAICompatProvider` usando el SDK con `base_url`, `api_key` y `model`.
- [ ] `OllamaProvider` apuntando a `localhost:11434/v1`.
- [ ] `MockProvider` usado en tests y en el modo de desarrollo por defecto.
- [ ] Prompt de sistema con delimitación explícita del contexto y salida
  estructurada.
- [ ] `ClaimVerifier.verify` implementado: evento existente + cita literal.
- [ ] `policies.decide` con tabla determinista y cobertura completa de ramas.
- [ ] `TriageService` que orqueste proveedor, verificador y política.
- [ ] Comandos `triage`, `verify` y `report` funcionales.
- [ ] Tests de inyección de prompt, citas inventadas, evento inexistente y
  respuesta JSON inválida.
- [ ] Reporte con severidad, claims verificados/no verificados y decisión.

### Done cuando

- Una propuesta crítica sin claims verificados no escala.
- Una cita inventada queda registrada como no verificada y no altera la
  decisión.
- El flujo completo funciona sin red con `MockProvider`.
- Las pruebas no dependen de una API key ni de un modelo remoto.
- El reporte permite reconstruir la decisión desde la evidencia.

## Fase 4 — API + Frontend

**Objetivo:** exponer el motor y construir una interfaz usable para revisar
hallazgos y decisiones.

### Entregables

- [ ] Endpoints reales de `/findings`, `/rules`, `/triage`, `/metrics`,
  `/config` y `/scan`.
- [ ] Esquemas Pydantic de request/response y validación de errores.
- [ ] Persistencia conectada a la API; paginación y filtros básicos.
- [ ] Composición de dependencias y manejo de fallos del LLM.
- [ ] Rate limiting y CORS restringido a localhost en desarrollo.
- [ ] DashboardPage con métricas agregadas.
- [ ] Página de hallazgos con lista, detalle, claims y decisión.
- [ ] Hooks de TanStack Query y esquemas Zod alineados con la API.
- [ ] Componentes shadcn/ui para tabla, badges, diálogos y estados vacíos.
- [ ] Tests de API y de integración end-to-end.

### Done cuando

- Se puede ingerir un archivo sintético, escanearlo, triarlo y ver el resultado
  desde el frontend.
- Los estados de carga, error y vacío están cubiertos.
- El contrato de la API está documentado en OpenAPI y validado en el cliente.
- La demo funciona con `docker compose up --build`.

## Fase 5 — MCP + benchmarks + mutantes

**Objetivo:** abrir el motor a agentes y elevar el rigor experimental.

### Entregables

- [ ] Servidor MCP usando el SDK opcional, con herramientas de solo lectura:
  `list_findings`, `get_finding`, `verify_claim`, `get_metrics`.
- [ ] Autenticación o restricción de acceso documentada para el servidor MCP.
- [ ] Benchmarks comparativos KMP vs Rabin-Karp vs Aho-Corasick vs referencia,
  con resultados reproducibles y análisis de escalado.
- [ ] Generador de datos sintéticos con mutantes (ofuscación, codificación,
  ruido benigno) y etiquetas de verdad.
- [ ] Métricas de precisión, recall y falsos positivos sobre el corpus mutante.
- [ ] Pruebas de mutación del verificador y de las políticas.
- [ ] Documentación final y guía de demo.

### Done cuando

- Un cliente MCP puede listar hallazgos y verificar un claim sin acceso directo
  a SQLite.
- Los benchmarks se reproducen con un comando y sostienen las conclusiones del
  documento.
- El corpus mutante tiene verdad conocida y métricas publicadas.
- El 100 % de los mutantes del verificador son detectados por los tests.
- La demo de portafolio está documentada de principio a fin.

## Dependencias entre fases

```text
Fase 1 ──► Fase 2 ──► Fase 3 ──► Fase 4 ──► Fase 5
   │           │           │           │
   └─ matchers └─ reglas   └─ triaje   └─ API/UI
```

- La Fase 3 no puede cerrarse sin la Fase 2: el verificador necesita eventos y
  hallazgos reales.
- La Fase 4 consume la Fase 3; no debe duplicar la lógica de decisión.
- La Fase 5 reutiliza benchmarks y datos de las fases 1 y 2.

## Riesgos del plan

- **Sobreingeniería temprana.** Se mitiga entregando una capa funcional por fase
  y evitando abstracciones sin un caso de uso concreto.
- **Dependencia de un proveedor LLM.** El mock y Ollama permiten avanzar sin
  claves ni cuotas.
- **Benchmarks no representativos.** Se documentan cargas, entorno y límites;
  no se comparan peras con manzanas.
- **Alcance del frontend.** La Fase 4 se limita a las vistas necesarias para
  demostrar el flujo; no se construye un producto completo.

## Fuera de alcance

- Respuesta automática a incidentes o bloqueo de tráfico.
- Multiusuario, RBAC y multi-tenant.
- Entrenamiento o fine-tuning de modelos.
- Despliegue en cloud con alta disponibilidad.

## Cómo contribuir al roadmap

Cada entregable debe incluir código, tests y documentación. Al cerrar una fase:

1. Actualizar los checkboxes de este documento.
2. Añadir el ADR correspondiente si hubo una decisión estructural.
3. Publicar benchmarks o métricas si aplica.
4. Verificar que `make test`, `make lint` y la demo funcionan desde cero.
