"""Align scenes + subtitles to the voiceover audio.

Two modes:
1. If faster-whisper is installed, transcribe the voice and align scene
   boundaries to real spoken words (best sync).
2. Otherwise, distribute the audio duration across scenes in proportion to
   narration length (good sync when the voice reads the script as written).

Outputs: work/timing.json, output/subtitles.srt

Usage:
    python scripts/align_voice.py <project-slug>
    python scripts/align_voice.py <project-slug> --no-whisper
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from common import find_voice, load_json, probe_duration, project_dir, save_json, srt_time, word_count

HEAD_PAD = 0.4   # seconds of title card before voice starts
TAIL_PAD = 1.2   # outro hold after voice ends


def normalise(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def whisper_words(voice: Path):
    """Return [(word, start, end), ...] or None if whisper is unavailable."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    print("faster-whisper found: transcribing voice for exact sync (first run downloads a model)...")
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(voice), word_timestamps=True, vad_filter=True)
    words = []
    for segment in segments:
        for w in segment.words or []:
            words.append((w.word.strip(), float(w.start), float(w.end)))
    return words or None


def align_with_whisper(scenes, spoken, voice_duration):
    """Walk spoken words and script words together to find scene boundaries."""
    script_words = []
    scene_of_word = []
    for idx, scene in enumerate(scenes):
        for token in scene.get("narration", "").split():
            script_words.append(normalise(token))
            scene_of_word.append(idx)

    boundaries = [0.0] * len(scenes)
    si = 0  # script index
    matched_scenes = set()
    for word, start, _end in spoken:
        if si >= len(script_words):
            break
        spoken_norm = normalise(word)
        # look ahead a few script words for a match (handles small edits)
        for look in range(0, 6):
            if si + look < len(script_words) and script_words[si + look] == spoken_norm and spoken_norm:
                scene_idx = scene_of_word[si + look]
                if scene_idx not in matched_scenes:
                    boundaries[scene_idx] = start
                    matched_scenes.add(scene_idx)
                si = si + look + 1
                break

    # Fill unmatched scenes by interpolation, enforce monotonicity.
    last = 0.0
    for i in range(len(scenes)):
        if i not in matched_scenes or boundaries[i] < last:
            boundaries[i] = last
        last = boundaries[i]
    if len(matched_scenes) < max(2, len(scenes) // 3):
        print("Whisper alignment matched too few scenes; falling back to proportional timing.")
        return None
    print(f"Whisper alignment: {len(matched_scenes)}/{len(scenes)} scene boundaries matched to speech.")
    return boundaries


def proportional_boundaries(scenes, voice_duration):
    weights = [max(1, len(s.get("narration", ""))) for s in scenes]
    total = sum(weights)
    boundaries = []
    acc = 0.0
    for w in weights:
        boundaries.append(acc / total * voice_duration)
        acc += w
    return boundaries


def subtitle_chunks(scenes, timings):
    """Split each scene narration into <=7-word chunks timed inside the scene."""
    chunks = []
    for scene, timing in zip(scenes, timings):
        words = scene.get("narration", "").split()
        if not words:
            continue
        groups = [words[i:i + 7] for i in range(0, len(words), 7)]
        start, end = timing["start"], timing["end"]
        if timing is timings[0]:
            start = max(start, HEAD_PAD)
        weights = [sum(len(w) for w in g) for g in groups]
        total = sum(weights) or 1
        cursor = start
        for group, weight in zip(groups, weights):
            span = (end - start) * weight / total
            chunks.append((cursor, cursor + span, " ".join(group)))
            cursor += span
    return chunks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--no-whisper", action="store_true")
    args = parser.parse_args()

    project = project_dir(args.project)
    scenes = load_json(project / "scenes.json").get("scenes", [])
    if not scenes:
        raise SystemExit("scenes.json has no scenes.")
    voice = find_voice(project)
    voice_duration = probe_duration(voice)
    print(f"Voice: {voice.name} | {voice_duration:.1f}s | {len(scenes)} scenes")

    boundaries = None
    method = "proportional"
    if not args.no_whisper:
        spoken = whisper_words(voice)
        if spoken:
            boundaries = align_with_whisper(scenes, spoken, voice_duration)
            if boundaries is not None:
                method = "whisper"
    if boundaries is None:
        boundaries = proportional_boundaries(scenes, voice_duration)
        print("Using proportional timing (install faster-whisper for exact word sync).")

    timings = []
    for i, scene in enumerate(scenes):
        start = 0.0 if i == 0 else boundaries[i] + HEAD_PAD
        end = (boundaries[i + 1] if i + 1 < len(scenes) else voice_duration) + HEAD_PAD
        if i == len(scenes) - 1:
            end += TAIL_PAD
        if end - start < 1.2:  # never flash a scene
            end = start + 1.2
        timings.append({
            "id": scene.get("id", i + 1),
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3),
        })

    total = timings[-1]["end"]
    save_json(project / "work" / "timing.json", {
        "method": method,
        "voice_file": str(voice.relative_to(project)),
        "voice_duration": round(voice_duration, 3),
        "head_pad": HEAD_PAD,
        "tail_pad": TAIL_PAD,
        "total_duration": round(total, 3),
        "scenes": timings,
    })

    chunks = subtitle_chunks(scenes, timings)
    srt = []
    for i, (start, end, text) in enumerate(chunks, 1):
        srt.append(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
    (project / "output").mkdir(exist_ok=True)
    (project / "output" / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")

    words = sum(word_count(s.get("narration", "")) for s in scenes)
    print(f"Timing saved ({method}). Total video ~{total/60:.1f} min, {len(chunks)} subtitle chunks, {words} words.")


if __name__ == "__main__":
    main()
