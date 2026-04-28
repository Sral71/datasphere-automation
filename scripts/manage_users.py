"""
manage_users.py – reproducible user provisioning operations.

Examples
--------
    python scripts/manage_users.py list
    python scripts/manage_users.py inactive --days 60
    python scripts/manage_users.py create --file templates/users/example_users.json
    python scripts/manage_users.py create --file templates/users/example_users.json --dry-run
    python scripts/manage_users.py delete alice.johnson
    python scripts/manage_users.py db-users SALES_ANALYTICS
    python scripts/manage_users.py create-db-user SALES_ANALYTICS MY_DB_USER
    python scripts/manage_users.py reset-db-password SALES_ANALYTICS MY_DB_USER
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
    """SAP Datasphere – User Management"""


@cli.command()
def list():
    """List all platform users."""
    with DatasphereClient() as ds:
        users = ds.users.list()
    table = Table(title="Users", show_lines=True)
    table.add_column("User Name", style="cyan")
    table.add_column("Display Name")
    table.add_column("Email")
    for u in users:
        table.add_row(
            u.get("userName", "?"),
            u.get("displayName", "-"),
            u.get("email", "-"),
        )
    console.print(table)


@cli.command()
@click.option("--days", default=30, show_default=True, help="Inactivity threshold in days")
def inactive(days):
    """Show users inactive for N days."""
    with DatasphereClient() as ds:
        users = ds.users.list_inactive(days)
    table = Table(title=f"Inactive Users (>{days} days)", show_lines=True)
    table.add_column("User Name", style="yellow")
    table.add_column("Last Logon")
    for u in users:
        table.add_row(u.get("userName", "?"), u.get("lastLogonTimestamp", "never"))
    console.print(table)


@cli.command()
@click.option("--file", "-f", required=True, help="Path to users JSON template")
@click.option("--dry-run", is_flag=True, default=False)
def create(file, dry_run):
    """Bulk-create users from a JSON template file."""
    with DatasphereClient() as ds:
        results = ds.users.create_from_file(file, dry_run=dry_run)
    if dry_run:
        console.print(f"[yellow][DRY-RUN] Would create {len(results)} user(s)[/yellow]")
    else:
        console.print(f"[green]Created {len(results)} user(s)[/green]")


@cli.command()
@click.argument("user_name")
def delete(user_name):
    """Delete a user (irreversible)."""
    click.confirm(f"Permanently delete user '{user_name}'?", abort=True)
    with DatasphereClient() as ds:
        ds.users.delete(user_name)
    console.print(f"[red]Deleted user: {user_name}[/red]")


@cli.command("db-users")
@click.argument("space_id")
def db_users(space_id):
    """List database users for a space."""
    with DatasphereClient() as ds:
        rows = ds.users.list_db_users(space_id)
    table = Table(title=f"DB Users in {space_id}", show_lines=True)
    table.add_column("DB User Name", style="cyan")
    table.add_column("Status")
    for u in rows:
        table.add_row(u.get("databaseUserName", "?"), u.get("status", "-"))
    console.print(table)


@cli.command("create-db-user")
@click.argument("space_id")
@click.argument("db_user_name")
def create_db_user(space_id, db_user_name):
    """Create a database user in a space."""
    with DatasphereClient() as ds:
        result = ds.users.create_db_user(space_id, db_user_name)
    console.print(f"[green]Created DB user:[/green]")
    console.print_json(data=result)


@cli.command("reset-db-password")
@click.argument("space_id")
@click.argument("db_user_name")
def reset_db_password(space_id, db_user_name):
    """Reset the password of a database user."""
    with DatasphereClient() as ds:
        result = ds.users.reset_db_user_password(space_id, db_user_name)
    console.print("[green]Password reset:[/green]")
    console.print_json(data=result)


if __name__ == "__main__":
    cli()
