"""Command-line entrypoint: netauto backup|compliance|diff|ai-review|docgen|serve"""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from netauto import ai_review, backup, compliance, diff as diff_mod
from netauto.connectors import fetch_running_config
from netauto.inventory import InventoryError, get_device, load_inventory

app = typer.Typer(help="AI-gestuetzte Netzwerk-Automatisierung (Cisco IOS / Mikrotik RouterOS)")
console = Console()


@app.command()
def backup_all():
    """Config-Backup fuer alle Geraete im Inventory ziehen."""
    try:
        devices = load_inventory()
    except InventoryError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)

    for device in devices:
        try:
            path = backup.backup_device(device)
            console.print(f"[green]OK[/green] {device.name} -> {path}")
        except Exception as exc:  # noqa: BLE001 - CLI boundary, surface any failure per device
            console.print(f"[red]FEHLER[/red] {device.name}: {exc}")


@app.command()
def audit(device_name: str, ai: bool = typer.Option(False, help="Claude-Zusammenfassung dazu erzeugen")):
    """Compliance-Checks gegen das letzte Backup eines Geraets laufen lassen."""
    device = get_device(device_name)
    latest = Path(backup.BACKUP_ROOT) / device.name / "latest.cfg"
    if not latest.exists():
        console.print(f"[red]Kein Backup fuer {device_name} gefunden. Erst 'netauto backup-all' laufen lassen.[/red]")
        raise typer.Exit(1)

    findings = compliance.run_compliance(device.device_type, latest.read_text())

    table = Table(title=f"Compliance: {device_name}")
    table.add_column("Status")
    table.add_column("Rule")
    table.add_column("Severity")
    table.add_column("Message")
    for f in findings:
        status = "[green]PASS[/green]" if f.passed else "[red]FAIL[/red]"
        table.add_row(status, f.rule_id, f.severity, f.message)
    console.print(table)

    if ai:
        console.print("\n[bold]Claude-Zusammenfassung:[/bold]")
        console.print(ai_review.explain_compliance(device_name, findings))


@app.command()
def diff(device_name: str, old: str, new: str):
    """Zwei Backup-Snapshots eines Geraets vergleichen (Dateinamen aus backups/<device>/)."""
    device_dir = backup.BACKUP_ROOT / device_name
    diff_text = diff_mod.diff_configs(device_dir / old, device_dir / new)
    console.print(diff_text or "[dim]Keine Unterschiede.[/dim]")


@app.command()
def ai_summarize_diff(device_name: str, old: str, new: str):
    """Diff zwischen zwei Snapshots ziehen und per Claude zusammenfassen lassen."""
    device_dir = backup.BACKUP_ROOT / device_name
    diff_text = diff_mod.diff_configs(device_dir / old, device_dir / new)
    console.print(ai_review.summarize_diff(device_name, diff_text))


@app.command()
def docgen(device_name: str, out: str = typer.Option(None, help="Zieldatei, sonst stdout")):
    """Netzwerk-Dokumentation per Claude aus der aktuellen Live-Config generieren."""
    from netauto import docgen as docgen_mod

    device = get_device(device_name)
    config = fetch_running_config(device)
    doc = docgen_mod.generate_documentation(device.name, device.device_type, config)

    if out:
        Path(out).write_text(doc)
        console.print(f"[green]Geschrieben:[/green] {out}")
    else:
        console.print(doc)


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000):
    """Dashboard-API starten (FastAPI)."""
    import uvicorn

    uvicorn.run("api.main:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    app()
