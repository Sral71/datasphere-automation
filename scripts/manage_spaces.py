"""
manage_spaces.py – reproducible space operations via CLI.

Examples
--------
    python scripts/manage_spaces.py list
    python scripts/manage_spaces.py get SALES_ANALYTICS
    python scripts/manage_spaces.py create --file templates/spaces/example_space.json
    python scripts/manage_spaces.py create --file templates/spaces/example_space.json --dry-run
    python scripts/manage_spaces.py delete SALES_ANALYTICS
    python scripts/manage_spaces.py members SALES_ANALYTICS
    python scripts/manage_spaces.py add-member SALES_ANALYTICS charlie.brown DWC_MODELER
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
    """SAP Datasphere – Space Management"""


@cli.command()
def list():
    """List all spaces."""
    with DatasphereClient() as ds:
        spaces = ds.spaces.list()
    table = Table(title="Spaces", show_lines=True)
    table.add_column("ID / Label", style="cyan")
    table.add_column("Storage (GB)")
    table.add_column("Disk (GB)")
    for s in spaces:
        defn = s.get("spaceDefinition", s)
        table.add_row(
            str(defn.get("label", s.get("name", "?"))),
            str(defn.get("storage", "-")),
            str(defn.get("disk", "-")),
        )
    console.print(table)


@cli.command()
@click.argument("space_id")
def get(space_id):
    """Get details for a single space."""
    with DatasphereClient() as ds:
        info = ds.spaces.get(space_id)
    console.print_json(data=info)


@cli.command()
@click.option("--file", "-f", required=True, help="Path to spaces JSON template")
@click.option("--dry-run", is_flag=True, default=False, help="Validate without creating")
def create(file, dry_run):
    """Create spaces from a JSON template file."""
    with DatasphereClient() as ds:
        results = ds.spaces.create_from_file(file, dry_run=dry_run)
    if dry_run:
        console.print(f"[yellow][DRY-RUN] Would create {len(results)} space(s)[/yellow]")
    else:
        console.print(f"[green]Created {len(results)} space(s)[/green]")


@cli.command()
@click.argument("space_id")
def delete(space_id):
    """Delete a space (irreversible)."""
    click.confirm(f"Permanently delete space '{space_id}'?", abort=True)
    with DatasphereClient() as ds:
        ds.spaces.delete(space_id)
    console.print(f"[red]Deleted space: {space_id}[/red]")


@cli.command()
@click.argument("space_id")
def members(space_id):
    """List members of a space."""
    with DatasphereClient() as ds:
        rows = ds.spaces.list_members(space_id)
    table = Table(title=f"Members of {space_id}", show_lines=True)
    table.add_column("User", style="cyan")
    table.add_column("Role")
    for m in rows:
        table.add_row(m.get("userName", "?"), m.get("role", "?"))
    console.print(table)


@cli.command("add-member")
@click.argument("space_id")
@click.argument("user_name")
@click.argument("role", default="DWC_VIEWER")
def add_member(space_id, user_name, role):
    """Add a user to a space."""
    with DatasphereClient() as ds:
        ds.spaces.assign_member(space_id, user_name, role)
    console.print(f"[green]Assigned {user_name} to {space_id} as {role}[/green]")


if __name__ == "__main__":
    cli()
