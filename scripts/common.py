"""Shared helpers for SecretDoc 33 Video Factory."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")[:60] or "untitled-video"


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def project_dir(slug_or_path: str) -> Path:
    p = Path(slug_or_path)
    if p.exists():
        return p.resolve()
    candidate = PROJECTS / slug_or_path
    if candidate.exists():
        return candidate
    # allow passing just a partial slug
    matches = [d for d in PROJECTS.glob(f"*{slug_or_path}*") if d.is_dir()] if PROJECTS.exists() else []
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"Project not found: {slug_or_path}\nLooked in: {candidate}")


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(
            f"ERROR: '{name}' not found on PATH.\n"
            "Windows:  winget install Gyan.FFmpeg\n"
            "macOS:    brew install ffmpeg\n"
            "Linux:    sudo apt install ffmpeg\n"
            "Then close and reopen the terminal."
        )
    return path


def run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd))
    result = subprocess.run(cmd, **kwargs)
    if result.returncode != 0:
        raise SystemExit(f"Command failed ({result.returncode}): {' '.join(str(c) for c in cmd)}")
    return result


def probe_duration(path: Path) -> float:
    ffprobe = require_tool("ffprobe")
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    )
    return float(out.strip())


def probe_streams(path: Path) -> dict:
    ffprobe = require_tool("ffprobe")
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        text=True,
    )
    return json.loads(out)


def find_voice(project: Path) -> Path:
    for name in ("voice.mp3", "voice.wav", "voice.m4a", "voice.ogg", "voice.flac"):
        candidate = project / "input" / name
        if candidate.exists():
            return candidate
    input_dir = project / "input"
    if input_dir.exists():
        audio = [p for p in sorted(input_dir.iterdir())
                 if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
                 and p.stem.lower() != "music"]
        if len(audio) == 1:
            return audio[0]
        if len(audio) > 1:
            names = ", ".join(p.name for p in audio)
            raise SystemExit(f"Multiple audio files in input/ ({names}). Rename the voiceover to voice.mp3")
    raise SystemExit(
        f"Voiceover not found. Put your audio file here:\n  {project / 'input' / 'voice.mp3'}"
    )


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


def srt_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds - int(seconds)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ease_out(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def clamp01(t: float) -> float:
    return min(1.0, max(0.0, t))
