import asyncio, json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx
import yaml

from localresearch import config
from localresearch.sources import searxng_adapter as sa


def _serve(body: bytes, ctype: str):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _fake_install(tmp_path, monkeypatch, port):
    base = tmp_path / "searxng"
    (base / "venv" / "bin").mkdir(parents=True)
    (base / "venv" / "bin" / "python").write_text("#!/bin/sh\nexit 1\n")
    (base / "venv" / "bin" / "python").chmod(0o755)
    (base / "sx.ok").write_text("x")
    (base / "settings.yml").write_text("use_default_settings: true\nserver:\n  port: 8888\n  secret_key: abc\n")
    monkeypatch.setattr(config, "SEARXNG_BASE", base)
    monkeypatch.setattr(config, "SEARXNG_DIR", base)
    monkeypatch.setattr(config, "SEARXNG_VENV", base / "venv")
    monkeypatch.setattr(config, "SEARXNG_SETTINGS", base / "settings.yml")
    monkeypatch.setattr(config, "SEARXNG_RUNTIME_SETTINGS", base / "settings.runtime.yml")
    monkeypatch.setattr(config, "SEARXNG_LOG", base / "searxng.log")
    monkeypatch.setattr(config, "SEARXNG_URL", f"http://127.0.0.1:{port}")


def test_foreign_ok_server_is_not_mistaken_for_searxng(tmp_path, monkeypatch):
    srv = _serve(b"OK", "text/plain")
    try:
        _fake_install(tmp_path, monkeypatch, srv.server_address[1])
        async def go():
            async with httpx.AsyncClient() as c:
                return await sa._alive(c), await sa.ensure_running(c)
        alive, started = asyncio.run(go())
        assert alive is False and started is False
        assert "belegt" in sa.LAST_ERROR["text"] and "LR_SEARXNG_PORT" in sa.LAST_ERROR["text"]
    finally:
        srv.shutdown()


def test_real_searxng_like_json_is_alive(tmp_path, monkeypatch):
    srv = _serve(json.dumps({"query": "test", "results": []}).encode(), "application/json")
    try:
        _fake_install(tmp_path, monkeypatch, srv.server_address[1])
        async def go():
            async with httpx.AsyncClient() as c:
                return await sa._alive(c), await sa.ensure_running(c)
        assert asyncio.run(go()) == (True, True)
    finally:
        srv.shutdown()


def test_missing_install_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SEARXNG_BASE", tmp_path / "nope")
    monkeypatch.setattr(config, "SEARXNG_VENV", tmp_path / "nope" / "venv")
    monkeypatch.setattr(config, "SEARXNG_SETTINGS", tmp_path / "nope" / "settings.yml")
    monkeypatch.setattr(config, "SEARXNG_URL", "http://127.0.0.1:1")
    async def go():
        async with httpx.AsyncClient() as c:
            return await sa.ensure_running(c)
    assert asyncio.run(go()) is False
    assert "nicht installiert" in sa.LAST_ERROR["text"]


def test_runtime_settings_use_configured_port(tmp_path, monkeypatch):
    _fake_install(tmp_path, monkeypatch, 18999)
    path = sa.write_runtime_settings()
    data = yaml.safe_load(open(path))
    assert data["server"]["port"] == 18999 and data["server"]["bind_address"] == "127.0.0.1"
    assert data["server"]["secret_key"] == "abc" and data["use_default_settings"] is True
    assert "port: 8888" in config.SEARXNG_SETTINGS.read_text()


def test_default_port_is_not_8888():
    assert config.SEARXNG_PORT != 8888
