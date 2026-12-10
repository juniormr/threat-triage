"""Adaptadores de infraestructura.

Implementan los puertos que el dominio y la aplicación necesitan: parsers de
logs, carga de reglas, proveedores de LLM y almacenamiento. Ningún módulo de
capas internas debe importar implementaciones concretas de este paquete.
"""

from threat_triage.adapters.rules import RuleCatalogError, load_rules

__all__ = ["RuleCatalogError", "load_rules"]
