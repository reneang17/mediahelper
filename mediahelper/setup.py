"""First-run setup: venv creation, dependency installation, system checks."""

import shutil
import subprocess
import sys
import venv
from pathlib import Path

from .config import VENV_DIR, MEDIAHELPER_DIR


REQUIRED_PIP_PACKAGES = ["yt-dlp", "ollama"]


def log(msg: str) -> None:
    print(f"[mediahelper] {msg}")


def get_venv_python() -> Path:
    """Return path to the Python binary inside the venv."""
    return VENV_DIR / "bin" / "python"


def get_venv_pip() -> Path:
    """Return path to pip inside the venv."""
    return VENV_DIR / "bin" / "pip"


def venv_exists() -> bool:
    """Check if the venv exists and has a working Python."""
    return get_venv_python().exists()


def create_venv() -> None:
    """Create the virtual environment."""
    log("First time setup \u2014 creating virtual environment...")
    MEDIAHELPER_DIR.mkdir(parents=True, exist_ok=True)
    venv.create(str(VENV_DIR), with_pip=True)
    log("Virtual environment created.")


def install_packages() -> None:
    """Install required Python packages into the venv."""
    pip = str(get_venv_pip())
    packages_str = ", ".join(REQUIRED_PIP_PACKAGES)
    log(f"Installing {packages_str}...")

    result = subprocess.run(
        [pip, "install", "--upgrade"] + REQUIRED_PIP_PACKAGES,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        log(f"Failed to install packages:\n{result.stderr}")
        sys.exit(1)

    log(f"Installed {packages_str}. Done.")


def upgrade_package(package: str) -> tuple[bool, str]:
    """Upgrade a single package in the venv. Returns (success, output)."""
    pip = str(get_venv_pip())
    result = subprocess.run(
        [pip, "install", "--upgrade", package],
        capture_output=True,
        text=True,
    )
    output = result.stdout + result.stderr
    return result.returncode == 0, output


def check_system_dependency(name: str) -> str | None:
    """Check if a system binary is available. Returns its path or None."""
    return shutil.which(name)


def check_system_dependencies() -> bool:
    """Check that ffmpeg and ollama are installed. Returns True if all OK."""
    all_ok = True

    ffmpeg_path = check_system_dependency("ffmpeg")
    if ffmpeg_path:
        log(f"Checking ffmpeg... \u2713 found at {ffmpeg_path}")
    else:
        log("Checking ffmpeg... \u2717 not found")
        log("  Install with: brew install ffmpeg")
        all_ok = False

    ollama_path = check_system_dependency("ollama")
    if ollama_path:
        log(f"Checking Ollama... \u2713 found at {ollama_path}")
    else:
        log("Checking Ollama... \u2717 not found")
        log("  Install with: brew install ollama")
        all_ok = False

    return all_ok


def check_ollama_running() -> bool:
    """Check if the Ollama server is responding."""
    try:
        import urllib.request
        req = urllib.request.Request("http://localhost:11434/api/tags")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


def check_ollama_model(model: str) -> bool:
    """Check if a specific model is available locally in Ollama."""
    try:
        import json
        import urllib.request
        req = urllib.request.Request("http://localhost:11434/api/tags")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            models = [m["name"] for m in data.get("models", [])]
            # Check both exact match and match without :latest tag
            return any(
                model == m or model == m.split(":")[0]
                for m in models
            )
    except Exception:
        return False


def pull_ollama_model(model: str) -> bool:
    """Pull an Ollama model. Returns True on success."""
    log(f'Checking model... \u2717 "{model}" not found. Pulling now...')
    result = subprocess.run(
        ["ollama", "pull", model],
        capture_output=False,  # Let output stream to terminal
    )
    if result.returncode == 0:
        log(f'Model "{model}" pulled successfully.')
        return True
    else:
        log(f'Failed to pull model "{model}".')
        return False


def ensure_setup(config: dict) -> bool:
    """Run all setup checks. Returns True if everything is ready."""
    # 1. System dependencies
    if not check_system_dependencies():
        log("Please install missing system dependencies and try again.")
        return False

    # 2. Venv
    if not venv_exists():
        create_venv()
        install_packages()
    else:
        # Ensure packages are importable by adding venv site-packages to path
        pass

    # 3. Add venv site-packages to sys.path so we can import ollama etc.
    _add_venv_to_path()

    # 4. Ollama running
    if not check_ollama_running():
        log("Checking Ollama... \u2717 server not running")
        log("  Start it with: ollama serve")
        return False
    else:
        log("Checking Ollama... \u2713 running")

    # 5. Model available
    model = config["model"]
    if not check_ollama_model(model):
        if not pull_ollama_model(model):
            return False
    else:
        log(f'Checking model... \u2713 "{model}" available')

    return True


def _add_venv_to_path() -> None:
    """Add the venv's site-packages to sys.path for imports."""
    import glob

    pattern = str(VENV_DIR / "lib" / "python*" / "site-packages")
    matches = glob.glob(pattern)
    for sp in matches:
        if sp not in sys.path:
            sys.path.insert(0, sp)
