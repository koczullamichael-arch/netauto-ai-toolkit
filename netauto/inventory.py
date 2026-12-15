"""Load the device inventory from YAML.

Credentials are never stored in the inventory file itself -- each device
entry names an environment variable (`password_env`) that holds the secret.
This keeps devices.yaml safe to inspect (and the .example variant safe to
commit) even though the file as a whole is gitignored.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_INVENTORY_PATH = Path(__file__).resolve().parent.parent / "inventory" / "devices.yaml"


@dataclass
class Device:
    name: str
    host: str
    device_type: str
    username: str
    password: str
    port: int = 22
    tags: list[str] | None = None

    def to_netmiko_dict(self) -> dict:
        return {
            "device_type": self.device_type,
            "host": self.host,
            "port": self.port,
            "username": self.username,
            "password": self.password,
        }


class InventoryError(RuntimeError):
    pass


def load_inventory(path: Path | None = None) -> list[Device]:
    path = path or DEFAULT_INVENTORY_PATH
    if not path.exists():
        raise InventoryError(
            f"No inventory file at {path}. Copy inventory/devices.yaml.example to "
            f"inventory/devices.yaml and fill in your devices."
        )

    raw = yaml.safe_load(path.read_text()) or {}
    devices = []
    for entry in raw.get("devices", []):
        password_env = entry.get("password_env")
        if not password_env:
            raise InventoryError(f"Device '{entry.get('name')}' is missing 'password_env'")
        password = os.environ.get(password_env)
        if password is None:
            raise InventoryError(
                f"Environment variable {password_env} is not set "
                f"(needed for device '{entry.get('name')}')"
            )
        devices.append(
            Device(
                name=entry["name"],
                host=entry["host"],
                device_type=entry["device_type"],
                username=entry["username"],
                password=password,
                port=entry.get("port", 22),
                tags=entry.get("tags", []),
            )
        )
    return devices


def get_device(name: str, path: Path | None = None) -> Device:
    for device in load_inventory(path):
        if device.name == name:
            return device
    raise InventoryError(f"No device named '{name}' in inventory")
