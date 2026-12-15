"""Pull running configs and store them as timestamped, diffable snapshots.

Layout per device:
    backups/<device-name>/<YYYY-MM-DDTHHMMSS>.cfg
    backups/<device-name>/latest.cfg   (always a copy of the newest snapshot)
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from netauto.connectors import fetch_running_config
from netauto.inventory import Device

BACKUP_ROOT = Path(__file__).resolve().parent.parent / "backups"


def backup_device(device: Device, root: Path = BACKUP_ROOT) -> Path:
    config = fetch_running_config(device)

    device_dir = root / device.name
    device_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    snapshot_path = device_dir / f"{timestamp}.cfg"
    snapshot_path.write_text(config)

    latest_path = device_dir / "latest.cfg"
    latest_path.write_text(config)

    return snapshot_path


def list_snapshots(device_name: str, root: Path = BACKUP_ROOT) -> list[Path]:
    device_dir = root / device_name
    if not device_dir.exists():
        return []
    return sorted(p for p in device_dir.glob("*.cfg") if p.name != "latest.cfg")
