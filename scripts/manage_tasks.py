"""
manage_tasks.py – run and monitor task chains.

Examples
--------
    python scripts/manage_tasks.py list --space SALES_ANALYTICS
    python scripts/manage_tasks.py run --space SALES_ANALYTICS --task DAILY_LOAD
    python scripts/manage_tasks.py run-wait --space SALES_ANALYTICS --task DAILY_LOAD --timeout 300
    python scripts/manage_tasks.py history --space SALES_ANALYTICS --task DAILY_LOAD
    python scripts/manage_tasks.py logs --space SALES_ANALYTICS --task DAILY_LOAD --run <runId>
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
    """SAP Datasphere – Task Chain Management"""


@cli.command()
@click.option("--space", "-s", required=True)
def list(space):
    """List task chains in a space."""
    with DatasphereClient() as ds:
        tasks = ds.tasks.list(space)
    table = Table(title=f"Task Chains – {space}", show_lines=True)
    table.add_column("Name", style="cyan")
    table.add_column("Status")
    for t in tasks:
        table.add_row(t.get("name", "?"), t.get("status", "-"))
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--task", "-t", required=True, help="Task chain name")
def run(space, task):
    """Trigger a task chain (non-blocking)."""
    with DatasphereClient() as ds:
        handle = ds.tasks.run(space, task)
    console.print("[green]Task started:[/green]")
    console.print_json(data=handle)


@cli.command("run-wait")
@click.option("--space", "-s", required=True)
@click.option("--task", "-t", required=True)
@click.option("--timeout", default=600, show_default=True, help="Max seconds to wait")
@click.option("--poll", default=15, show_default=True, help="Poll interval in seconds")
def run_wait(space, task, timeout, poll):
    """Trigger a task chain and wait for completion."""
    with DatasphereClient() as ds:
        result = ds.tasks.run_and_wait(space, task, poll_interval=poll, timeout=timeout)
    status = result.get("status", "UNKNOWN")
    color = "green" if status in ("COMPLETED", "SUCCESS") else "red"
    console.print(f"[{color}]Final status: {status}[/{color}]")
    console.print_json(data=result)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--task", "-t", required=True)
@click.option("--limit", default=20, show_default=True)
def history(space, task, limit):
    """Show recent run history for a task chain."""
    with DatasphereClient() as ds:
        runs = ds.tasks.history(space, task, limit)
    table = Table(title=f"Run History – {task}", show_lines=True)
    table.add_column("Run ID", style="cyan")
    table.add_column("Status")
    table.add_column("Started")
    table.add_column("Finished")
    for r in runs:
        status = r.get("status", "?")
        color = "green" if status in ("COMPLETED", "SUCCESS") else "red"
        table.add_row(
            r.get("runId", r.get("id", "?")),
            f"[{color}]{status}[/{color}]",
            r.get("startedAt", "-"),
            r.get("finishedAt", "-"),
        )
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--task", "-t", required=True)
@click.option("--run", "run_id", required=True, help="Run ID")
def logs(space, task, run_id):
    """Fetch logs for a specific task run."""
    with DatasphereClient() as ds:
        entries = ds.tasks.logs(space, task, run_id)
    for entry in entries:
        level = entry.get("level", "INFO")
        msg = entry.get("message", str(entry))
        color = "red" if level == "ERROR" else "yellow" if level == "WARNING" else "white"
        console.print(f"[{color}][{level}] {msg}[/{color}]")


if __name__ == "__main__":
    cli()
