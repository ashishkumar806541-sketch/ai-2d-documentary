"""Create a new SecretDoc 33 video project folder.

Usage:
    python scripts/init_project.py --topic "Nokia kyun haara?" --minutes 8
    python scripts/init_project.py --topic "Digital arrest scam" --minutes 10 --category scam
    python scripts/init_project.py --topic "BrahMos" --minutes 1 --format shorts
"""
from __future__ import annotations

import argparse
import shutil
from datetime import date
from pathlib import Path

from common import PROJECTS, ROOT, save_json, slugify

CATEGORIES = {
    "business": "Business Files",
    "scam": "Scam Files",
    "operation": "Operation Files",
    "auto": "Auto (Claude will decide)",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a new video project")
    parser.add_argument("--topic", required=True, help="Video topic/title idea")
    parser.add_argument("--minutes", type=float, default=8, help="Target duration in minutes")
    parser.add_argument("--category", choices=list(CATEGORIES), default="auto")
    parser.add_argument("--format", choices=["long", "shorts"], default="long",
                        help="long = 16:9, shorts = 9:16")
    parser.add_argument("--language", default="hinglish-roman",
                        help="hinglish-roman (default) or english. Never Devanagari on screen.")
    parser.add_argument("--wpm", type=int, default=135,
                        help="Narration words per minute used for script length")
    args = parser.parse_args()

    slug = slugify(args.topic)
    project = PROJECTS / slug
    if project.exists():
        raise SystemExit(f"Project already exists: {project}\nUse a different topic or delete that folder.")

    for sub in ("input/clips", "input/images", "output", "work"):
        (project / sub).mkdir(parents=True)

    target_words = int(args.minutes * args.wpm)
    width, height = (1080, 1920) if args.format == "shorts" else (1920, 1080)

    save_json(project / "project.json", {
        "topic": args.topic,
        "slug": slug,
        "category": args.category,
        "series": CATEGORIES[args.category],
        "target_minutes": args.minutes,
        "target_words": target_words,
        "words_per_minute": args.wpm,
        "language": args.language,
        "format": args.format,
        "width": width,
        "height": height,
        "fps": 24,
        "status": "research_pending",
        "created": date.today().isoformat(),
        "voice_file": "input/voice.mp3",
        "music_file": "input/music.mp3",
        "final_video": "output/final.mp4",
    })

    templates = ROOT / "templates" / "project"
    for name in ("research.md", "script.md", "scenes.json", "upload-pack.md"):
        src = templates / name
        if src.exists():
            shutil.copy(src, project / name)

    (project / "input" / "PUT-VOICE-HERE.txt").write_text(
        "Script approve hone ke baad apni voiceover audio file yahan rakho:\n"
        "  input/voice.mp3   (ya voice.wav)\n\n"
        "Optional:\n"
        "  input/music.mp3          background music (low volume me mix hoga)\n"
        "  input/clips/scene-01.mp4 Google Flow / AI animated clip for scene 1\n"
        "  input/images/scene-01.png scene image (slow zoom ke saath use hogi)\n",
        encoding="utf-8",
    )

    print(f"Project created: {project}")
    print(f"Topic: {args.topic}")
    print(f"Target: {args.minutes} min  |  ~{target_words} narration words  |  {width}x{height}")
    print("Next: Claude research + script banayega (research.md, script.md, scenes.json).")


if __name__ == "__main__":
    main()
