"""Rule-based compliance checks against raw device configs.

These are deliberately simple regex/substring checks on the config text,
not a full config-grammar parser -- that's the right tradeoff for a set of
baseline hardening checks like these, and it keeps the ruleset easy for a
client to read and extend themselves.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


@dataclass
class Finding:
    rule_id: str
    severity: str  # "critical" | "warning" | "info"
    passed: bool
    message: str


Rule = Callable[[str], Finding]


# ---------------------------------------------------------------------------
# Cisco IOS / IOS-XE
# ---------------------------------------------------------------------------

def _cisco_ntp(config: str) -> Finding:
    passed = bool(re.search(r"^ntp server\s+\S+", config, re.MULTILINE))
    return Finding("cisco-ntp-configured", "warning", passed,
                    "NTP-Server konfiguriert" if passed else "Kein 'ntp server' gefunden - Uhrzeit-Drift riskiert falsche Log-Zeitstempel")


def _cisco_no_weak_snmp(config: str) -> Finding:
    weak = re.search(r"^snmp-server community\s+(public|private)\b", config, re.MULTILINE | re.IGNORECASE)
    passed = weak is None
    return Finding("cisco-no-default-snmp", "critical", passed,
                    "Keine Default-SNMP-Community gefunden" if passed else "Default-SNMP-Community 'public'/'private' aktiv - unverschluesselter, weithin bekannter Zugriff")


def _cisco_login_banner(config: str) -> Finding:
    passed = bool(re.search(r"^banner (motd|login)\s", config, re.MULTILINE))
    return Finding("cisco-login-banner", "info", passed,
                    "Login-Banner vorhanden" if passed else "Kein Login-Banner konfiguriert (rechtlich relevant bei Missbrauchsverfolgung)")


def _cisco_enable_secret(config: str) -> Finding:
    has_secret = bool(re.search(r"^enable secret\s", config, re.MULTILINE))
    has_weak = bool(re.search(r"^enable password\s", config, re.MULTILINE))
    passed = has_secret and not has_weak
    msg = "enable secret gesetzt" if passed else "Kein 'enable secret' (oder noch unverschluesseltes 'enable password') gefunden"
    return Finding("cisco-enable-secret", "critical", passed, msg)


def _cisco_ssh_only_vty(config: str) -> Finding:
    vty_blocks = re.findall(r"line vty .*?\n(.*?)(?=\nline |\Z)", config, re.DOTALL)
    if not vty_blocks:
        return Finding("cisco-ssh-only-vty", "warning", False, "Keine 'line vty'-Sektion gefunden")
    passed = all("transport input ssh" in block for block in vty_blocks)
    msg = "Alle VTY-Lines auf SSH-only beschraenkt" if passed else "Mindestens eine VTY-Line erlaubt Telnet oder 'transport input all'"
    return Finding("cisco-ssh-only-vty", "critical", passed, msg)


CISCO_RULES: list[Rule] = [
    _cisco_ntp,
    _cisco_no_weak_snmp,
    _cisco_login_banner,
    _cisco_enable_secret,
    _cisco_ssh_only_vty,
]


# ---------------------------------------------------------------------------
# Mikrotik RouterOS (text as produced by `/export`)
# ---------------------------------------------------------------------------

def _mikrotik_ntp(config: str) -> Finding:
    passed = bool(re.search(r"/system ntp client[\s\S]{0,200}?enabled=yes", config))
    return Finding("mikrotik-ntp-configured", "warning", passed,
                    "NTP-Client aktiv" if passed else "NTP-Client nicht aktiv oder nicht gefunden")


def _mikrotik_insecure_services_disabled(config: str) -> Finding:
    # Look at the /ip service export block for telnet/ftp/plain-www lines
    # that are not explicitly disabled.
    block_match = re.search(r"/ip service\n([\s\S]*?)(?=\n/|\Z)", config)
    if not block_match:
        return Finding("mikrotik-insecure-services-disabled", "warning", False, "Kein '/ip service'-Block gefunden")
    block = block_match.group(1)
    offenders = []
    for svc in ("telnet", "ftp", "www"):
        # Lookahead on whitespace/']' avoids "www" matching "www-ssl".
        svc_pattern = re.compile(rf"default-name={svc}(?=[\s\]])")
        for line in block.splitlines():
            if svc_pattern.search(line) and "disabled=yes" not in line:
                offenders.append(svc)
                break
    passed = not offenders
    msg = "Telnet/FTP/unverschluesseltes WWW deaktiviert" if passed else f"Unsichere Dienste aktiv: {', '.join(offenders)}"
    return Finding("mikrotik-insecure-services-disabled", "critical", passed, msg)


def _mikrotik_remote_logging(config: str) -> Finding:
    passed = bool(re.search(r"/system logging action[\s\S]{0,300}?target=remote", config))
    return Finding("mikrotik-remote-logging", "warning", passed,
                    "Remote-Syslog konfiguriert" if passed else "Kein Remote-Syslog-Target gefunden - Logs ueberleben einen Geraeteausfall nicht")


def _mikrotik_firewall_default_drop(config: str) -> Finding:
    passed = bool(re.search(r"/ip firewall filter[\s\S]*?chain=input[\s\S]*?action=drop", config))
    return Finding("mikrotik-firewall-default-drop", "critical", passed,
                    "Default-Drop-Regel auf Input-Chain vorhanden" if passed else "Keine erkennbare Default-Drop-Regel auf der Input-Chain")


MIKROTIK_RULES: list[Rule] = [
    _mikrotik_ntp,
    _mikrotik_insecure_services_disabled,
    _mikrotik_remote_logging,
    _mikrotik_firewall_default_drop,
]


_RULESETS: dict[str, list[Rule]] = {
    "cisco_ios": CISCO_RULES,
    "cisco_xe": CISCO_RULES,
    "mikrotik_routeros": MIKROTIK_RULES,
}


def run_compliance(device_type: str, config: str) -> list[Finding]:
    rules = _RULESETS.get(device_type)
    if rules is None:
        raise ValueError(f"No compliance ruleset for device_type '{device_type}'")
    return [rule(config) for rule in rules]
