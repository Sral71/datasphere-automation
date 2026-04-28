"""Task chains – run, monitor status, fetch logs."""
import time
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.tasks")

_API = "/api/v1/dwc/catalog/tasks"


class TaskManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    def list(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_API}?spaceId={space_id}")
        return data.get("value", data) if isinstance(data, dict) else data

    def run(self, space_id: str, task_name: str) -> dict:
        """Trigger a task chain and return the run handle."""
        log.info("Starting task chain %s in space %s", task_name, space_id)
        return self._c.post(f"{_API}/{task_name}/run", {"spaceId": space_id})

    def status(self, space_id: str, task_name: str, run_id: str) -> dict:
        return self._c.get(f"{_API}/{task_name}/runs/{run_id}?spaceId={space_id}")

    def logs(self, space_id: str, task_name: str, run_id: str) -> list[dict]:
        data = self._c.get(f"{_API}/{task_name}/runs/{run_id}/logs?spaceId={space_id}")
        return data.get("value", data) if isinstance(data, dict) else data

    def history(self, space_id: str, task_name: str, limit: int = 20) -> list[dict]:
        data = self._c.get(f"{_API}/{task_name}/runs?spaceId={space_id}&$top={limit}")
        return data.get("value", data) if isinstance(data, dict) else data

    def run_and_wait(
        self,
        space_id: str,
        task_name: str,
        poll_interval: int = 15,
        timeout: int = 600,
    ) -> dict:
        """
        Trigger a task chain and block until it completes (or times out).

        Returns the final run status dict.
        """
        handle = self.run(space_id, task_name)
        run_id = handle.get("runId") or handle.get("id")
        if not run_id:
            raise ValueError(f"No runId in task response: {handle}")

        log.info("Waiting for task %s (run %s) …", task_name, run_id)
        elapsed = 0
        while elapsed < timeout:
            state = self.status(space_id, task_name, run_id)
            current = state.get("status", "UNKNOWN").upper()
            log.info("  [%ds] %s → %s", elapsed, task_name, current)
            if current in ("COMPLETED", "SUCCESS", "FAILED", "ERROR", "CANCELLED"):
                return state
            time.sleep(poll_interval)
            elapsed += poll_interval

        raise TimeoutError(
            f"Task {task_name} (run {run_id}) did not finish within {timeout}s"
        )
