---
description: Voiceover se final rendered video banao
argument-hint: <project-slug>
---

Amelia render chahti hai: $ARGUMENTS

Repo ke `CLAUDE.md` ka Phase 3 follow karo:

1. Slug na diya ho to `projects/` me sabse recent `awaiting_voice` project lo
   aur confirm karke batao kaunsa liya.
2. `input/voice.mp3` (ya voice.wav) hai ya nahi check karo. Na ho to exact
   path bata kar ruko — guess mat karo.
3. `python scripts/validate_project.py <slug> --stage render`
4. `python scripts/align_voice.py <slug>`
5. `python scripts/render_video.py <slug>`
6. `python scripts/qa_video.py <slug>` — contact sheet dekh kar batao text
   kata to nahi, subtitle sahi hai, duration voice se match hai.
7. Thumbnail banao (2-4 bade words, title se alag) aur `upload-pack.md`
   asli chapter times ke saath bharo.
8. Final jawab me do: `output/final.mp4` ka path, duration, thumbnail,
   subtitles.srt, title recommendation, aur imaandaari se batao koi scene
   kamzor hai to kaunsa aur Flow clip se kaise upgrade hoga.
   Publish mat karo.
