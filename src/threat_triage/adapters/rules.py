"""Carga del catálogo YAML de reglas de detección.

El catálogo es un documento YAML con una lista de reglas. Este adaptador lo
lee, lo valida con el modelo de dominio ``Rule`` y devuelve objetos listos para
el detector de firmas. Ningún módulo de capas internas importa ``yaml``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from threat_triage.domain.models import Rule


class RuleCatalogError(ValueError):
    """El catálogo no existe, no es YAML válido o contiene reglas inválidas."""


def load_rules(path: Path | str) -> list[Rule]:
    """Carga y valida el catálogo de reglas desde un archivo YAML.

    Args:
        path: Ruta al archivo ``signatures.yaml``.

    Returns:
        Reglas validadas en el orden en que aparecen en el catálogo.

    Raises:
        RuleCatalogError: Si el archivo no existe, no es una lista de objetos o
            alguna regla incumple el esquema de dominio.
    """

    filepath = Path(path)
    try:
        contents = filepath.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise RuleCatalogError(f"No existe el catálogo de reglas: {filepath}") from exc

    try:
        document: Any = yaml.safe_load(contents)
    except yaml.YAMLError as exc:
        raise RuleCatalogError(f"YAML inválido en {filepath}: {exc}") from exc

    if document is None:
        raise RuleCatalogError(f"El catálogo de reglas está vacío: {filepath}")
    if not isinstance(document, list):
        raise RuleCatalogError(f"El catálogo debe ser una lista de reglas: {filepath}")

    rules: list[Rule] = []
    for index, entry in enumerate(document, start=1):
        if not isinstance(entry, dict):
            raise RuleCatalogError(f"Regla #{index} inválida en {filepath}: se esperaba un objeto")
        try:
            rules.append(Rule.model_validate(entry))
        except ValidationError as exc:
            raise RuleCatalogError(f"Regla #{index} inválida en {filepath}: {exc}") from exc

    return rules


__all__ = ["RuleCatalogError", "load_rules"]
