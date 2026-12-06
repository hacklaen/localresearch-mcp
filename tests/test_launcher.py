import importlib.util, json, os, subprocess, sys, tarfile, io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _load(tmp_path, monkeypatch, name):
    monkeypatch.setenv("LR_HOME", str(tmp_path))
    spec = importlib.util.spec_from_file_location(name, ROOT / "launcher.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def _run(home, lines):
    env = {**os.environ, "LR_HOME": str(home), "LR_NO_INSTALL": "1"}
    p = subprocess.run([sys.executable, str(ROOT / "launcher.py")], input="\n".join(json.dumps(l) for l in lines) + "\n",
                       capture_output=True, text=True, env=env, timeout=60)
    return [json.loads(x) for x in p.stdout.splitlines() if x.strip()]

CALL = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "research"}}

def _fake_venv(tmp_path, mod, script):
    py = tmp_path / "venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text(script); py.chmod(0o755)
    (tmp_path / "core.ok").write_text(mod.reqs_hash())

def test_stub_handshake_and_status(tmp_path):
    out = _run(tmp_path, [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "research", "arguments": {"queries": ["x"]}}},
        {"jsonrpc": "2.0", "id": 4, "method": "unknown/thing"},
    ])
    assert [o["id"] for o in out] == [1, 2, 3, 4]
    assert out[0]["result"]["protocolVersion"] == "2025-03-26"
    assert {t["name"] for t in out[1]["result"]["tools"]} == {
        "research", "fetch_page", "list_sources", "sync_local_config",
    }
    assert "Einrichtung" in out[2]["result"]["content"][0]["text"]
    assert out[3]["error"]["code"] == -32601

def test_stub_copies_default_profiles_once(tmp_path):
    _run(tmp_path, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}])
    f = tmp_path / "profiles.yml"
    assert f.exists() and "medizin" in f.read_text()
    f.write_text("profiles: {custom: {sources: [{type: pubmed}]}}")
    _run(tmp_path, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}])
    assert "custom" in f.read_text()

def test_failed_status_is_reported(tmp_path):
    (tmp_path / "status.json").write_text(json.dumps({"state": "failed", "step": "SearXNG", "detail": "boom"}))
    t = _run(tmp_path, [CALL])[0]["result"]["content"][0]["text"]
    assert "fehlgeschlagen" in t and "boom" in t

def test_broken_venv_keeps_connection_open_and_explains(tmp_path, monkeypatch):
    mod = _load(tmp_path, monkeypatch, "launcher_c")
    _fake_venv(tmp_path, mod, '#!/bin/sh\necho "ModuleNotFoundError: No module named mcp" >&2\nexit 1\n')
    t = _run(tmp_path, [CALL])[0]["result"]["content"][0]["text"]
    assert "nicht starten" in t and "No module named mcp" in t
    assert "Start:" in (tmp_path / "launcher.log").read_text()

def test_stale_failure_is_cleared_when_import_check_passes(tmp_path, monkeypatch):
    mod = _load(tmp_path, monkeypatch, "launcher_d")
    _fake_venv(tmp_path, mod, "#!/bin/sh\nexit 0\n")
    (tmp_path / "status.json").write_text(json.dumps({"state": "failed", "step": "Server-Umgebung", "detail": "alt"}))
    env = {**os.environ, "LR_HOME": str(tmp_path), "LR_NO_INSTALL": "1"}
    subprocess.run([sys.executable, str(ROOT / "launcher.py")], input="", capture_output=True, text=True, env=env, timeout=60)
    assert json.loads((tmp_path / "status.json").read_text())["state"] == "ready"
    assert "Starte echten Server" in (tmp_path / "launcher.log").read_text()

def test_other_failures_are_not_cleared(tmp_path, monkeypatch):
    mod = _load(tmp_path, monkeypatch, "launcher_e")
    _fake_venv(tmp_path, mod, "#!/bin/sh\nexit 0\n")
    (tmp_path / "status.json").write_text(json.dumps({"state": "failed", "step": "SearXNG", "detail": "x"}))
    env = {**os.environ, "LR_HOME": str(tmp_path), "LR_NO_INSTALL": "1"}
    subprocess.run([sys.executable, str(ROOT / "launcher.py")], input="", capture_output=True, text=True, env=env, timeout=60)
    assert json.loads((tmp_path / "status.json").read_text())["step"] == "SearXNG"

def test_safe_extract_strips_and_blocks_traversal(tmp_path, monkeypatch):
    mod = _load(tmp_path, monkeypatch, "launcher_a")
    good = tmp_path / "good.tar.gz"
    with tarfile.open(good, "w:gz") as tf:
        data = b"hi"; ti = tarfile.TarInfo("repo-master/a/b.txt"); ti.size = len(data); tf.addfile(ti, io.BytesIO(data))
    mod.safe_extract_strip1(good, tmp_path / "out")
    assert (tmp_path / "out" / "a" / "b.txt").read_bytes() == b"hi"
    bad = tmp_path / "bad.tar.gz"
    with tarfile.open(bad, "w:gz") as tf:
        ti = tarfile.TarInfo("repo/../../evil.txt"); ti.size = 1; tf.addfile(ti, io.BytesIO(b"x"))
    try:
        mod.safe_extract_strip1(bad, tmp_path / "out2"); raised = False
    except RuntimeError:
        raised = True
    assert raised and not (tmp_path / "evil.txt").exists()

def test_core_not_ready_without_venv(tmp_path, monkeypatch):
    mod = _load(tmp_path, monkeypatch, "launcher_b")
    assert not mod.core_ready() and not mod.sx_ready()
