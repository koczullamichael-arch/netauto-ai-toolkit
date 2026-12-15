"""Minimal FastAPI dashboard over the backup/compliance data.

Deliberately reads from the last on-disk backup rather than connecting to
devices live on every request -- a dashboard should be fast and should not
be able to accidentally hammer production network gear.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from netauto import backup, compliance
from netauto.inventory import InventoryError, load_inventory

app = FastAPI(title="NetAuto AI Toolkit")

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/devices")
def list_devices():
    try:
        devices = load_inventory()
    except InventoryError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return [
        {"name": d.name, "device_type": d.device_type, "tags": d.tags}
        for d in devices
    ]


@app.get("/api/devices/{device_name}/compliance")
def device_compliance(device_name: str):
    devices = {d.name: d for d in load_inventory()}
    device = devices.get(device_name)
    if device is None:
        raise HTTPException(status_code=404, detail=f"Unknown device '{device_name}'")

    latest = backup.BACKUP_ROOT / device_name / "latest.cfg"
    if not latest.exists():
        raise HTTPException(status_code=404, detail="No backup found yet. Run 'netauto backup-all' first.")

    findings = compliance.run_compliance(device.device_type, latest.read_text())
    return {
        "device": device_name,
        "passed": sum(1 for f in findings if f.passed),
        "failed": sum(1 for f in findings if not f.passed),
        "findings": [f.__dict__ for f in findings],
    }


@app.get("/api/devices/{device_name}/backups")
def device_backups(device_name: str):
    snapshots = backup.list_snapshots(device_name)
    return [s.name for s in snapshots]
