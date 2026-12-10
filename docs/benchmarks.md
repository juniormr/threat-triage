# Benchmarks

## Objetivo

Medir de forma reproducible el coste de KMP, Rabin-Karp y Aho-Corasick sobre
cargas representativas de logs, compararlos entre sí y contra una referencia de
la biblioteca estándar. Los benchmarks deben respaldar las afirmaciones de
complejidad del proyecto y detectar regresiones, no producir un número de
marketing.

La Fase 1 incluye los tres matchers y el script
`benchmarks/bench_matchers.py`. La tabla final de la sección
[Resultados medidos](#resultados-medidos) se obtuvo ejecutando ese script tres
veces sobre el entorno documentado y publicando la mediana de cada celda.

## Hipótesis

1. Para un patrón y un texto de longitud `n`, KMP y Rabin-Karp se aproximan a
   `O(n + m)` en el caso promedio, con constantes distintas.
2. KMP tiene un coste de preprocesamiento `O(m)` y no retrocede en el texto;
   Rabin-Karp actualiza el hash en `O(1)` pero debe verificar candidatos para
   descartar colisiones.
3. Aho-Corasick construye un autómata en
   `O(sum(|patrones|) * |alfabeto|)` y escanea el texto una sola vez, por lo que
   su ventaja crece con el número de patrones.
4. Para muchos patrones cortos, Aho-Corasick debería dominar; para un solo
   patrón, KMP puede ser competitivo y Rabin-Karp más estable en textos pequeños.
5. `str.find` de CPython, implementado en C, será más rápido en tiempo de pared;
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

Los textos se generan en memoria con una semilla fija; no se usan logs reales.
El corpus sintético versionado vivirá en `data/synthetic/` en la Fase 2.

## Metodología

- Ejecutar `benchmarks/bench_matchers.py` con una semilla fija y registrar el
  resultado de cada corrida.
- Calentar el intérprete antes de medir; usar varias rondas y reportar mediana,
  media, desviación y percentiles.
- Fijar la semilla y el tamaño de entrada; documentar la versión de Python, CPU,
  sistema operativo y flags.
- Medir por separado construcción del matcher, preprocesamiento y búsqueda.
- Verificar la corrección en cada corrida: un benchmark que devuelve resultados
  incorrectos no cuenta.
- Comparar KMP, Rabin-Karp, Aho-Corasick y una referencia (`str.find` o `re`
  cuando aplique) sobre la misma entrada.
- No mezclar tiempo de parseo de logs con tiempo de búsqueda.
- Calentar una vez por matcher y ajustar las repeticiones al tamaño del texto;
  documentar el número usado.

Comando:

```bash
python benchmarks/bench_matchers.py          # matriz completa (10^3 a 10^6)
python benchmarks/bench_matchers.py --quick  # solo 10^3 y 10^4
```

El script usa `time.perf_counter`, valida que los tres matchers devuelvan las
mismas coincidencias y reporta tiempos medios por búsqueda.

## Métricas

| Métrica | Unidad | Uso |
|---|---|---|
| Tiempo de pared | ms | Comparación principal entre algoritmos. |
| Throughput | MB/s | Capacidad de procesamiento de logs. |
| Memoria pico | MB | Coste de la tabla LPS y del autómata de Aho-Corasick. |
| Coincidencias | conteo | Validación de corrección. |
| Tasa de colisiones | % | Solo Rabin-Karp; justifica la verificación. |
| Escalado | pendiente | Ajuste empírico frente a `n` y `m`. |

## Resultados medidos

**Entorno de medición**

```text
commit: 02c9f1c (antes del commit de la Fase 5)
python: 3.12.0
uv: no aplica (ejecución directa con .venv/Scripts/python.exe)
CPU: Intel64 Family 6 Model 141 Stepping 1, GenuineIntel (12 CPUs lógicas)
OS: Windows 11 10.0.26300
comando: python benchmarks/bench_matchers.py
semilla: 2026
tamaño de entrada: 10^3, 10^4, 10^5 y 10^6 caracteres
patrones: 1, 10 y 50
repeticiones por búsqueda: 5 (10^3), 3 (10^4), 2 (10^5), 1 (10^6)
rondas: 3 ejecuciones completas; la tabla muestra la mediana por celda
```

Todos los matchers devolvieron exactamente las mismas coincidencias en cada
celda; el script aborta si KMP, Rabin-Karp y Aho-Corasick discrepan. Los tiempos
son milisegundos por búsqueda (media de la celda en cada ronda, mediana entre
rondas). El throughput se calcula como `n / tiempo` y se expresa en MB/s
asumiendo 1 carácter = 1 byte, por lo que es una cota conservadora para texto
ASCII.

| Texto (n) | Patrones (m) | KMP (ms) | Rabin-Karp (ms) | Aho-Corasick (ms) | KMP (MB/s) | Rabin-Karp (MB/s) | Aho-Corasick (MB/s) | Correcto |
|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 1 000 | 1 | 0.066 | 0.402 | 0.114 | 15.15 | 2.49 | 8.77 | ✅ |
| 1 000 | 10 | 0.612 | 2.054 | 0.498 | 1.63 | 0.49 | 2.01 | ✅ |
| 1 000 | 50 | 3.138 | 3.212 | 3.080 | 0.32 | 0.31 | 0.32 | ✅ |
| 10 000 | 1 | 0.601 | 3.221 | 0.975 | 16.64 | 3.10 | 10.26 | ✅ |
| 10 000 | 10 | 6.076 | 19.923 | 1.274 | 1.65 | 0.50 | 7.85 | ✅ |
| 10 000 | 50 | 30.264 | 30.923 | 3.950 | 0.33 | 0.32 | 2.53 | ✅ |
| 100 000 | 1 | 6.185 | 33.537 | 9.412 | 16.17 | 2.98 | 10.62 | ✅ |
| 100 000 | 10 | 60.016 | 166.877 | 9.892 | 1.67 | 0.60 | 10.11 | ✅ |
| 100 000 | 50 | 317.985 | 311.219 | 12.295 | 0.31 | 0.32 | 8.13 | ✅ |
| 1 000 000 | 1 | 59.827 | 319.566 | 92.854 | 16.71 | 3.13 | 10.77 | ✅ |
| 1 000 000 | 10 | 594.850 | 2 620.332 | 93.044 | 1.68 | 0.38 | 10.75 | ✅ |
| 1 000 000 | 50 | 2 986.287 | 3 063.371 | 94.205 | 0.33 | 0.33 | 10.62 | ✅ |

> El script actual no incluye una referencia `str.find`; no se publican números
> de referencia que no hayan sido medidos con el mismo arnés. La comparación
> cuantitativa se limita a las tres implementaciones del proyecto.

## Análisis

- **Un patrón (m = 1).** KMP es el más rápido en todas las escalas
  (≈ 60 ms para 10^6 caracteres), seguido de Aho-Corasick (≈ 93 ms) y
  Rabin-Karp (≈ 320 ms). Con un solo patrón, el autómata no amortiza su coste
  de construcción y el rolling hash de Rabin-Karp paga un mayor coste constante
  en Python.
- **Muchos patrones (m = 50).** Aho-Corasick domina: ≈ 94 ms frente a ≈ 3 s de
  KMP y Rabin-Karp para 10^6 caracteres. KMP y Rabin-Karp buscan cada patrón por
  separado, así que su tiempo crece con `m`; Aho-Corasick escanea el texto una
  sola vez y paga sobre todo el coste del autómata.
- **Escalado con n.** Las tres implementaciones muestran un crecimiento
  aproximadamente lineal al multiplicar el texto por 10. En KMP el throughput
  ronda 15–17 MB/s con un patrón y cae a ≈ 0.3 MB/s con 50 patrones. En
  Aho-Corasick se mantiene en ≈ 8–11 MB/s para el rango medido.
- **Rendimiento en textos pequeños.** Para 1 000 caracteres los tiempos están
  por debajo de 4 ms en todos los casos y el ruido del intérprete pesa más; las
  diferencias no deben extrapolarse sin repetir la medición.
- **Correctitud.** Las tres implementaciones produjeron el mismo número de
  coincidencias en las 12 celdas (1, 10 y 50 coincidencias según el caso). La
  implementación es de Python puro: las conclusiones aplican a este stack y no
  a una biblioteca nativa.

## Limitaciones de esta medición

- No se midió memoria pico ni tasa de colisiones de Rabin-Karp.
- No se incluyó la carga `adversarial` (`aaaa...` contra `aaab`) ni texto
  Unicode; están cubiertas por pruebas unitarias y diferenciales, pero no por
  esta tabla de tiempos.
- Los valores corresponden a una máquina de desarrollo concreta; deben
  reproducirse antes de compararlos con otra línea base.
- La tabla se generó con una única semilla y tres rondas. Para decisiones de
  producción conviene ampliar el número de rondas y fijar la afinidad de CPU.

## Criterios de aceptación

- El 100 % de los benchmarks valida las coincidencias contra la referencia.
- KMP, Rabin-Karp y Aho-Corasick coinciden en resultados para todas las cargas,
  incluidas coincidencias solapadas y cadenas vacías.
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
- El autómata de Aho-Corasick completa transiciones para todo el alfabeto, por
  lo que puede consumir más memoria que un trie disperso en alfabetos grandes.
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
