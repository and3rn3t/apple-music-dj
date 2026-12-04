"""A token with quotes/newlines must never reach the curl config file."""
import os
import subprocess
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def run_api(dev: str) -> subprocess.CompletedProcess:
    env = {"PATH": os.environ["PATH"], "APPLE_MUSIC_DEV_TOKEN": dev, "APPLE_MUSIC_USER_TOKEN": "ok.token_1",
           "HOME": "/nonexistent"}
    return subprocess.run(["bash", str(SCRIPTS / "apple_music_api.sh"), "genres", "us"], env=env,
                          capture_output=True, text=True, timeout=30)


def test_injection_shaped_token_is_refused():
    r = run_api('abc"\n-o /tmp/x\n-H "X: y')
    assert r.returncode == 1 and "refusing to use it" in r.stderr
