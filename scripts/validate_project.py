"""Validate a project before voiceover / before render.

Usage:
    python scripts/validate_project.py <project-slug>
    python scripts/validate_project.py <project-slug> --stage script
    python scripts/validate_project.py <project-slug> --stage render
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from common import load_json, project_dir, word_count

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
KNOWN_TYPES = {
    "title", "hook", "counter", "ledger", "chart", "timeline", "document",
    "comparison", "route", "quote", "checklist", "outro", "image", "clip",
}


def narration_from_script(project: Path) -> str:
    script = project / "script.md"
    if not script.exists():
        return ""
    text = script.read_text(encoding="utf-8")
    # Narration lives between the markers if present, else whole file minus headings.
    match = re.search(r"<!-- NARRATION START -->(.*?)<!-- NARRATION END -->", text, re.S)
    if match:
        return match.group(1).strip()
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    return "\n".join(lines).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--stage", choices=["script", "render"], default="script")
    args = parser.parse_args()

    project = project_dir(args.project)
    meta = load_json(project / "project.json")
    errors: list[str] = []
    warnings: list[str] = []

    # --- research ---
    research = project / "research.md"
    if not research.exists() or len(research.read_text(encoding="utf-8").strip()) < 300:
        errors.append("research.md missing or too thin. Research first, script second.")
    elif "http" not in research.read_text(encoding="utf-8"):
        warnings.append("research.md has no source links. Add real source URLs.")

    # --- script ---
    narration = narration_from_script(project)
    words = word_count(narration)
    target = meta.get("target_words", 0)
    if words == 0:
        errors.append("script.md narration is empty.")
    elif target:
        ratio = words / target
        est_minutes = words / meta.get("words_per_minute", 135)
        print(f"Script: {words} words | target ~{target} | estimated {est_minutes:.1f} min")
        if ratio < 0.8:
            warnings.append(f"Script is short ({ratio:.0%} of target). Video will run under {meta['target_minutes']} min.")
        if ratio > 1.2:
            warnings.append(f"Script is long ({ratio:.0%} of target). Trim or accept a longer video.")
    if DEVANAGARI.search(narration):
        errors.append("Devanagari found in narration. Use Roman Hinglish or English only.")

    # --- scenes ---
    scenes_path = project / "scenes.json"
    if not scenes_path.exists():
        errors.append("scenes.json missing.")
        scenes = []
    else:
        try:
            scenes = load_json(scenes_path).get("scenes", [])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"scenes.json is not valid JSON: {exc}")
            scenes = []

    if scenes:
        scene_words = sum(word_count(s.get("narration", "")) for s in scenes)
        print(f"Scenes: {len(scenes)} | scene narration {scene_words} words")
        if words and abs(scene_words - words) / max(words, 1) > 0.15:
            warnings.append(
                f"Scene narration ({scene_words} words) differs from script ({words} words) by >15%. "
                "Timing sync may drift. Make scenes cover the full script."
            )
        for i, scene in enumerate(scenes, 1):
            sid = scene.get("id", i)
            stype = scene.get("type", "")
            if stype not in KNOWN_TYPES:
                errors.append(f"Scene {sid}: unknown type '{stype}'. Known: {sorted(KNOWN_TYPES)}")
            if not scene.get("narration", "").strip():
                errors.append(f"Scene {sid}: narration empty.")
            if word_count(scene.get("narration", "")) > 55:
                warnings.append(f"Scene {sid}: narration >55 words (~25s+). Split it for better pacing.")
            headline = scene.get("headline", "")
            if word_count(headline) > 8:
                warnings.append(f"Scene {sid}: headline is long ({word_count(headline)} words). Keep 2-6 words.")
            if DEVANAGARI.search(headline + scene.get("subtext", "")):
                errors.append(f"Scene {sid}: Devanagari in on-screen text. Roman Hinglish/English only.")
            asset = scene.get("asset")
            if asset and not (project / asset).exists():
                warnings.append(f"Scene {sid}: asset not found ({asset}); built-in animation will be used.")

    # --- render stage ---
    if args.stage == "render":
        from common import find_voice, probe_duration
        voice = find_voice(project)
        duration = probe_duration(voice)
        est = words / meta.get("words_per_minute", 135) * 60 if words else 0
        print(f"Voice: {voice.name} | {duration:.1f}s ({duration/60:.1f} min)")
        if est and abs(duration - est) / est > 0.35:
            warnings.append(
                f"Voice duration ({duration/60:.1f} min) differs a lot from script estimate "
                f"({est/60:.1f} min). Check the voice file matches this script."
            )

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"\nFAILED with {len(errors)} error(s). Fix them before continuing.")
        sys.exit(1)
    print("\nOK: project is valid" + (f" ({len(warnings)} warning(s))" if warnings else ""))


if __name__ == "__main__":
    main()
