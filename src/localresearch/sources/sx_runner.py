"""SearXNG-Wrapper: startet ``searx.webapp`` und beendet sich ohne Zombies.

Wird mit dem **SearXNG-venv-Python** gestartet (siehe ``searxng_adapter.ensure_running``).
Argument 1 ist die PID des MCP-Server-Prozesses zum Startzeitpunkt.

Warum PPID-Watch?
-----------------
AnythingLLM beendet den MCP-Server abrupt (Pipe zu). Signale erreichen SearXNG nicht
immer zuverlässig. Dieser Wrapper vergleicht ``os.getppid()`` alle ``LR_WATCH_INTERVAL``
Sekunden (Standard 2) mit der übergebenen PID und beendet die ganze Prozessgruppe via
``os._exit``, wenn der Parent gewechselt hat (Reparenting nach MCP-Ende).

Nur Standardbibliothek — der Launcher darf diese Datei nicht importieren.
"""
import os
import runpy
import sys
import threading
import time


def watch(ppid: int, interval: float) -> None:
    while True:
        time.sleep(interval)
        if os.getppid() != ppid:
            os._exit(0)


def main() -> None:
    ppid = int(sys.argv[1])
    module = sys.argv[2] if len(sys.argv) > 2 else "searx.webapp"
    interval = float(os.environ.get("LR_WATCH_INTERVAL", "2"))
    threading.Thread(target=watch, args=(ppid, interval), daemon=True).start()
    sys.path.insert(0, os.getcwd())
    runpy.run_module(module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()