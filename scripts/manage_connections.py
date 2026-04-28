"""
manage_connections.py – reproducible connection operations.

Examples
--------
    python scripts/manage_connections.py list --space SALES_ANALYTICS
    python scripts/manage_connections.py create --file templates/connections/example_connections.json
    python scripts/manage_connections.py validate PROD_S4_HANA --space SALES_ANALYTICS
    python scripts/manage_connections.py validate-all --space SALES_ANALYTICS
    python scripts/manage_connections.py delete PROD_S4_HANA --space SALES_ANALYTICS
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import click
from rich.console import Console
from rich.table import Table
from src import DatasphereClient

console = Console()


@click.group()
def cli():
    """SAP Datasphere – Connection Management"""


@cli.command()
@click.option("--space", "-s", default=None, help="Filter by space ID")
def list(space):
    """List connections, optionally filtered by space."""
    with DatasphereClient() as ds:
        conns = ds.connections.list(space)
    table = Table(title="Connections", show_lines=True)
    table.add_column("Connection ID", style="cyan")
    table.add_column("Type")
    table.add_column("Space")
    table.add_column("Description")
    for c in conns:
        table.add_row(
            c.get("connectionId", c.get("name", "?")),
            c.get("type", "-"),
            c.get("spaceId", "-"),
            c.get("description", "-"),
        )
    console.print(table)


@cli.command()
@click.option("--file", "-f", required=True, help="Path to connections JSON template")
@click.option("--dry-run", is_flag=True, default=False)
def create(file, dry_run):
    """Bulk-create connections from a JSON template file."""
    with DatasphereClient() as ds:
        results = ds.connections.create_from_file(file, dry_run=dry_run)
    if dry_run:
        console.print(f"[yellow][DRY-RUN] Would create {len(results)} connection(s)[/yellow]")
    else:
        console.print(f"[green]Created {len(results)} connection(s)[/green]")


@cli.command()
@click.argument("connection_name")
@click.option("--space", "-s", required=True)
def validate(connection_name, space):
    """Test a single connection."""
    with DatasphereClient() as ds:
        result = ds.connections.validate(connection_name, space)
    status = result.get("status", "UNKNOWN")
    color = "green" if status == "VALID" else "red"
    console.print(f"[{color}]Status: {status}[/{color}]")
    console.print_json(data=result)


@cli.command("validate-all")
@click.option("--space", "-s", required=True)
def validate_all(space):
    """Validate every connection in a space and show a summary table."""
    with DatasphereClient() as ds:
        report = ds.connections.validate_all(space)
    table = Table(title=f"Connection Validation – {space}", show_lines=True)
    table.add_column("Connection", style="cyan")
    table.add_column("Status")
    for r in report:
        status = r.get("status", "?")
        color = "green" if status == "VALID" else "red"
        table.add_row(r["connection"], f"[{color}]{status}[/{color}]")
    console.print(table)


@cli.command()
@click.argument("connection_name")
@click.option("--space", "-s", required=True)
def delete(connection_name, space):
    """Delete a connection (irreversible)."""
    click.confirm(f"Delete connection '{connection_name}' from space '{space}'?", abort=True)
    with DatasphereClient() as ds:
        ds.connections.delete(connection_name, space)
    console.print(f"[red]Deleted: {connection_name}[/red]")


if __name__ == "__main__":
    cli()
