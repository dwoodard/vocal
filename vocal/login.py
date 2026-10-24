import os
import subprocess

APP = "/Applications/Vocal.app"


def _osascript(script: str) -> str:
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def available() -> bool:
    """Login items point at the built app, so it must be installed first."""
    return os.path.isdir(APP)


def enabled() -> bool:
    try:
        return APP in _osascript('tell application "System Events" to get the path of every login item')
    except (RuntimeError, subprocess.TimeoutExpired):
        return False


def set_enabled(on: bool) -> bool:
    """Add or remove Vocal.app as a login item. Returns False if macOS refused."""
    try:
        if on and not enabled():
            _osascript(
                'tell application "System Events" to make login item at end '
                f'with properties {{path:"{APP}", hidden:true}}'
            )
        elif not on:
            _osascript('tell application "System Events" to delete (every login item whose path is "' + APP + '")')
    except (RuntimeError, subprocess.TimeoutExpired):
        return False
    return enabled() == on
