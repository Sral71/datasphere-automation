"""User management – provision, update, deprovision, database users."""
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.users")

_API = "/api/v1/dwc/catalog/users"
_DB_API = "/api/v1/dwc/catalog/databaseUsers"


class UserManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    # ── Platform users ────────────────────────────────────────────────────────

    def list(self) -> list[dict]:
        data = self._c.get(_API)
        users = data.get("value", data) if isinstance(data, dict) else data
        log.info("Found %d user(s)", len(users))
        return users

    def get(self, user_name: str) -> dict:
        return self._c.get(f"{_API}/{user_name}")

    def create(self, definition: dict) -> dict:
        name = definition.get("userName", "?")
        log.info("Creating user: %s", name)
        result = self._c.post(_API, definition)
        log.info("User created: %s", name)
        return result

    def update(self, user_name: str, changes: dict) -> dict:
        log.info("Updating user: %s", user_name)
        return self._c.patch(f"{_API}/{user_name}", changes)

    def delete(self, user_name: str) -> None:
        log.warning("Deleting user: %s", user_name)
        self._c.delete(f"{_API}/{user_name}")

    def create_from_file(self, path: str | Path, dry_run: bool = False) -> list[dict]:
        """
        Bulk-create users from a JSON template file.

        Template format:
            { "users": [ <user definition>, ... ] }
        """
        definitions = json.loads(Path(path).read_text())["users"]
        log.info("Loaded %d user definition(s) from %s", len(definitions), path)
        results = []
        for defn in definitions:
            if dry_run:
                log.info("[DRY-RUN] Would create user: %s", defn.get("userName", "?"))
                results.append({"dry_run": True, "definition": defn})
            else:
                results.append(self.create(defn))
        return results

    def assign_role(self, user_name: str, role_id: str) -> dict:
        payload = {"roleId": role_id}
        log.info("Assigning role %s to %s", role_id, user_name)
        return self._c.post(f"{_API}/{user_name}/roles", payload)

    def revoke_role(self, user_name: str, role_id: str) -> None:
        log.info("Revoking role %s from %s", role_id, user_name)
        self._c.delete(f"{_API}/{user_name}/roles/{role_id}")

    def list_inactive(self, days: int = 30) -> list[dict]:
        """Return users who have not logged in for `days` days."""
        all_users = self.list()
        from datetime import datetime, timedelta, timezone
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        inactive = []
        for u in all_users:
            last = u.get("lastLogonTimestamp") or u.get("lastLogon")
            if last:
                try:
                    ts = datetime.fromisoformat(last.replace("Z", "+00:00"))
                    if ts < cutoff:
                        inactive.append(u)
                except ValueError:
                    pass
            else:
                inactive.append(u)
        log.info("Found %d inactive user(s) (threshold: %d days)", len(inactive), days)
        return inactive

    # ── Database users ────────────────────────────────────────────────────────

    def list_db_users(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_DB_API}?spaceId={space_id}")
        return data.get("value", data) if isinstance(data, dict) else data

    def create_db_user(self, space_id: str, db_user_name: str) -> dict:
        payload = {"spaceId": space_id, "databaseUserName": db_user_name}
        log.info("Creating DB user %s in space %s", db_user_name, space_id)
        return self._c.post(_DB_API, payload)

    def reset_db_user_password(self, space_id: str, db_user_name: str) -> dict:
        log.info("Resetting password for DB user %s", db_user_name)
        return self._c.post(f"{_DB_API}/{db_user_name}/resetPassword", {"spaceId": space_id})

    def delete_db_user(self, space_id: str, db_user_name: str) -> None:
        log.warning("Deleting DB user %s from space %s", db_user_name, space_id)
        self._c.delete(f"{_DB_API}/{db_user_name}?spaceId={space_id}")
