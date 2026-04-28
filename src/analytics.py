"""Analytics – query analytical models and relational entities."""
import logging
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.analytics")

_ANALYTICS = "/api/v1/dwc/catalog"


class AnalyticsManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    # ── Analytical models ─────────────────────────────────────────────────────

    def list_datasets(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_ANALYTICS}/spaces/{space_id}/analyticalDatasets")
        return data.get("value", data) if isinstance(data, dict) else data

    def get_model(self, space_id: str, model_name: str) -> dict:
        return self._c.get(f"{_ANALYTICS}/spaces/{space_id}/analyticalDatasets/{model_name}")

    def query(
        self,
        space_id: str,
        model_name: str,
        dimensions: list[str] | None = None,
        measures: list[str] | None = None,
        filters: list[dict] | None = None,
        top: int = 1000,
    ) -> list[dict]:
        """
        Run an analytical query against a model.

        Args:
            space_id:   Target space.
            model_name: Analytical dataset / view name.
            dimensions: Column names to group by.
            measures:   Aggregation columns.
            filters:    List of {column, operator, value} dicts.
            top:        Maximum rows to return.
        """
        payload: dict[str, Any] = {"$top": top}
        if dimensions:
            payload["dimensions"] = dimensions
        if measures:
            payload["measures"] = measures
        if filters:
            payload["filters"] = filters

        log.info("Querying analytical model %s/%s (top=%d)", space_id, model_name, top)
        data = self._c.post(
            f"{_ANALYTICS}/spaces/{space_id}/analyticalDatasets/{model_name}/query",
            payload,
        )
        rows = data.get("value", data) if isinstance(data, dict) else data
        log.info("Query returned %d row(s)", len(rows))
        return rows

    # ── Relational entities ───────────────────────────────────────────────────

    def query_relational(
        self,
        space_id: str,
        entity_name: str,
        select: list[str] | None = None,
        filter_expr: str | None = None,
        top: int = 1000,
        orderby: str | None = None,
    ) -> list[dict]:
        """
        OData-style query against a relational entity.

        Args:
            select:      List of column names ($select).
            filter_expr: OData filter string (e.g. "Revenue gt 1000").
            top:         Row limit.
            orderby:     Column to sort by (e.g. "Revenue desc").
        """
        params: list[str] = [f"$top={top}"]
        if select:
            params.append("$select=" + ",".join(select))
        if filter_expr:
            params.append(f"$filter={filter_expr}")
        if orderby:
            params.append(f"$orderby={orderby}")

        qs = "&".join(params)
        log.info("Querying relational entity %s/%s", space_id, entity_name)
        data = self._c.get(
            f"{_ANALYTICS}/spaces/{space_id}/relationalEntities/{entity_name}/data?{qs}"
        )
        rows = data.get("value", data) if isinstance(data, dict) else data
        log.info("Query returned %d row(s)", len(rows))
        return rows

    def execute_sql(self, space_id: str, sql: str) -> list[dict]:
        """Run a raw SQL statement inside a space (if the tenant supports it)."""
        log.info("Executing SQL in space %s", space_id)
        payload = {"sql": sql, "spaceId": space_id}
        data = self._c.post("/api/v1/dwc/catalog/executeQuery", payload)
        return data.get("value", data) if isinstance(data, dict) else data

    def analyze_column(self, space_id: str, entity_name: str, column: str) -> dict:
        """Return value distribution statistics for a column."""
        log.info("Analyzing column %s.%s in space %s", entity_name, column, space_id)
        return self._c.get(
            f"{_ANALYTICS}/spaces/{space_id}/relationalEntities/{entity_name}/columns/{column}/distribution"
        )
