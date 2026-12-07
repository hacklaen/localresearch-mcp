from pathlib import Path

import pytest

from localresearch import config, sync_config
from localresearch.profiles import load_profiles
from localresearch.sync_config import SyncConfigError, deploy_config, deploy_searxng_settings, resolve_searxng_secret


def _layout(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    cfg = root / "config"
    local = root / "config-local"
    cfg.mkdir(parents=True)
    local.mkdir()
    home = tmp_path / "lr"
    home.mkdir()
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(config, "CONFIG_DIR", cfg)
    monkeypatch.setattr(config, "CONFIG_LOCAL_DIR", local)
    monkeypatch.setattr(config, "HOME", home)
    monkeypatch.setattr(config, "PROFILES_DEFAULT", cfg / "profiles.yml")
    monkeypatch.setattr(config, "PROFILES_LOCAL", local / "profiles.yml")
    monkeypatch.setattr(config, "PROFILES_LEGACY", home / "profiles.yml")
    monkeypatch.setattr(config, "SEARXNG_TEMPLATE", cfg / "searxng-settings.yml")
    monkeypatch.setattr(config, "SEARXNG_TEMPLATE_LOCAL", local / "searxng-settings.yml")
    monkeypatch.setattr(config, "SEARXNG_SECRET_FILE", local / "searxng-secret.txt")
    monkeypatch.setattr(config, "SEARXNG_SETTINGS", home / "searxng" / "settings.yml")
    monkeypatch.setattr(config, "SEARXNG_BASE", home / "searxng")
    return root, cfg, local, home


def test_deploy_searxng_uses_local_template(monkeypatch, tmp_path):
    _, cfg, local, home = _layout(tmp_path, monkeypatch)
    cfg.joinpath("profiles.yml").write_text(
        "profiles:\n  x:\n    sources:\n      - {type: pubmed}\n", encoding="utf-8"
    )
    cfg.joinpath("searxng-settings.yml").write_text("secret_key: '__SECRET__'\nbase: true\n", encoding="utf-8")
    local.joinpath("searxng-settings.yml").write_text("secret_key: '__SECRET__'\nbase: false\n", encoding="utf-8")
    (local / "searxng-secret.txt").write_text("my-secret", encoding="utf-8")
    deploy_searxng_settings(backup=False)
    text = config.SEARXNG_SETTINGS.read_text(encoding="utf-8")
    assert "my-secret" in text
    assert "base: false" in text


def test_resolve_secret_from_deployed(monkeypatch, tmp_path):
    _, _, _, home = _layout(tmp_path, monkeypatch)
    sx = home / "searxng"
    sx.mkdir(parents=True)
    config.SEARXNG_SETTINGS.write_text("secret_key: 'old-deploy'\n", encoding="utf-8")
    assert resolve_searxng_secret() == "old-deploy"


def test_deploy_config_validates_profiles(monkeypatch, tmp_path):
    _, cfg, _, _ = _layout(tmp_path, monkeypatch)
    cfg.joinpath("profiles.yml").write_text(
        "profiles:\n  x:\n    sources:\n      - {type: pubmed}\n", encoding="utf-8"
    )
    cfg.joinpath("searxng-settings.yml").write_text("secret_key: '__SECRET__'\n", encoding="utf-8")
    report = deploy_config(searxng=True, backup=False)
    assert "gültig" in report
    load_profiles()


def test_migration_hint_legacy_profiles(monkeypatch, tmp_path):
    _, cfg, _, home = _layout(tmp_path, monkeypatch)
    cfg.joinpath("profiles.yml").write_text(
        "profiles:\n  x:\n    sources:\n      - {type: pubmed}\n", encoding="utf-8"
    )
    cfg.joinpath("searxng-settings.yml").write_text("secret_key: '__SECRET__'\n", encoding="utf-8")
    home.joinpath("profiles.yml").write_text("old\n", encoding="utf-8")
    report = deploy_config(searxng=False, validate=True, backup=False)
    assert "Veraltete Profile" in report


def test_deploy_requires_option():
    with pytest.raises(SyncConfigError):
        deploy_config(searxng=False, validate=False)


def test_profiles_local_priority(monkeypatch, tmp_path):
    _, cfg, local, _ = _layout(tmp_path, monkeypatch)
    cfg.joinpath("profiles.yml").write_text("profiles:\n  default:\n    sources: []\n", encoding="utf-8")
    local.joinpath("profiles.yml").write_text(
        "profiles:\n  custom:\n    sources:\n      - {type: pubmed}\n", encoding="utf-8"
    )
    profs = load_profiles()
    assert "custom" in profs and "default" not in profs