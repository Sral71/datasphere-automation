"""Space management – CRUD + bulk operations."""
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.spaces")

_API = "/api/v1/dwc/catalog/spaces"


class SpaceManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    # ── Read ──────────────────────────────────────────────────────────────────

    def list(self) -> list[dict]:
        """Return all spaces visible to the current user."""
        data = self._c.get(_API)
        spaces = data.get("value", data) if isinstance(data, dict) else data
        log.info("Found %d space(s)", len(spaces))
        return spaces

    def get(self, space_id: str) -> dict:
        """Fetch full details for a single space."""
        return self._c.get(f"{_API}/{space_id}")

    # ── Write ─────────────────────────────────────────────────────────────────

    def create(self, definition: dict) -> dict:
        """Create a space from a definition dict."""
        name = definition.get("spaceDefinition", {}).get("label", definition.get("name", "?"))
        log.info("Creating space: %s", name)
        result = self._c.post(_API, definition)
        log.info("Space created: %s", name)
        return result

    def update(self, space_id: str, changes: dict) -> dict:
        """Patch an existing space's settings."""
        log.info("Updating space: %s", space_id)
        return self._c.patch(f"{_API}/{space_id}", changes)

    def delete(self, space_id: str) -> None:
        """Permanently delete a space."""
        log.warning("Deleting space: %s", space_id)
        self._c.delete(f"{_API}/{space_id}")
        log.info("Space deleted: %s", space_id)

    # ── Bulk ──────────────────────────────────────────────────────────────────

    def create_from_file(self, path: str | Path, dry_run: bool = False) -> list[dict]:
        """
        Create spaces from a JSON template file.

        Template format:
            { "spaces": [ <space definition>, ... ] }
        """
        definitions = json.loads(Path(path).read_text())["spaces"]
        log.info("Loaded %d space definition(s) from %s", len(definitions), path)
        results = []
        for defn in definitions:
            if dry_run:
                log.info("[DRY-RUN] Would create space: %s", defn.get("name", "?"))
                results.append({"dry_run": True, "definition": defn})
            else:
                results.append(self.create(defn))
        return results

    def assign_member(self, space_id: str, user_name: str, role: str = "DWC_VIEWER") -> dict:
        """Add a user to a space with the given role."""
        payload = {"userName": user_name, "role": role}
        log.info("Assigning %s to space %s as %s", user_name, space_id, role)
        return self._c.post(f"{_API}/{space_id}/members", payload)

    def remove_member(self, space_id: str, user_name: str) -> None:
        log.info("Removing %s from space %s", user_name, space_id)
        self._c.delete(f"{_API}/{space_id}/members/{user_name}")

    def list_members(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_API}/{space_id}/members")
        return data.get("value", data) if isinstance(data, dict) else data
