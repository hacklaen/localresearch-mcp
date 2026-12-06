"""Optional (Terminal): trägt den Server in AnythingLLM ein. Finder-Nutzer fügen das JSON per GUI ein.
Aufruf: /usr/local/bin/python3 scripts/configure_anythingllm.py"""
import json, shutil, sys, time
from pathlib import Path

launcher = Path(__file__).resolve().parents[1] / "launcher.py"
d = Path.home() / "Library/Application Support/anythingllm-desktop/storage/plugins"
d.mkdir(parents=True, exist_ok=True)
f = d / "anythingllm_mcp_servers.json"
data = {"mcpServers": {}}
if f.exists():
    shutil.copy(f, f.with_suffix(f".bak-{int(time.time())}.json"))
    try:
        data = json.loads(f.read_text(encoding="utf-8")) or data
    except json.JSONDecodeError:
        print("Bestehende Datei ist kein gültiges JSON - Backup liegt daneben, es wird neu angelegt.")
data.setdefault("mcpServers", {})["localresearch"] = {"command": sys.executable, "args": [str(launcher)]}
f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Eingetragen in: {f}")
