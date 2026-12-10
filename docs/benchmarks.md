# Benchmarks

## Objetivo

Medir de forma reproducible el coste de KMP y Rabin-Karp sobre cargas
representativas de logs, compararlos entre sí y contra una referencia de la
biblioteca estándar. Los benchmarks deben respaldar las afirmaciones de
complejidad del proyecto y detectar regresiones, no producir un número de
marketing.

En la Fase 1 solo existe la infraestructura de medición; los resultados se
publicarán cuando las implementaciones estén completas.

## Hipótesis

1. Para un patrón y un texto de longitud `n`, ambos algoritmos se aproximan a
   `O(n + m)` en el caso promedio, con constantes distintas.
2. KMP tiene un coste de preprocesamiento `O(m)` y no retrocede en el texto;
   Rabin-Karp actualiza el hash en `O(1)` pero debe verificar candidatos para
   descartar colisiones.
3. Para muchos patrones cortos, Rabin-Karp puede reducir comparaciones; para
   textos pequeños o patrones con muchas colisiones, KMP puede ser más estable.
4. `str.find` de CPython, implementado en C, será más rápido en tiempo de pared;
   se usa como referencia de corrección y como cota práctica, no como objetivo
   a superar en Python puro.

## Cargas de trabajo

| Workload | Texto | Patrones | Propósito |
|---|---|---|---|
| `single-short` | 1 KB–1 MB de log sintético | 1 patrón de 8–16 caracteres | Medir el caso base y el arranque. |
| `single-long` | 1–10 MB | 1 patrón de 32–128 caracteres | Evaluar el peso del preprocesamiento. |
| `multi-rule` | 1 MB | 10–100 patrones | Simular el catálogo real de firmas. |
| `adversarial` | Repeticiones tipo `aaaa...` | Patrón `aaab` | Forzar comparaciones y colisiones; validar el peor caso. |
| `unicode` | Texto UTF-8 con acentos y emojis | Patrones ASCII y no ASCII | Comprobar semántica de índices y coste. |
| `empty-edge` | Vacío, 1 carácter, patrón vacío | Casos límite | Verificar contrato y robustez. |

Los textos se generan con un script determinista a partir de una semilla. No se
usan logs reales. El corpus vivirá en `data/synthetic/` y los generadores en
`benchmarks/` cuando se implementen.

## Metodología

- Ejecutar con `pytest-benchmark` y un `--benchmark-json` versionado por corrida.
- Calentar el intérprete antes de medir; usar varias rondas y reportar mediana,
  media, desviación y percentiles.
- Fijar la semilla y el tamaño de entrada; documentar la versión de Python, CPU,
  sistema operativo y flags.
- Medir por separado construcción del matcher, preprocesamiento y búsqueda.
- Verificar la corrección en cada corrida: un benchmark que devuelve resultados
  incorrectos no cuenta.
- Comparar KMP, Rabin-Karp y una referencia (`str.find` o `re` cuando aplique)
  sobre la misma entrada.
- No mezclar tiempo de parseo de logs con tiempo de búsqueda.
- Ejecutar al menos 5 repeticiones y descartar la primera si el calentamiento no
  está controlado.

Comando previsto:

```bash
uv run pytest benchmarks --benchmark-only --benchmark-json=benchmark-results.json
```

## Métricas

| Métrica | Unidad | Uso |
|---|---|---|
| Tiempo de pared | ms | Comparación principal entre algoritmos. |
| Throughput | MB/s | Capacidad de procesamiento de logs. |
| Memoria pico | MB | Coste de la tabla LPS y de las estructuras auxiliares. |
| Coincidencias | conteo | Validación de corrección. |
| Tasa de colisiones | % | Solo Rabin-Karp; justifica la verificación. |
| Escalado | pendiente | Ajuste empírico frente a `n` y `m`. |

## Tabla de resultados (pendiente)

| Workload | Implementación | n | m | Mediana (ms) | Throughput (MB/s) | Memoria (MB) | Correcto |
|---|---|---:|---:|---:|---:|---:|---|
| `single-short` | KMP | — | — | — | — | — | — |
| `single-short` | Rabin-Karp | — | — | — | — | — | — |
| `single-short` | `str.find` | — | — | — | — | — | — |
| `multi-rule` | KMP | — | — | — | — | — | — |
| `multi-rule` | Rabin-Karp | — | — | — | — | — | — |
| `adversarial` | KMP | — | — | — | — | — | — |
| `adversarial` | Rabin-Karp | — | — | — | — | — | — |

La tabla se completará en la Fase 1. No se publicarán números estimados como si
fueran mediciones.

## Criterios de aceptación

- El 100 % de los benchmarks valida las coincidencias contra la referencia.
- KMP y Rabin-Karp coinciden en resultados para todas las cargas, incluidas
  coincidencias solapadas y cadenas vacías.
- El escalado observado es consistente con la complejidad documentada; las
  desviaciones se explican (colisiones, memoria, overhead de Python).
- Una regresión superior al 20 % en la mediana de un workload representativo
  falla la comparación contra la línea base.
- Los resultados incluyen entorno, commit, semilla y comando exacto.

## Riesgos y limitaciones

- El ruido del sistema operativo y del recolector de basura puede dominar en
  textos pequeños; se usarán tamaños suficientes y repeticiones.
- Python puro no representa el rendimiento de una implementación nativa; las
  conclusiones se limitan al stack elegido.
- Las colisiones de Rabin-Karp dependen de la base y el módulo; se documentarán
  los parámetros y se probarán casos adversarios.
- Los benchmarks no miden el coste del LLM, que se analizará por separado en la
  Fase 3.

## Reproducibilidad

Cada reporte debe incluir:

```text
commit:
python:
uv:
CPU:
OS:
comando:
semilla:
tamaño de entrada:
repeticiones:
```

Los artefactos JSON se guardarán fuera de Git o en un directorio ignorado; el
resumen legible se incorporará a este documento al cerrar la fase.
