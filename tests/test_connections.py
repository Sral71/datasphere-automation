import json
import responses as resp_lib
from src import DatasphereClient

BASE = "https://test.hcs.cloud.sap"
TOKEN_URL = "https://test.auth.hana.ondemand.com/oauth/token"
CONNS_URL = f"{BASE}/api/v1/dwc/catalog/connections"


def _register_token():
    resp_lib.add(resp_lib.POST, TOKEN_URL,
                 json={"access_token": "tok", "expires_in": 3600}, status=200)


@resp_lib.activate
def test_list_connections():
    _register_token()
    resp_lib.add(resp_lib.GET, CONNS_URL,
                 json={"value": [{"connectionId": "CONN_A"}, {"connectionId": "CONN_B"}]})
    with DatasphereClient() as ds:
        conns = ds.connections.list()
    assert len(conns) == 2


@resp_lib.activate
def test_validate_connection():
    _register_token()
    resp_lib.add(resp_lib.POST, f"{CONNS_URL}/PROD_CONN/validate",
                 json={"status": "VALID"})
    with DatasphereClient() as ds:
        result = ds.connections.validate("PROD_CONN", "SALES_ANALYTICS")
    assert result["status"] == "VALID"


@resp_lib.activate
def test_create_from_file(tmp_path):
    _register_token()
    template = {"connections": [{"connectionId": "C1", "spaceId": "S1"}]}
    f = tmp_path / "conns.json"
    f.write_text(json.dumps(template))
    resp_lib.add(resp_lib.POST, CONNS_URL, json={"connectionId": "C1"}, status=201)
    with DatasphereClient() as ds:
        results = ds.connections.create_from_file(f)
    assert len(results) == 1


@resp_lib.activate
def test_dry_run_create(tmp_path):
    template = {"connections": [{"connectionId": "DRY_CONN"}]}
    f = tmp_path / "conns.json"
    f.write_text(json.dumps(template))
    with DatasphereClient() as ds:
        results = ds.connections.create_from_file(f, dry_run=True)
    assert results[0]["dry_run"] is True
