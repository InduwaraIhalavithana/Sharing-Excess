"""setup.bat writes the admin password into .env exactly as typed. Needs PowerShell (present on the CI runner and
on Windows; skipped where there is none). Run it alone on Windows with:
uvx pytest --noconftest -o addopts="" tests/unit/test_setup_admin.py
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "set-admin.ps1"
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")
pytestmark = pytest.mark.skipif(POWERSHELL is None, reason="PowerShell is not installed")

TEMPLATE = "SECRET_KEY=abc\nADMIN_EMAIL=\nADMIN_PASSWORD=\nSITE_URL=http://localhost:8200\n"  # allow-secret


def run(env_file: Path, password: str) -> subprocess.CompletedProcess:
    env = os.environ | {"SETUP_ADMIN_EMAIL": "admin@example.test", "SETUP_ADMIN_PASSWORD": password}
    command = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT)]
    command += ["-EnvFile", str(env_file), "-FromEnvironment"]
    return subprocess.run(command, env=env, capture_output=True, check=False)  # noqa: S603


# Made-up values with the characters that used to be changed on the way into the file.
@pytest.mark.parametrize(
    "password",
    [
        "made$$up-value-1",
        "made$&up-value-2",
        "made$name-up-value",
        "made up #value-4",
        '"made-up-value-5',
        "madé-üp-ආහාර-6",
    ],
)
def test_the_password_is_written_exactly_as_typed(tmp_path, password):
    env_file = tmp_path / ".env"
    env_file.write_text(TEMPLATE, encoding="utf-8")
    assert run(env_file, password).returncode == 0
    written = env_file.read_bytes()
    assert not written.startswith(b"\xef\xbb\xbf")
    lines = written.decode("utf-8").splitlines()
    assert f"ADMIN_PASSWORD='{password}'" in lines and "ADMIN_EMAIL='admin@example.test'" in lines  # allow-secret
    assert lines[0] == "SECRET_KEY=abc" and lines[-1] == "SITE_URL=http://localhost:8200"


@pytest.mark.parametrize("password", ["made-up'value-1", "made-up-value-2\\", "short"])
def test_a_password_compose_would_misread_is_refused(tmp_path, password):
    env_file = tmp_path / ".env"
    env_file.write_text(TEMPLATE, encoding="utf-8")
    assert run(env_file, password).returncode != 0
    assert env_file.read_text(encoding="utf-8") == TEMPLATE
