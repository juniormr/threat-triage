"""Persistencia local con SQLite y SQLModel.

SQLite es suficiente para el MVP: un único archivo, sin servidor y fácil de
inspeccionar. SQLModel combina los modelos Pydantic con SQLAlchemy, lo que
reduce la duplicación entre esquemas de API y tablas.
"""

from __future__ import annotations

from pathlib import Path

from threat_triage.domain.models import Event, Finding


class SQLiteStorage:
    """Almacén de eventos y hallazgos sobre SQLite.

    La implementación de Fase 2 definirá las tablas con SQLModel, gestionará
    sesiones por operación y habilitará claves foráneas. Las migraciones se
    posponen hasta que el esquema se estabilice.
    """

    def __init__(self, db_path: str | Path) -> None:
        """Registra la ruta de la base de datos.

        Args:
            db_path: Ruta al archivo SQLite. Se creará al inicializar.
        """

        self.db_path = Path(db_path)

    def initialize(self) -> None:
        """Crea el archivo y las tablas si no existen.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("SQLiteStorage.initialize se implementará en la Fase 2.")

    def save_event(self, event: Event) -> None:
        """Persiste un evento normalizado.

        Args:
            event: Evento a guardar.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("SQLiteStorage.save_event se implementará en la Fase 2.")

    def save_finding(self, finding: Finding) -> None:
        """Persiste un hallazgo y su decisión actual.

        Args:
            finding: Hallazgo a guardar.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("SQLiteStorage.save_finding se implementará en la Fase 2.")

    def list_findings(self) -> list[Finding]:
        """Recupera todos los hallazgos almacenados.

        Returns:
            Hallazgos en orden de inserción.

        Raises:
            NotImplementedError: La implementación corresponde a la Fase 2.
        """

        raise NotImplementedError("SQLiteStorage.list_findings se implementará en la Fase 2.")
