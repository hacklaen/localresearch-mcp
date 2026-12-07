from pathlib import Path

from localresearch.version import __version__


def test_version_matches_pyproject():
    text = Path(__file__).resolve().parents[1].joinpath("pyproject.toml").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip().startswith("version ="):
            ver = line.split("=", 1)[1].strip().strip('"')
            assert ver == __version__
            return
    raise AssertionError("version in pyproject.toml missing")