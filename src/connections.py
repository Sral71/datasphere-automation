"""Connection management – create, validate, bulk-deploy."""
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.connections")

_API = "/api/v1/dwc/catalog/connections"


class ConnectionManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    def list(self, space_id: str | None = None) -> list[dict]:
        path = f"{_API}?spaceId={space_id}" if space_id else _API
        data = self._c.get(path)
        conns = data.get("value", data) if isinstance(data, dict) else data
        log.info("Found %d connection(s)", len(conns))
        return conns

    def get(self, connection_name: str, space_id: str) -> dict:
        return self._c.get(f"{_API}/{connection_name}?spaceId={space_id}")

    def create(self, definition: dict) -> dict:
        name = definition.get("connectionId", definition.get("name", "?"))
        log.info("Creating connection: %s", name)
        result = self._c.post(_API, definition)
        log.info("Connection created: %s", name)
        return result

    def update(self, connection_name: str, space_id: str, changes: dict) -> dict:
        log.info("Updating connection: %s", connection_name)
        return self._c.patch(f"{_API}/{connection_name}?spaceId={space_id}", changes)

    def delete(self, connection_name: str, space_id: str) -> None:
        log.warning("Deleting connection: %s", connection_name)
        self._c.delete(f"{_API}/{connection_name}?spaceId={space_id}")

    def validate(self, connection_name: str, space_id: str) -> dict:
        """Test an existing connection and return the result."""
        log.info("Validating connection: %s", connection_name)
        result = self._c.post(
            f"{_API}/{connection_name}/validate",
            {"spaceId": space_id},
        )
        status = result.get("status", "UNKNOWN")
        log.info("Connection %s validation: %s", connection_name, status)
        return result

    def create_from_file(self, path: str | Path, dry_run: bool = False) -> list[dict]:
        """
        Bulk-create connections from a JSON template file.

        Template format:
            { "connections": [ <connection definition>, ... ] }
        """
        definitions = json.loads(Path(path).read_text())["connections"]
        log.info("Loaded %d connection definition(s) from %s", len(definitions), path)
        results = []
        for defn in definitions:
            if dry_run:
                log.info("[DRY-RUN] Would create connection: %s", defn.get("name", "?"))
                results.append({"dry_run": True, "definition": defn})
            else:
                results.append(self.create(defn))
        return results

    def validate_all(self, space_id: str) -> list[dict]:
        """Validate every connection in a space and return a status report."""
        conns = self.list(space_id)
        report = []
        for c in conns:
            name = c.get("connectionId", c.get("name", "?"))
            try:
                result = self.validate(name, space_id)
                report.append({"connection": name, "status": result.get("status"), "detail": result})
            except Exception as exc:
                log.error("Validation failed for %s: %s", name, exc)
                report.append({"connection": name, "status": "ERROR", "error": str(exc)})
        return report
