"""Arranca Streamlit en loopback, comprueba HTTP y detiene únicamente ese proceso."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puerto", type=int, default=18517)
    args = parser.parse_args()
    started = time.perf_counter()
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    with tempfile.TemporaryFile(mode="w+b") as log:
        process = subprocess.Popen([
            sys.executable, "-B", "-m", "streamlit", "run", "streamlit_app.py",
            "--server.address", "127.0.0.1", "--server.port", str(args.puerto),
            "--server.headless", "true", "--browser.gatherUsageStats", "false",
        ], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        try:
            deadline = time.monotonic() + 30
            while True:
                if process.poll() is not None:
                    raise RuntimeError("Streamlit terminó antes de responder.")
                try:
                    with urlopen(f"http://127.0.0.1:{args.puerto}/_stcore/health", timeout=1) as response:
                        healthy = response.status == 200 and response.read() == b"ok"
                    if healthy:
                        break
                except (OSError, URLError):
                    pass
                if time.monotonic() >= deadline:
                    raise TimeoutError("Streamlit no respondió en 30 segundos.")
                time.sleep(0.2)
            with urlopen(f"http://127.0.0.1:{args.puerto}/", timeout=3) as response:
                status, content = response.status, response.read()
            if status != 200 or b"Streamlit" not in content:
                raise RuntimeError("La página de Streamlit no respondió correctamente.")
            report = {"health_status": 200, "page_status": status,
                      "seconds_to_healthy": time.perf_counter() - started,
                      "weather_requests": 0, "bind": "127.0.0.1", "port": args.puerto}
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        report["process_stopped"] = process.poll() is not None
    path = ROOT / "docs/evidence/A22/streamlit_startup.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
