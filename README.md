# NetAuto AI Toolkit

Config-Backup, Compliance-Audit und automatisch generierte Dokumentation
für Multi-Vendor-Netzwerke (Cisco IOS/IOS-XE, Mikrotik RouterOS) – mit
Claude als Layer, der rohe Config-Diffs und Audit-Befunde in Klartext für
nicht-technische Entscheider übersetzt.

## Warum dieses Projekt

Die meisten KMUs pflegen Netzwerk-Configs manuell: Backups werden
unregelmäßig gezogen (wenn überhaupt), Compliance-Checks laufen beim
Jahresaudit statt kontinuierlich, und Netzwerk-Dokumentation ist drei
Admin-Wechsel veraltet. Dieses Toolkit automatisiert alle drei Schritte und
nutzt die Claude API, um die Ergebnisse so aufzubereiten, dass sie auch von
jemandem gelesen werden können, der kein CCNA hat.

## Architektur

```
┌─────────────┐    SSH/API    ┌──────────────┐
│  Inventory   │──────────────▶│  Netmiko     │
│ (devices.yaml)│               │  Connector   │
└─────────────┘               └──────┬───────┘
                                      │ raw config
                                      ▼
                        ┌─────────────────────────┐
                        │  backup.py (Snapshots)   │
                        └───────────┬─────────────┘
                                     │
                 ┌───────────────────┼───────────────────┐
                 ▼                   ▼                    ▼
        ┌────────────────┐  ┌────────────────┐  ┌──────────────────┐
        │ compliance.py   │  │   diff.py       │  │   docgen.py       │
        │ (Regel-Checks)  │  │ (unified diff)  │  │ (Claude API)      │
        └────────┬────────┘  └────────┬────────┘  └──────────────────┘
                  │                    │
                  ▼                    ▼
         ┌──────────────────────────────────┐
         │   ai_review.py (Claude API)        │
         │   -> Klartext-Zusammenfassung      │
         └──────────────┬─────────────────────┘
                         ▼
              ┌────────────────────┐
              │  FastAPI Dashboard  │
              │  (api/main.py)      │
              └────────────────────┘
```

## Features

- **Multi-Vendor Config-Backup** (Cisco IOS/IOS-XE, Mikrotik RouterOS),
  versionierbar als Textdateien – einfach per `git` zu tracken.
- **Regelbasierte Compliance-Checks**: Default-Credentials, offene Telnet/
  FTP-Dienste, fehlende Firewall-Default-Drop-Regel, fehlendes NTP,
  fehlender Login-Banner, u.a.
- **Config-Diff** zwischen zwei Snapshots.
- **Claude-gestützte Zusammenfassung**: Diffs und Compliance-Befunde werden
  auf Deutsch, nach Risiko priorisiert, mit konkreter Handlungsempfehlung
  zusammengefasst.
- **Claude-generierte Netzwerkdokumentation** direkt aus der Live-Config –
  kann nie veralten, weil sie bei jedem Lauf neu erzeugt wird.
- **Minimales Dashboard** (FastAPI + vanilla JS) mit Compliance-Status pro
  Gerät.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp inventory/devices.yaml.example inventory/devices.yaml
# devices.yaml mit echten/Lab-Geräten befüllen (siehe docs/lab-setup.md)

export ANTHROPIC_API_KEY="sk-ant-..."
export CISCO_SANDBOX_PASSWORD="..."
export MIKROTIK_PASSWORD="..."
```

Kein eigenes Netzwerk-Hardware-Lab nötig – siehe
[`docs/lab-setup.md`](docs/lab-setup.md) für die kostenlose Cisco-DevNet-
Sandbox und ein lokales Mikrotik-CHR-Setup ohne Docker.

## Nutzung

```bash
# Config-Backup für alle Geräte im Inventory
python -m netauto.cli backup-all

# Compliance-Check gegen das letzte Backup, inkl. Claude-Zusammenfassung
python -m netauto.cli audit devnet-iosxe01 --ai

# Diff zwischen zwei Snapshots
python -m netauto.cli diff devnet-iosxe01 2026-01-10T080000Z.cfg 2026-01-11T080000Z.cfg

# Claude-Zusammenfassung des Diffs
python -m netauto.cli ai-summarize-diff devnet-iosxe01 2026-01-10T080000Z.cfg 2026-01-11T080000Z.cfg

# Netzwerk-Dokumentation aus der Live-Config generieren
python -m netauto.cli docgen devnet-iosxe01 --out docs/devnet-iosxe01.md

# Dashboard starten
python -m netauto.cli serve
# -> http://127.0.0.1:8000
```

## Tests

```bash
pytest
```

Die Compliance-Regeln sind gegen vier Fixture-Configs getestet (Cisco gut/
schlecht, Mikrotik gut/schlecht) – siehe `tests/fixtures/`.

## Erweiterbarkeit

- Weitere Hersteller: `_CONFIG_COMMANDS` in `netauto/connectors.py` und ein
  neues Regelset in `netauto/compliance.py` ergänzen.
- Weitere Compliance-Regeln: einfache Funktion `config -> Finding`, die
  passende Ruleset-Liste ergänzen.
- Scheduling: `netauto backup-all` eignet sich 1:1 für einen Cronjob.

## Lizenz

MIT – siehe [`LICENSE`](LICENSE).
