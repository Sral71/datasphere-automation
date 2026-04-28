"""
DatasphereClient – authenticates once and exposes all domain managers.

Usage:
    from src import DatasphereClient
    with DatasphereClient() as ds:
        spaces = ds.spaces.list()
"""
import time
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import config.settings as cfg

log = logging.getLogger("datasphere.client")


class _TokenCache:
    """Thread-safe in-process token cache."""
    def __init__(self):
        self._token: str | None = None
        self._expires_at: float = 0.0

    def is_valid(self) -> bool:
        return bool(self._token) and time.time() < self._expires_at - 30

    def store(self, token: str, expires_in: int) -> None:
        self._token = token
        self._expires_at = time.time() + expires_in

    @property
    def token(self) -> str:
        return self._token or ""


_cache = _TokenCache()


def _fetch_token() -> str:
    """Obtain a bearer token via OAuth2 client-credentials grant."""
    if _cache.is_valid():
        return _cache.token

    log.debug("Fetching new OAuth2 token from %s", cfg.TOKEN_URL)
    resp = requests.post(
        cfg.TOKEN_URL,
        data={"grant_type": "client_credentials"},
        auth=(cfg.CLIENT_ID, cfg.CLIENT_SECRET),
        timeout=cfg.REQUEST_TIMEOUT,
        proxies=cfg.PROXIES or None,
    )
    resp.raise_for_status()
    payload = resp.json()
    _cache.store(payload["access_token"], int(payload.get("expires_in", 3600)))
    log.debug("Token acquired, expires in %ds", payload.get("expires_in", 3600))
    return _cache.token


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=cfg.MAX_RETRIES,
        backoff_factor=cfg.RETRY_BACKOFF,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    if cfg.PROXIES:
        session.proxies.update(cfg.PROXIES)
    return session


class DatasphereClient:
    """
    Root client.  Import and use domain managers via attributes:
        ds.spaces, ds.users, ds.connections, ds.catalog,
        ds.analytics, ds.tasks
    """

    def __init__(self):
        cfg.configure_logging()
        self._session = _build_session()
        self._base = cfg.BASE_URL

        # lazy import to avoid circular deps
        from src.spaces import SpaceManager
        from src.users import UserManager
        from src.connections import ConnectionManager
        from src.catalog import CatalogManager
        from src.analytics import AnalyticsManager
        from src.tasks import TaskManager

        self.spaces = SpaceManager(self)
        self.users = UserManager(self)
        self.connections = ConnectionManager(self)
        self.catalog = CatalogManager(self)
        self.analytics = AnalyticsManager(self)
        self.tasks = TaskManager(self)

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {_fetch_token()}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def get(self, path: str, **kwargs) -> dict:
        url = f"{self._base}{path}"
        log.debug("GET %s", url)
        r = self._session.get(url, headers=self._headers(), timeout=cfg.REQUEST_TIMEOUT, **kwargs)
        r.raise_for_status()
        return r.json()

    def post(self, path: str, payload: dict, **kwargs) -> dict:
        url = f"{self._base}{path}"
        log.debug("POST %s", url)
        r = self._session.post(url, headers=self._headers(), json=payload, timeout=cfg.REQUEST_TIMEOUT, **kwargs)
        r.raise_for_status()
        return r.json() if r.content else {}

    def put(self, path: str, payload: dict, **kwargs) -> dict:
        url = f"{self._base}{path}"
        log.debug("PUT %s", url)
        r = self._session.put(url, headers=self._headers(), json=payload, timeout=cfg.REQUEST_TIMEOUT, **kwargs)
        r.raise_for_status()
        return r.json() if r.content else {}

    def patch(self, path: str, payload: dict, **kwargs) -> dict:
        url = f"{self._base}{path}"
        log.debug("PATCH %s", url)
        r = self._session.patch(url, headers=self._headers(), json=payload, timeout=cfg.REQUEST_TIMEOUT, **kwargs)
        r.raise_for_status()
        return r.json() if r.content else {}

    def delete(self, path: str, **kwargs) -> None:
        url = f"{self._base}{path}"
        log.debug("DELETE %s", url)
        r = self._session.delete(url, headers=self._headers(), timeout=cfg.REQUEST_TIMEOUT, **kwargs)
        r.raise_for_status()

    # ── Context manager ───────────────────────────────────────────────────────

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._session.close()
