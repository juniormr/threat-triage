# ADR 0002 — Arquitectura hexagonal

- **Estado:** Aceptado
- **Fecha:** 2026-12-08
- **Decisores:** Autor del proyecto
- **Contexto técnico:** Dominio algorítmico, API, CLI, persistencia y proveedores
  de LLM intercambiables.

## Contexto

El proyecto debe demostrar que el valor no está en un framework ni en un
proveedor de LLM concreto, sino en las reglas deterministas de detección y
verificación. Sin una frontera clara, es fácil que la lógica de decisión termine
acoplada a FastAPI, a SQLModel o al SDK de OpenAI, y que las pruebas requieran
red, base de datos o credenciales.

Además, el proyecto prevé cambios deliberados de infraestructura:

- SQLite en el MVP, posible PostgreSQL en el futuro.
- OpenAI-compatible en la nube, Ollama en local y un mock en pruebas.
- CLI primero, API y frontend después.
- Un servidor MCP opcional en la Fase 5.

## Decisión

Adoptar **arquitectura hexagonal (puertos y adaptadores)** con cuatro capas:

```text
interfaces  →  application  →  domain
                     ↑
                adapters (implementan puertos)
```

Reglas concretas:

1. `domain/` contiene modelos, matchers, detectores, verificador y políticas. No
   importa frameworks, SDKs ni módulos de otras capas.
2. `application/` orquesta casos de uso y depende de contratos abstractos.
3. `adapters/` implementa los contratos: parser nginx, proveedores LLM,
   SQLModel/SQLite.
4. `interfaces/` compone las dependencias concretas y traduce CLI/HTTP a casos
   de uso.
5. Las dependencias se inyectan en los bordes; el dominio recibe datos, no
   clientes.

La estructura de carpetas refleja estas fronteras:

```text
src/threat_triage/
├── domain/
├── application/
├── adapters/
│   ├── parsers/
│   ├── llm/
│   └── storage/
└── interfaces/
```

## Motivos

- **Testabilidad.** KMP, Rabin-Karp, Aho-Corasick, el verificador y las
  políticas se prueban sin red, sin SQLite y sin FastAPI. Los tests son rápidos
  y deterministas.
- **Intercambiabilidad del LLM.** `LLMProvider` permite pasar de OpenAI a Ollama
  o a un mock cambiando la composición, no el núcleo.
- **Intercambiabilidad del almacenamiento.** `SQLiteStorage` puede sustituirse
  por PostgreSQL sin filtrar SQL al dominio.
- **Aislamiento del dominio.** Las reglas de negocio no se mezclan con detalles
  de serialización HTTP ni con transacciones.
- **Narrativa de portafolio.** La estructura hace visible el diseño y permite
  explicar por qué cada pieza existe.

## Consecuencias

**Positivas**

- Pruebas unitarias y de propiedades sin infraestructura.
- Menor coste de cambio de proveedor o base de datos.
- Fronteras claras para el modelo de amenazas y la auditoría.
- Posibilidad de añadir MCP como una interfaz más, sin duplicar el núcleo.

**Negativas**

- Más archivos y algo de mapeo entre modelos de dominio y de persistencia.
- La composición explícita requiere disciplina y puede parecer ceremoniosa en un
  MVP pequeño.
- Riesgo de sobreingeniería si se añaden puertos para casos que no cambian.

## Alternativas consideradas

- **Arquitectura en capas tradicional (controller → service → repository).**
  Más simple al inicio, pero el dominio tiende a depender de ORM y frameworks.
- **Clean Architecture completa con entidades, use cases e interactors
  separados.** Similar en espíritu, con más capas y vocabulario para un proyecto
  de este tamaño.
- **Monolito sin fronteras.** Rápido de arrancar, pero difícil de probar y de
  explicar; contradice el objetivo de auditabilidad.

## Criterios de cumplimiento

- Ningún archivo de `domain/` importa `fastapi`, `typer`, `sqlmodel`, `openai` ni
  módulos de `adapters/` o `interfaces/`.
- Los tests del dominio no requieren red ni base de datos.
- Cambiar de matcher o de proveedor LLM no obliga a editar detectores,
  verificador ni políticas.
- La API y la CLI pueden ejecutar el mismo caso de uso sin duplicar reglas.

## Revisión

Revisar si el número de puertos crece sin uso real o si una capa empieza a
depender de detalles de otra. La arquitectura debe servir al proyecto, no al
revés.
