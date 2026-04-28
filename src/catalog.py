"""Catalog – search assets, browse metadata, list objects."""
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.client import DatasphereClient

log = logging.getLogger("datasphere.catalog")

_CATALOG = "/api/v1/dwc/catalog"


class CatalogManager:
    def __init__(self, client: "DatasphereClient"):
        self._c = client

    def list_assets(self, space_id: str | None = None, asset_type: str | None = None) -> list[dict]:
        """List catalog assets, optionally filtered by space or type."""
        params: list[str] = []
        if space_id:
            params.append(f"spaceId={space_id}")
        if asset_type:
            params.append(f"type={asset_type}")
        qs = ("?" + "&".join(params)) if params else ""
        data = self._c.get(f"{_CATALOG}/assets{qs}")
        assets = data.get("value", data) if isinstance(data, dict) else data
        log.info("Found %d asset(s)", len(assets))
        return assets

    def search(self, query: str, space_id: str | None = None, limit: int = 50) -> list[dict]:
        """Full-text search across the catalog."""
        params = f"query={query}&$top={limit}"
        if space_id:
            params += f"&spaceId={space_id}"
        data = self._c.get(f"{_CATALOG}/search?{params}")
        results = data.get("value", data) if isinstance(data, dict) else data
        log.info("Search '%s' returned %d result(s)", query, len(results))
        return results

    def get_asset_details(self, asset_id: str) -> dict:
        return self._c.get(f"{_CATALOG}/assets/{asset_id}")

    def list_deployed_objects(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_CATALOG}/spaces/{space_id}/objects")
        return data.get("value", data) if isinstance(data, dict) else data

    def get_object_definition(self, space_id: str, object_name: str) -> dict:
        return self._c.get(f"{_CATALOG}/spaces/{space_id}/objects/{object_name}")

    def get_table_schema(self, space_id: str, table_name: str) -> dict:
        return self._c.get(f"{_CATALOG}/spaces/{space_id}/objects/{table_name}/schema")

    def list_relational_entities(self, space_id: str) -> list[dict]:
        data = self._c.get(f"{_CATALOG}/spaces/{space_id}/relationalEntities")
        return data.get("value", data) if isinstance(data, dict) else data

    def get_tenant_info(self) -> dict:
        return self._c.get("/api/v1/dwc/catalog/tenant")

    def get_current_user(self) -> dict:
        return self._c.get("/api/v1/dwc/catalog/currentUser")
