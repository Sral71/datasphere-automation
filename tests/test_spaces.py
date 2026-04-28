import json
import pytest
import responses as resp_lib
from src import DatasphereClient

BASE = "https://test.hcs.cloud.sap"
TOKEN_URL = "https://test.auth.hana.ondemand.com/oauth/token"
SPACES_URL = f"{BASE}/api/v1/dwc/catalog/spaces"


def _register_token(rsps):
    rsps.add(resp_lib.POST, TOKEN_URL,
             json={"access_token": "tok", "expires_in": 3600}, status=200)


@resp_lib.activate
def test_list_spaces():
    _register_token(resp_lib)
    resp_lib.add(resp_lib.GET, SPACES_URL,
                 json={"value": [{"spaceDefinition": {"label": "SPACE_A"}}]})
    with DatasphereClient() as ds:
        spaces = ds.spaces.list()
    assert len(spaces) == 1
    assert spaces[0]["spaceDefinition"]["label"] == "SPACE_A"


@resp_lib.activate
def test_get_space():
    _register_token(resp_lib)
    resp_lib.add(resp_lib.GET, f"{SPACES_URL}/MY_SPACE",
                 json={"spaceDefinition": {"label": "MY_SPACE", "storage": 50}})
    with DatasphereClient() as ds:
        info = ds.spaces.get("MY_SPACE")
    assert info["spaceDefinition"]["storage"] == 50


@resp_lib.activate
def test_create_space():
    _register_token(resp_lib)
    resp_lib.add(resp_lib.POST, SPACES_URL,
                 json={"spaceDefinition": {"label": "NEW_SPACE"}}, status=201)
    with DatasphereClient() as ds:
        result = ds.spaces.create({"spaceDefinition": {"label": "NEW_SPACE"}})
    assert result["spaceDefinition"]["label"] == "NEW_SPACE"


@resp_lib.activate
def test_create_from_file(tmp_path):
    _register_token(resp_lib)
    template = {"spaces": [{"spaceDefinition": {"label": "FILE_SPACE"}}]}
    f = tmp_path / "spaces.json"
    f.write_text(json.dumps(template))
    resp_lib.add(resp_lib.POST, SPACES_URL,
                 json={"spaceDefinition": {"label": "FILE_SPACE"}}, status=201)
    with DatasphereClient() as ds:
        results = ds.spaces.create_from_file(f)
    assert len(results) == 1


@resp_lib.activate
def test_create_from_file_dry_run(tmp_path):
    template = {"spaces": [{"spaceDefinition": {"label": "DRY_SPACE"}}]}
    f = tmp_path / "spaces.json"
    f.write_text(json.dumps(template))
    with DatasphereClient() as ds:
        results = ds.spaces.create_from_file(f, dry_run=True)
    assert results[0]["dry_run"] is True
