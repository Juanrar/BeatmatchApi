import os
import shutil
import subprocess


def find_ffmpeg() -> str:
    return os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or "ffmpeg"


def run_ffmpeg(args: list[str]) -> subprocess.CompletedProcess:
    cmd = [find_ffmpeg()] + args
    try:
        return subprocess.run(cmd, check=True, capture_output=True)
    except FileNotFoundError as e:
        raise RuntimeError(f"ffmpeg not found: {e}")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ffmpeg error: {e.stderr.decode()}")
