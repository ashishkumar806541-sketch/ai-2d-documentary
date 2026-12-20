---
name: secretdoc33-video
description: Make a SecretDoc 33 faceless documentary video end to end. Use when Amelia gives a topic and duration, asks for research/script/scenes, gives a voiceover audio file, or asks to render/finish a video. Covers Business Files, Scam Files and Operation Files in Roman Hinglish.
---

# SecretDoc 33 Video

Repo root ke `CLAUDE.md` ko pehle padho — wahi poora workflow aur niyam hain.
Ye skill usi ka short entry point hai.

## Do commands, ek flow

1. **Topic + minutes mile** → `/new-video <topic> <minutes>`
   Research (sources ke saath) → script (~135 words/minute) → scenes.json →
   validate → Amelia se script approval. Approval se pehle aage mat badho.
2. **Voiceover mile** (`projects/<slug>/input/voice.mp3`) → `/render-video <slug>`
   Align → render → QA → thumbnail → upload pack → final.mp4 do.

## Non-negotiables

- Roman Hinglish ya English; Devanagari kabhi nahi.
- Bina source ke number nahi; confirm na ho to "confirm nahi hua".
- Script approval gate; publish kabhi khud nahi.
- Sizes sirf 16:9 / 9:16.
- Scene types ke liye `docs/SCENE_TYPES.md`.
- Render fail ho to `docs/TROUBLESHOOTING.md`.
