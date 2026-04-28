import json
import pytest
import responses as resp_lib
from src import DatasphereClient

BASE = "https://test.hcs.cloud.sap"
TOKEN_URL = "https://test.auth.hana.ondemand.com/oauth/token"
USERS_URL = f"{BASE}/api/v1/dwc/catalog/users"


def _register_token(rsps):
    rsps.add(resp_lib.POST, TOKEN_URL,
             json={"access_token": "tok", "expires_in": 3600}, status=200)


@resp_lib.activate
def test_list_users():
    _register_token(resp_lib)
    resp_lib.add(resp_lib.GET, USERS_URL,
                 json={"value": [{"userName": "alice"}, {"userName": "bob"}]})
    with DatasphereClient() as ds:
        users = ds.users.list()
    assert len(users) == 2


@resp_lib.activate
def test_create_user():
    _register_token(resp_lib)
    resp_lib.add(resp_lib.POST, USERS_URL,
                 json={"userName": "new.user"}, status=201)
    with DatasphereClient() as ds:
        result = ds.users.create({"userName": "new.user"})
    assert result["userName"] == "new.user"


@resp_lib.activate
def test_create_from_file(tmp_path):
    _register_token(resp_lib)
    template = {"users": [{"userName": "u1"}, {"userName": "u2"}]}
    f = tmp_path / "users.json"
    f.write_text(json.dumps(template))
    resp_lib.add(resp_lib.POST, USERS_URL, json={"userName": "u1"}, status=201)
    resp_lib.add(resp_lib.POST, USERS_URL, json={"userName": "u2"}, status=201)
    with DatasphereClient() as ds:
        results = ds.users.create_from_file(f)
    assert len(results) == 2


def test_list_inactive_filters_by_date():
    from datetime import datetime, timedelta, timezone
    from unittest.mock import patch

    old_ts = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
    recent_ts = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    users = [
        {"userName": "old_user", "lastLogonTimestamp": old_ts},
        {"userName": "recent_user", "lastLogonTimestamp": recent_ts},
        {"userName": "never_user"},
    ]

    import src.users as users_mod
    with patch.object(users_mod.UserManager, "list", return_value=users):
        with DatasphereClient() as ds:
            inactive = ds.users.list_inactive(days=30)

    names = [u["userName"] for u in inactive]
    assert "old_user" in names
    assert "never_user" in names
    assert "recent_user" not in names
