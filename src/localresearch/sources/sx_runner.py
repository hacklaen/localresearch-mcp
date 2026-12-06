"""Startet SearXNG und beendet sich selbst, sobald der aufrufende MCP-Server nicht mehr lebt (keine Zombie-Prozesse).

Aufruf (mit dem Python von SearXNG): python sx_runner.py <PID des Elternprozesses> [Modul, Standard searx.webapp]
Nur Standardbibliothek."""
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
