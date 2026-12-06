import os, subprocess, sys, textwrap, time
from pathlib import Path

from localresearch.sources import searxng_adapter as sa

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "src" / "localresearch" / "sources" / "sx_runner.py"


def _state(pid: int) -> str:
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def _gone(pid: int, timeout: float = 10.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        s = _state(pid)
        if not s or s.startswith("Z"):
            return True
        time.sleep(0.2)
    return False


def test_runner_exits_when_parent_dies(tmp_path):
    (tmp_path / "fakeapp.py").write_text("import time\ntime.sleep(120)\n")
    parent = textwrap.dedent(f"""
        import os, subprocess, sys, time
        p = subprocess.Popen([sys.executable, r"{RUNNER}", str(os.getpid()), "fakeapp"], cwd=r"{tmp_path}",
                             env={{**os.environ, "LR_WATCH_INTERVAL": "0.3"}})
        print(p.pid, flush=True)
        time.sleep(1.0)
        os._exit(0)
    """)
    out = subprocess.run([sys.executable, "-c", parent], capture_output=True, text=True, timeout=30).stdout
    child = int(out.split()[0])
    try:
        assert _gone(child), "Runner lief nach Ende des Elternprozesses weiter"
    finally:
        try:
            os.kill(child, 9)
        except OSError:
            pass


def test_runner_keeps_running_while_parent_lives(tmp_path):
    (tmp_path / "fakeapp.py").write_text("import time\ntime.sleep(120)\n")
    p = subprocess.Popen([sys.executable, str(RUNNER), str(os.getpid()), "fakeapp"], cwd=tmp_path,
                         env={**os.environ, "LR_WATCH_INTERVAL": "0.2"})
    try:
        time.sleep(1.5)
        assert p.poll() is None
    finally:
        p.kill(); p.wait()


def test_adapter_stop_terminates_child():
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    sa._proc = p
    sa.stop()
    assert p.poll() is not None and sa._proc is None
    sa.stop()


def test_launcher_stop_kills_matching_processes(tmp_path):
    victim = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)", "sx_runner.py"])
    try:
        env = {**os.environ, "LR_HOME": str(tmp_path)}
        r = subprocess.run([sys.executable, str(ROOT / "launcher.py"), "--stop"], capture_output=True, text=True, env=env, timeout=30)
        assert r.returncode == 0 and str(victim.pid) in r.stdout
        assert victim.wait(timeout=10) is not None
    finally:
        if victim.poll() is None:
            victim.kill()
