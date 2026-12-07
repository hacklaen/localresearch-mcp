"""Laufzeit-Deploy aus ``config/`` und ``config-local/`` (v. a. SearXNG nach LR_HOME).

Profile und System-Prompt werden **im Projekt** gelesen, nicht nach Application Support kopiert.
``deploy_config`` schreibt nur das, was der SearXNG-Prozess unter ``LR_HOME`` braucht.

CLI: ``python -m localresearch.sync_config`` oder ``launcher.py --sync-config``.
"""
from __future__ import annotations

import argparse
import re
import secrets
import shutil
import time
from pathlib import Path

from . import config
from .profiles import ProfileError, load_profiles

SECRET_RE = re.compile(r"""secret_key:\s*['"]([^'"]+)['"]""")


class SyncConfigError(ValueError):
    pass


def _backup(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.name}.bak.{stamp}")
    shutil.copy2(path, dest)
    return dest


def _read_secret_from_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    return text if text else None


def _searxng_secret_from_yaml(path: Path) -> str | None:
    if not path.is_file():
        return None
    m = SECRET_RE.search(path.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def resolve_searxng_secret() -> str:
    """secret_key: config-local/searxng-secret.txt → deployierte settings → neu generieren."""
    from_file = _read_secret_from_file(config.SEARXNG_SECRET_FILE)
    if from_file:
        return from_file
    local_yaml = _searxng_secret_from_yaml(config.SEARXNG_TEMPLATE_LOCAL)
    if local_yaml and "__SECRET__" not in local_yaml:
        return local_yaml
    deployed = _searxng_secret_from_yaml(config.SEARXNG_SETTINGS)
    if deployed:
        return deployed
    return secrets.token_hex(32)


def deploy_searxng_settings(*, backup: bool = True) -> list[str]:
    template = config.searxng_template_path()
    if not template.is_file():
        raise SyncConfigError(f"SearXNG-Vorlage fehlt: {template}")
    dest = config.SEARXNG_SETTINGS
    bak: Path | None = None
    if backup and dest.exists():
        bak = _backup(dest)
    secret = resolve_searxng_secret()
    text = template.read_text(encoding="utf-8").replace("__SECRET__", secret)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    msg = f"✓ searxng/settings.yml nach {dest} deployt"
    if bak:
        msg += f" (Backup: {bak.name})"
    msg += f" — Quelle: {template}"
    return [msg]


def migration_hints() -> list[str]:
    hints: list[str] = []
    if config.PROFILES_LEGACY.is_file() and not config.PROFILES_LOCAL.is_file():
        hints.append(
            f"Hinweis: Veraltete Profile unter {config.PROFILES_LEGACY} werden ignoriert. "
            f"Zum Behalten nach {config.PROFILES_LOCAL} kopieren und Application-Support-Datei löschen."
        )
    return hints


def deploy_config(*, searxng: bool = True, validate: bool = True, backup: bool = True) -> str:
    """Deploy + Validierung. Gibt einen deutschsprachigen Bericht zurück."""
    if not searxng and not validate:
        raise SyncConfigError("Mindestens searxng oder validate muss aktiv sein.")

    lines = [
        "Konfiguration (Projekt)",
        f"  Profile: {config.profiles_effective_path()}",
        f"  SearXNG-Vorlage: {config.searxng_template_path()}",
        f"  Laufzeit (LR_HOME): {config.HOME}",
        "",
    ]
    hints = migration_hints()
    if hints:
        lines.extend(hints)
        lines.append("")

    if validate:
        try:
            load_profiles()
            lines.append("✓ profiles.yml gültig (effektiver Pfad oben)")
        except ProfileError as e:
            raise SyncConfigError(str(e)) from e

    if searxng:
        lines.extend(deploy_searxng_settings(backup=backup))

    lines.append("")
    lines.append(
        "Bearbeiten: eigene Anpassungen in config-local/ (gitignored); Defaults in config/. "
        "Nach git pull ggf. launcher.py --sync-config und config/config-local sichern."
    )
    return "\n".join(lines)


def sync_local_config(
    *,
    profiles: bool = False,
    system_prompt: bool = False,
    searxng_settings: bool = True,
    backup: bool = True,
) -> str:
    """Abwärtskompatibel: entspricht deploy_config (profiles/system_prompt werden nicht mehr kopiert)."""
    del profiles, system_prompt
    return deploy_config(searxng=searxng_settings, validate=True, backup=backup)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="SearXNG-Config deployen und Profile validieren.")
    p.add_argument("--no-backup", action="store_true", help="Kein .bak.* vor Überschreiben von LR_HOME/searxng/settings.yml")
    p.add_argument("--no-searxng", action="store_true", help="Nur YAML-Validierung, kein SearXNG-Deploy")
    p.add_argument("--validate-only", action="store_true", help="Alias für --no-searxng")
    p.add_argument(
        "--searxng-settings",
        action="store_true",
        help="(Kompatibilität) SearXNG deployen — ohne Flag ebenfalls Standard",
    )
    args = p.parse_args(argv)
    searxng = not (args.no_searxng or args.validate_only)
    try:
        print(deploy_config(searxng=searxng, validate=True, backup=not args.no_backup))
    except SyncConfigError as e:
        print(f"FEHLER: {e}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())