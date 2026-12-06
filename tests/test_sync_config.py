from pathlib import Path

import pytest

from localresearch import sync_config
from localresearch.sync_config import SyncConfigError, sync_local_config, _searxng_secret


def test_sync_profiles_with_backup(monkeypatch, tmp_path):
    root = tmp_path / "proj"
    cfg = root / "config"
    cfg.mkdir(parents=True)
    home = tmp_path / "lr"
    home.mkdir()
    tpl = cfg / "profiles.yml"
    tpl.write_text("profiles:\n  medizin:\n    sources: []\n", encoding="utf-8")
    (cfg / "system_prompt.md").write_text("prompt\n", encoding="utf-8")
    user = home / "profiles.yml"
    user.write_text("profiles:\n  old:\n    sources: []\n", encoding="utf-8")

    monkeypatch.setattr(sync_config.config, "ROOT", root)
    monkeypatch.setattr(sync_config.config, "HOME", home)
    monkeypatch.setattr(sync_config.config, "PROFILES_DEFAULT", tpl)
    monkeypatch.setattr(sync_config.config, "PROFILES_USER", user)
    monkeypatch.setattr(sync_config.config, "SEARXNG_SETTINGS", home / "searxng" / "settings.yml")

    report = sync_local_config(profiles=True, system_prompt=False)
    assert "profiles.yml aktualisiert" in report
    assert "medizin" in user.read_text(encoding="utf-8")
    backups = list(home.glob("profiles.yml.bak.*"))
    assert len(backups) == 1
    assert "old" in backups[0].read_text(encoding="utf-8")


def test_sync_requires_one_option():
    with pytest.raises(SyncConfigError):
        sync_local_config(profiles=False, system_prompt=False, searxng_settings=False)


def test_searxng_secret_preserved(monkeypatch, tmp_path):
    root = tmp_path / "proj"
    cfg = root / "config"
    cfg.mkdir(parents=True)
    home = tmp_path / "lr"
    sx = home / "searxng"
    sx.mkdir(parents=True)
    tpl = cfg / "searxng-settings.yml"
    tpl.write_text("secret_key: '__SECRET__'\nengines:\n", encoding="utf-8")
    dest = sx / "settings.yml"
    dest.write_text("secret_key: 'keep-me'\nengines:\n", encoding="utf-8")

    monkeypatch.setattr(sync_config.config, "ROOT", root)
    monkeypatch.setattr(sync_config.config, "HOME", home)
    monkeypatch.setattr(sync_config.config, "PROFILES_DEFAULT", cfg / "profiles.yml")
    monkeypatch.setattr(sync_config.config, "PROFILES_USER", home / "profiles.yml")
    monkeypatch.setattr(sync_config.config, "SEARXNG_SETTINGS", dest)

    sync_local_config(profiles=False, system_prompt=False, searxng_settings=True, backup=False)
    assert _searxng_secret(dest) == "keep-me"
    assert "keep-me" in dest.read_text(encoding="utf-8")