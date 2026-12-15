"""Generate human-readable network documentation from a raw device config.

The pitch to a client: nobody maintains network documentation by hand after
month three. This regenerates it from the actual running config every time
a backup runs, so it can never drift out of date.
"""
from __future__ import annotations

import os

import anthropic

DEFAULT_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

_SYSTEM_PROMPT = (
    "Du erstellst technische Netzwerk-Dokumentation aus einer rohen "
    "Geraete-Konfiguration. Gib valides Markdown zurueck mit den Abschnitten: "
    "## Interfaces (Name, IP, Beschreibung, Status falls erkennbar), "
    "## VLANs (falls vorhanden), ## Routing (statische Routen, Routing-Protokolle), "
    "## Sicherheitsrelevantes (Management-Zugriff, ACLs/Firewall-Regeln). "
    "Erfinde nichts, das nicht in der Config steht -- wenn ein Abschnitt leer "
    "ist, schreibe 'nicht konfiguriert'."
)


def generate_documentation(device_name: str, device_type: str, raw_config: str,
                            model: str = DEFAULT_MODEL) -> str:
    client = anthropic.Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=1500,
        system=_SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"Geraet: {device_name} ({device_type})\n\n"
                f"Rohe Konfiguration:\n```\n{raw_config}\n```"
            ),
        }],
    )
    body = message.content[0].text
    return f"# Netzwerkdokumentation: {device_name}\n\n{body}\n"
