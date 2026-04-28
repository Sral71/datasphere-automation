# datasphere-automation

Reproducible Python automation for SAP Datasphere – spaces, users, connections, analytics, and task chains.

## Structure

```
datasphere-automation/
├── .env.example              # Environment variable template (copy → .env)
├── .gitignore
├── requirements.txt
├── config/
│   └── settings.py           # Centralised config loaded from .env
├── src/
│   ├── client.py             # OAuth2 HTTP client (token caching + retry)
│   ├── spaces.py             # Space CRUD + bulk operations
│   ├── users.py              # Platform & database user management
│   ├── connections.py        # Connection CRUD + validation
│   ├── catalog.py            # Asset search & metadata browsing
│   ├── analytics.py          # Analytical + relational queries, SQL
│   └── tasks.py              # Task chain run / monitor
├── templates/
│   ├── spaces/example_space.json
│   ├── users/example_users.json
│   └── connections/example_connections.json
├── scripts/
│   ├── manage_spaces.py      # CLI: list / get / create / delete spaces
│   ├── manage_users.py       # CLI: list / create / delete / db-users
│   ├── manage_connections.py # CLI: list / create / validate / delete
│   ├── run_analytics.py      # CLI: datasets / query / sql / relational
│   └── manage_tasks.py       # CLI: list / run / run-wait / history / logs
└── tests/
    ├── conftest.py
    ├── test_spaces.py
    ├── test_users.py
    └── test_connections.py
```

## Quick Start

```bash
# 1. Clone and enter the repo
git clone <your-repo-url>
cd datasphere-automation

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure credentials
cp .env.example .env
# Edit .env with your Datasphere instance URL, client ID and secret

# 5. Run your first command
python scripts/manage_spaces.py list
```

## Authentication

The client uses **OAuth2 client-credentials** (service key). Set these in `.env`:

| Variable | Description |
|---|---|
| `DATASPHERE_BASE_URL` | Your Datasphere tenant URL |
| `DATASPHERE_CLIENT_ID` | Service key client ID |
| `DATASPHERE_CLIENT_SECRET` | Service key client secret |
| `DATASPHERE_TOKEN_URL` | OAuth2 token endpoint |

## Script Reference

### Spaces
```bash
python scripts/manage_spaces.py list
python scripts/manage_spaces.py get MY_SPACE
python scripts/manage_spaces.py create --file templates/spaces/example_space.json --dry-run
python scripts/manage_spaces.py create --file templates/spaces/example_space.json
python scripts/manage_spaces.py add-member MY_SPACE alice.johnson DWC_MODELER
python scripts/manage_spaces.py delete MY_SPACE
```

### Users
```bash
python scripts/manage_users.py list
python scripts/manage_users.py inactive --days 60
python scripts/manage_users.py create --file templates/users/example_users.json --dry-run
python scripts/manage_users.py create --file templates/users/example_users.json
python scripts/manage_users.py db-users MY_SPACE
python scripts/manage_users.py create-db-user MY_SPACE MY_DB_USER
python scripts/manage_users.py reset-db-password MY_SPACE MY_DB_USER
```

### Connections
```bash
python scripts/manage_connections.py list --space MY_SPACE
python scripts/manage_connections.py create --file templates/connections/example_connections.json --dry-run
python scripts/manage_connections.py validate PROD_S4_HANA --space MY_SPACE
python scripts/manage_connections.py validate-all --space MY_SPACE
python scripts/manage_connections.py delete PROD_S4_HANA --space MY_SPACE
```

### Analytics
```bash
python scripts/run_analytics.py datasets --space MY_SPACE
python scripts/run_analytics.py query --space MY_SPACE --model SalesModel \
    --dimensions Country,Product --measures Revenue --top 200
python scripts/run_analytics.py sql --space MY_SPACE --query "SELECT TOP 10 * FROM MY_VIEW"
python scripts/run_analytics.py entities --space MY_SPACE
python scripts/run_analytics.py relational --space MY_SPACE --entity ORDERS \
    --select OrderId,Amount --filter "Amount gt 1000" --top 50
```

### Task Chains
```bash
python scripts/manage_tasks.py list --space MY_SPACE
python scripts/manage_tasks.py run --space MY_SPACE --task DAILY_LOAD
python scripts/manage_tasks.py run-wait --space MY_SPACE --task DAILY_LOAD --timeout 300
python scripts/manage_tasks.py history --space MY_SPACE --task DAILY_LOAD
python scripts/manage_tasks.py logs --space MY_SPACE --task DAILY_LOAD --run <runId>
```

## Running Tests

```bash
pytest tests/ -v
```

## Using the Python API directly

```python
from src import DatasphereClient

with DatasphereClient() as ds:
    # List spaces
    spaces = ds.spaces.list()

    # Bulk-create users with dry-run first
    ds.users.create_from_file("templates/users/example_users.json", dry_run=True)
    ds.users.create_from_file("templates/users/example_users.json")

    # Validate all connections in a space
    report = ds.connections.validate_all("MY_SPACE")

    # Run a task and wait
    result = ds.tasks.run_and_wait("MY_SPACE", "DAILY_LOAD", timeout=600)
    print(result["status"])
```
