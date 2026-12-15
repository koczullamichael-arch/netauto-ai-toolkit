"""Turn raw diffs / compliance findings into a short, client-readable report
using the Claude API. This is the layer that turns "a pile of config text"
into something a non-network-engineer (or a time-pressed admin) can act on.

Requires ANTHROPIC_API_KEY in the environment. Model id is overridable via
ANTHROPIC_MODEL for easy upgrades.
"""
from __future__ import annotations

import os

import anthropic

from netauto.compliance import Finding

DEFAULT_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

_SYSTEM_PROMPT = (
    "Du bist Netzwerk-Auditor. Du bekommst rohe Konfigurations-Diffs oder "
    "Compliance-Befunde eines Netzwerkgeraets und fasst sie fuer einen "
    "IT-Verantwortlichen zusammen, der kein Netzwerk-Experte ist. "
    "Antworte auf Deutsch, in maximal 6 Saetzen oder Bulletpoints, "
    "priorisiere nach Risiko (kritisch zuerst), und schlage bei kritischen "
    "Punkten eine konkrete naechste Aktion vor. Keine Allgemeinplaetze."
)


def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def summarize_diff(device_name: str, diff_text: str, model: str = DEFAULT_MODEL) -> str:
    if not diff_text.strip():
        return "Keine Config-Aenderung seit dem letzten Backup."

    message = _client().messages.create(
        model=model,
        max_tokens=500,
        system=_SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"Geraet: {device_name}\n\n"
                f"Config-Diff (unified diff Format):\n```\n{diff_text}\n```\n\n"
                "Was hat sich geaendert, und ist etwas davon sicherheitsrelevant?"
            ),
        }],
    )
    return message.content[0].text


def explain_compliance(device_name: str, findings: list[Finding], model: str = DEFAULT_MODEL) -> str:
    failed = [f for f in findings if not f.passed]
    if not failed:
        return f"{device_name}: Alle Compliance-Checks bestanden."

    findings_text = "\n".join(f"- [{f.severity}] {f.rule_id}: {f.message}" for f in failed)
    message = _client().messages.create(
        model=model,
        max_tokens=500,
        system=_SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"Geraet: {device_name}\n\n"
                f"Fehlgeschlagene Compliance-Checks:\n{findings_text}\n\n"
                "Fasse das Risiko zusammen und priorisiere die naechsten Schritte."
            ),
        }],
    )
    return message.content[0].text
