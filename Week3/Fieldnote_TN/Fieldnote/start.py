"""One-command development launcher for Windows and Linux."""

import subprocess, sys, time, os
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

os.chdir(Path(__file__).resolve().parent)
api = subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app", "--port", "8000"])
try:
    opener = build_opener(ProxyHandler({}))
    for _ in range(600):
        if api.poll() is not None:
            raise SystemExit("Backend stopped. Check port 8000 and the messages above.")
        try:
            with opener.open("http://127.0.0.1:8000/health", timeout=1):
                break
        except OSError:
            time.sleep(1)
    else:
        raise SystemExit("Backend start timed out.")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address=127.0.0.1",
            "--server.port=8501",
        ]
    )
except KeyboardInterrupt:
    pass
finally:
    api.terminate()
    api.wait()
