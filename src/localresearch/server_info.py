"""Laufende Server-Version und MCP-Tool-Katalog (Diagnose / AnythingLLM)."""
from __future__ import annotations

import sys

from . import config
from .tool_manifest import MCP_TOOL_NAMES, MCP_TOOL_SPECS, ParamRow
from .version import __version__


def _params_table(rows: list[ParamRow]) -> str:
    lines = [
        "| Parameter | Typ | Pflicht | Beschreibung |",
        "| --- | --- | --- | --- |",
    ]
    for name, typ, req, desc in rows:
        lines.append(f"| {name} | {typ} | {req} | {desc} |")
    return "\n".join(lines)


def _version_section() -> str:
    rows = [
        ("Release (laufend)", __version__),
        ("RUNNING_VERSION", f"localresearch-mcp {__version__}"),
        ("LR_HOME", str(config.HOME)),
        ("Projekt", str(config.ROOT)),
        ("Python", f"{sys.version.split()[0]} ({sys.executable})"),
        ("LR_LLM_ENABLED", str(int(config.LLM_ENABLED))),
        ("LR_ANSWER_FILE_HINT", str(int(config.ANSWER_FILE_HINT))),
        ("AnythingLLM-Präfix", "localresearch_"),
        ("Anzahl MCP-Tools", str(len(MCP_TOOL_NAMES))),
    ]
    lines = [
        "## Version",
        "",
        "| Feld | Wert |",
        "| --- | --- |",
    ]
    for field, value in rows:
        lines.append(f"| {field} | {value} |")
    lines.extend(
        [
            "",
            "Abgleich: Zeile **Release (laufend)** muss zur erwarteten Paketversion passen "
            "(z. B. nach `git pull`). MCP-JSON muss auf den aktuellen `launcher.py` zeigen.",
        ]
    )
    return "\n".join(lines)


def format_tool_catalog() -> str:
    parts = [
        "# localresearch-mcp",
        "",
        _version_section(),
        "",
        "## MCP-Endpunkte",
        "",
    ]
    for name in MCP_TOOL_NAMES:
        spec = MCP_TOOL_SPECS.get(name)
        if not spec:
            continue
        parts.append(f"### localresearch_{name}")
        parts.append("")
        parts.append(spec.description.strip())
        parts.append("")
        parts.append(_params_table(spec.params))
        parts.append("")
    return "\n".join(parts).rstrip()


async def server_info_text() -> str:
    return format_tool_catalog()