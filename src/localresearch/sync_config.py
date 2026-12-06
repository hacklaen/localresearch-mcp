"""Vorlagen aus dem Projektordner nach ``LR_HOME`` kopieren (mit Backup).

Nutzen
------
Wenn das Repo neue Standard-Profile oder Prompt-Texte mitliefert, bleibt die bestehende
``LR_HOME/profiles.yml`` sonst unverändert. ``sync_local_config`` legt Backups an und
überschreibt nur ausgewählte Dateien aus ``config/*``.

CLI: ``python -m localresearch.sync_config`` oder ``launcher.py --sync-config``.
"""
from __future__ import annotations

import argparse
import re
import secrets
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from . import config

SECRET_RE = re.compile(r"""secret_key:\s*['"]([^'"]+)['"]""")


class SyncConfigError(ValueError):
    pass


@dataclass(frozen=True)
class SyncTarget:
    label: str
    template: Path
    dest: Path


def _targets() -> list[SyncTarget]:
    root = config.ROOT / "config"
    return [
        SyncTarget("profiles.yml", config.PROFILES_DEFAULT, config.PROFILES_USER),
        SyncTarget("system_prompt.md", root / "system_prompt.md", config.HOME / "system_prompt.md"),
        SyncTarget(
            "searxng/settings.yml",
            root / "searxng-settings.yml",
            config.SEARXNG_SETTINGS,
        ),
    ]


def _backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.name}.bak.{stamp}")
    shutil.copy2(path, dest)
    return dest


def _searxng_secret(existing: Path) -> str | None:
    if not existing.exists():
        return None
    m = SECRET_RE.search(existing.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def _write_searxng_settings(template: Path, dest: Path) -> None:
    if not template.exists():
        raise SyncConfigError(f"Vorlage fehlt: {template}")
    secret = _searxng_secret(dest) or secrets.token_hex(32)
    text = template.read_text(encoding="utf-8").replace("__SECRET__", secret)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")


def sync_local_config(
    *,
    profiles: bool = True,
    system_prompt: bool = True,
    searxng_settings: bool = False,
    backup: bool = True,
) -> str:
    """Kopiert ausgewählte Vorlagen nach LR_HOME. Gibt einen deutschsprachigen Bericht zurück."""
    if not any((profiles, system_prompt, searxng_settings)):
        raise SyncConfigError("Mindestens eine Option (profiles, system_prompt, searxng_settings) muss aktiv sein.")

    config.HOME.mkdir(parents=True, exist_ok=True)
    lines = [
        f"Synchronisation der Basis-Konfiguration nach {config.HOME}",
        f"Vorlagen aus: {config.ROOT / 'config'}",
        "",
    ]
    want = {
        "profiles.yml": profiles,
        "system_prompt.md": system_prompt,
        "searxng/settings.yml": searxng_settings,
    }

    for t in _targets():
        if not want.get(t.label):
            continue
        if not t.template.exists():
            lines.append(f"— {t.label}: übersprungen (Vorlage fehlt unter {t.template})")
            continue
        bak: Path | None = None
        if backup and t.dest.exists():
            bak = _backup(t.dest)
        t.dest.parent.mkdir(parents=True, exist_ok=True)
        if t.label == "searxng/settings.yml":
            _write_searxng_settings(t.template, t.dest)
            lines.append(
                f"✓ {t.label} aktualisiert"
                + (f" (Backup: {bak.name})" if bak else "")
                + " — bestehender secret_key beibehalten, falls vorhanden."
            )
        else:
            shutil.copy2(t.template, t.dest)
            lines.append(f"✓ {t.label} aktualisiert" + (f" (Backup: {bak.name})" if bak else ""))

    lines.append("")
    lines.append(
        "Hinweis: Eigene Anpassungen in den Backups (*.bak.*) liegen im gleichen Ordner. "
        "system_prompt.md in AnythingLLM ggf. manuell aus LR_HOME übernehmen."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Projekt-Vorlagen nach LR_HOME kopieren (mit Backup).")
    p.add_argument("--no-backup", action="store_true", help="Keine .bak.*-Dateien anlegen")
    p.add_argument("--no-system-prompt", action="store_true", help="system_prompt.md nicht kopieren")
    p.add_argument("--searxng-settings", action="store_true", help="Auch searxng/settings.yml aus Vorlage (secret_key bleibt)")
    args = p.parse_args(argv)
    try:
        print(
            sync_local_config(
                profiles=True,
                system_prompt=not args.no_system_prompt,
                searxng_settings=args.searxng_settings,
                backup=not args.no_backup,
            )
        )
    except SyncConfigError as e:
        print(f"FEHLER: {e}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())