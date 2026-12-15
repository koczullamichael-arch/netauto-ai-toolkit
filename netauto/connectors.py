"""Thin wrapper around Netmiko so the rest of the codebase doesn't need to
know per-vendor command syntax for "give me the running config"."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from netmiko import ConnectHandler

from netauto.inventory import Device

# Netmiko already knows how to open a session per device_type; we only need
# to know the right command to dump a full, comparable config.
_CONFIG_COMMANDS = {
    "cisco_ios": "show running-config",
    "cisco_xe": "show running-config",
    "cisco_nxos": "show running-config",
    "mikrotik_routeros": "/export",
}


class UnsupportedDeviceType(RuntimeError):
    pass


@contextmanager
def connect(device: Device) -> Iterator["ConnectHandler"]:
    connection = ConnectHandler(**device.to_netmiko_dict())
    try:
        yield connection
    finally:
        connection.disconnect()


def fetch_running_config(device: Device) -> str:
    command = _CONFIG_COMMANDS.get(device.device_type)
    if command is None:
        raise UnsupportedDeviceType(
            f"No config-dump command known for device_type '{device.device_type}'. "
            f"Add it to _CONFIG_COMMANDS in connectors.py."
        )
    with connect(device) as session:
        return session.send_command(command, read_timeout=30)
