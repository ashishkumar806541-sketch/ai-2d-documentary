"""QA check for the rendered video + contact sheet of sample frames.

Usage:
    python scripts/qa_video.py <project-slug>
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from common import load_json, probe_duration, probe_streams, project_dir, require_tool


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--file", default="output/final.mp4")
    args = parser.parse_args()

    project = project_dir(args.project)
    video = project / args.file
    if not video.exists():
        raise SystemExit(f"Video not found: {video}")

    meta = load_json(project / "project.json")
    info = probe_streams(video)
    streams = info.get("streams", [])
    vstreams = [s for s in streams if s.get("codec_type") == "video"]
    astreams = [s for s in streams if s.get("codec_type") == "audio"]
    duration = probe_duration(video)
    problems = []

    print(f"File: {video}  ({video.stat().st_size/1e6:.1f} MB)")
    print(f"Duration: {duration:.1f}s ({duration/60:.1f} min) | target {meta.get('target_minutes')} min")
    if vstreams:
        v = vstreams[0]
        print(f"Video: {v.get('width')}x{v.get('height')} {v.get('codec_name')}")
        if "preview" not in video.name and (v.get("width"), v.get("height")) != (meta.get("width"), meta.get("height")):
            problems.append(f"Resolution {v.get('width')}x{v.get('height')} != project {meta.get('width')}x{meta.get('height')} (preview render?)")
    else:
        problems.append("No video stream!")
    if astreams:
        print(f"Audio: {astreams[0].get('codec_name')} {astreams[0].get('sample_rate')} Hz")
    else:
        problems.append("No audio stream! Voiceover missing.")

    timing_path = project / "work" / "timing.json"
    if timing_path.exists():
        timing = load_json(timing_path)
        diff = abs(duration - float(timing["total_duration"]))
        print(f"Timing plan: {timing['total_duration']:.1f}s | difference {diff:.2f}s | method {timing['method']}")
        if diff > 1.0:
            problems.append("Rendered duration differs from timing plan by >1s.")

    # loudness snapshot
    ffmpeg = require_tool("ffmpeg")
    result = subprocess.run(
        [ffmpeg, "-i", str(video), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True)
    for line in result.stderr.splitlines():
        if "mean_volume" in line or "max_volume" in line:
            print(line.strip().split("] ")[-1])

    # contact sheet: 6 frames across the video
    sheet = project / "output" / "qa-contact-sheet.jpg"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(video),
         "-vf", f"fps=6/{max(duration,1):.2f},scale=480:-1,tile=3x2", "-frames:v", "1", str(sheet)],
        check=False)
    if sheet.exists():
        print(f"Contact sheet: {sheet}  (frames dekh kar check karo: text kata to nahi, subtitle sahi jagah par hai)")

    if problems:
        for problem in problems:
            print(f"PROBLEM: {problem}")
        sys.exit(1)
    print("QA OK")


if __name__ == "__main__":
    main()
