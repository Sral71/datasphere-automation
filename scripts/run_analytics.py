"""
run_analytics.py – query analytical models and relational entities.

Examples
--------
    python scripts/run_analytics.py datasets --space SALES_ANALYTICS
    python scripts/run_analytics.py query --space SALES_ANALYTICS --model SalesModel \
        --dimensions Country,Product --measures Revenue,Quantity --top 100
    python scripts/run_analytics.py sql --space SALES_ANALYTICS --query "SELECT TOP 10 * FROM SALES_VIEW"
    python scripts/run_analytics.py entities --space SALES_ANALYTICS
    python scripts/run_analytics.py relational --space SALES_ANALYTICS --entity ORDERS \
        --select OrderId,Amount --filter "Amount gt 5000" --top 50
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
    """SAP Datasphere – Analytics & Queries"""


@cli.command()
@click.option("--space", "-s", required=True)
def datasets(space):
    """List analytical datasets in a space."""
    with DatasphereClient() as ds:
        items = ds.analytics.list_datasets(space)
    table = Table(title=f"Analytical Datasets – {space}", show_lines=True)
    table.add_column("Name", style="cyan")
    table.add_column("Label")
    for item in items:
        table.add_row(item.get("name", "?"), item.get("label", "-"))
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--model", "-m", required=True, help="Analytical dataset name")
@click.option("--dimensions", "-d", default="", help="Comma-separated dimension columns")
@click.option("--measures", "-M", default="", help="Comma-separated measure columns")
@click.option("--top", default=100, show_default=True)
def query(space, model, dimensions, measures, top):
    """Run an analytical query and display results."""
    dims = [d.strip() for d in dimensions.split(",") if d.strip()]
    meas = [m.strip() for m in measures.split(",") if m.strip()]
    with DatasphereClient() as ds:
        rows = ds.analytics.query(space, model, dimensions=dims or None, measures=meas or None, top=top)
    if not rows:
        console.print("[yellow]No results[/yellow]")
        return
    table = Table(title=f"{model} – top {top}", show_lines=True)
    for col in rows[0].keys():
        table.add_column(col, style="cyan")
    for row in rows:
        table.add_row(*[str(v) for v in row.values()])
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--query", "sql", required=True, help="SQL statement to execute")
def sql(space, sql):
    """Execute a raw SQL statement in a space."""
    with DatasphereClient() as ds:
        rows = ds.analytics.execute_sql(space, sql)
    if not rows:
        console.print("[yellow]No results[/yellow]")
        return
    table = Table(show_lines=True)
    for col in rows[0].keys():
        table.add_column(col, style="cyan")
    for row in rows:
        table.add_row(*[str(v) for v in row.values()])
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
def entities(space):
    """List relational entities in a space."""
    with DatasphereClient() as ds:
        items = ds.catalog.list_relational_entities(space)
    table = Table(title=f"Relational Entities – {space}", show_lines=True)
    table.add_column("Name", style="cyan")
    table.add_column("Type")
    for item in items:
        table.add_row(item.get("name", "?"), item.get("type", "-"))
    console.print(table)


@cli.command()
@click.option("--space", "-s", required=True)
@click.option("--entity", "-e", required=True)
@click.option("--select", default="", help="Comma-separated column names")
@click.option("--filter", "filter_expr", default=None, help="OData filter expression")
@click.option("--top", default=100, show_default=True)
@click.option("--orderby", default=None)
def relational(space, entity, select, filter_expr, top, orderby):
    """Query a relational entity with OData-style options."""
    cols = [c.strip() for c in select.split(",") if c.strip()]
    with DatasphereClient() as ds:
        rows = ds.analytics.query_relational(
            space, entity,
            select=cols or None,
            filter_expr=filter_expr,
            top=top,
            orderby=orderby,
        )
    if not rows:
        console.print("[yellow]No results[/yellow]")
        return
    table = Table(title=f"{entity} – top {top}", show_lines=True)
    for col in rows[0].keys():
        table.add_column(col, style="cyan")
    for row in rows:
        table.add_row(*[str(v) for v in row.values()])
    console.print(table)


if __name__ == "__main__":
    cli()
