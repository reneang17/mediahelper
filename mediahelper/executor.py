"""Command execution with live output and self-healing."""

import os
import re
import subprocess
import stat
from pathlib import Path

from .setup import log, upgrade_package


# Patterns that suggest yt-dlp needs updating
YTDLP_UPDATE_PATTERNS = [
    r"unable to extract",
    r"unsupported url",
    r"this video is not available",
    r"sign in to confirm",
    r"http error 403",
    r"http error 410",
    r"urlopen error",
    r"no video formats found",
    r"incomplete data",
    r"unable to download webpage",
]


def is_dependency_error(stderr: str) -> str | None:
    """Check if an error looks like a dependency issue.

    Returns the package name to update, or None.
    """
    stderr_lower = stderr.lower()
    for pattern in YTDLP_UPDATE_PATTERNS:
        if re.search(pattern, stderr_lower):
            return "yt-dlp"
    return None


def run_command(command: str, cwd: str | None = None) -> tuple[int, str, str]:
    """Run a shell command with live stdout streaming.

    Returns (return_code, stdout_text, stderr_text).
    """
    if cwd is None:
        cwd = os.getcwd()

    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=cwd,
        text=True,
        bufsize=1,
    )

    stdout_lines = []
    stderr_lines = []

    # Read stdout line by line for live output
    for line in process.stdout:
        print(line, end="")
        stdout_lines.append(line)

    # Read remaining stderr after stdout is done
    stderr_text = process.stderr.read()
    if stderr_text:
        stderr_lines.append(stderr_text)

    process.wait()

    return (
        process.returncode,
        "".join(stdout_lines),
        "".join(stderr_lines),
    )


def execute_with_recovery(
    command: str, config: dict, cwd: str | None = None
) -> tuple[bool, str]:
    """Execute a command with self-healing retry on dependency errors.

    Returns (success, message).
    """
    log("Running command...")
    returncode, stdout, stderr = run_command(command, cwd)

    if returncode == 0:
        return True, stdout

    # Check for dependency errors
    combined_output = stdout + stderr
    package = is_dependency_error(combined_output)

    if package:
        log(f"\u2717 Error: Command failed.")
        log(f"This usually means {package} needs updating. Updating now...")

        success, update_output = upgrade_package(package)
        if not success:
            log(f"Failed to update {package}.")
            return False, combined_output

        # Extract version info from pip output if possible
        log(f"{package} updated. Retrying...")

        # Retry
        returncode2, stdout2, stderr2 = run_command(command, cwd)
        if returncode2 == 0:
            return True, stdout2
        else:
            return False, stdout2 + stderr2
    else:
        return False, combined_output


def save_script(command: str, path: str) -> bool:
    """Save a command as an executable shell script."""
    script_content = f"""#!/bin/bash
{command}
"""
    try:
        filepath = Path(path)
        filepath.write_text(script_content)
        # Make executable
        filepath.chmod(filepath.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return True
    except Exception as e:
        log(f"Failed to save script: {e}")
        return False
