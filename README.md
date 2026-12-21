# AI 2D Documentary Video Factory — Faceless YouTube Channel with Claude Code

Topic batao, minutes batao — Claude research karega, script banayega.
Script approve karke voiceover audio do — final rendered video milega.

Ye repo **Claude Code** ke liye hai (terminal / VS Code / desktop app me
folder kholo). Sirf claude.ai chat skill se video render nahi hota, kyunki
render tumhare computer par ffmpeg se hota hai — isiliye poora system repo
ke roop me hai: Claude ka dimaag (skill + commands) + render engine (scripts).

## Flow

```
Tum:    /new-video Nokia kyun haara? 8
Claude: research (sources ke saath) → script → scenes → approval maangega
Tum:    script approve karo, ElevenLabs se voice banao,
        projects/nokia-kyun-haara/input/voice.mp3 par rakho, bolo "render karo"
Claude: align → render → QA → thumbnail → upload pack
Tum:    output/final.mp4 upload karo
```

## Install (ek baar)

Chahiye: Python 3.10+, ffmpeg, Claude Code.

**Windows (PowerShell):**
```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
git clone https://github.com/ashishkumar806541-sketch/ai-2d-documentary.git
cd ai-2d-documentary
.\install.ps1
claude
```

**macOS / Linux:**
```bash
brew install python ffmpeg   # Linux: sudo apt install python3 python3-pip ffmpeg
git clone https://github.com/ashishkumar806541-sketch/ai-2d-documentary.git
cd ai-2d-documentary
./install.sh
claude
```

Exact word-level voice sync chahiye to optional:
`pip install -r requirements-whisper.txt`
(Bina iske bhi sync hota hai — narration length ke hisaab se.)

## Commands

| Command | Kaam |
|---|---|
| `/new-video <topic> <minutes>` | Research + script + scenes, phir approval |
| `/render-video <slug>` | Voiceover se final.mp4 + thumbnail + upload pack |
| `/video-status` | Saare projects ki status |

Bina slash command ke bhi bol sakte ho: *"Digital arrest scam par 10 minute
ki video banao"* ya *"voice rakh di hai, render karo"* — skill khud trigger hogi.

## Project structure

```
projects/<slug>/
  project.json     topic, minutes, status
  research.md      sources ke saath facts ("confirm nahi hua" alag se)
  script.md        narration + ElevenLabs chunks
  scenes.json      scene-by-scene visual plan
  input/
    voice.mp3      ← tumhari voiceover yahan
    music.mp3      optional background music
    clips/         optional Google Flow clips: scene-01.mp4 ...
    images/        optional scene images: scene-01.png ...
  output/
    final.mp4      ← final rendered video
    thumbnail.jpg
    subtitles.srt
    qa-contact-sheet.jpg
  upload-pack.md   title, description, chapters, pinned comment, tags
```

## Visuals ka sach (imaandaari se)

Default render me **built-in animated motion graphics** aate hain: counter,
ledger, chart, timeline, document stamp, comparison, route map, checklist —
colourful 2D animation scenes me (black-gold sirf logo/banner/thumbnail), har scene me movement, Roman Hinglish
subtitles ke saath. Ye faceless 2D documentary format ke liye bana hai —
Business, Scam aur Operation Files. Mechanism/ledger scenes tabhi aate hain
jab script ki line unhe maange; har scene usi narration line ko dikhata hai
jo boli ja rahi hai.

Character-action wale AniDoc-style scenes chahiye hon to Claude har scene ke
Google Flow prompts ready deta hai. Flow se clip bana kar
`input/clips/scene-XX.mp4` rakh do — renderer usi ko use karega, baaki scenes
built-in animation se bhar jayenge. Dono mix ho sakte hain.

## Niyam jo system follow karta hai

- Roman Hinglish ya English; Devanagari kabhi nahi.
- Bina source ke number nahi; confirm na ho to "confirm nahi hua".
- Script approval ke bina render nahi; publish hamesha tum karogi.
- Sizes sirf 16:9 (long) aur 9:16 (Shorts).
- Teen series: Business Files, Scam Files, Operation Files.

## Demo try karo

```bash
python scripts/init_project.py --topic "Demo video" --minutes 1
# examples/demo-project ke scenes.json/script.md copy karke apni voice rakho, ya:
cp -r examples/demo-project projects/demo
# projects/demo/input/voice.mp3 rakho, phir:
python scripts/render_video.py demo --preview
```

## Docs

- `CLAUDE.md` — Claude ke poore niyam aur workflow
- `docs/SCENE_TYPES.md` — har scene type ka format
- `docs/TROUBLESHOOTING.md` — aam problems aur fix

## Keywords

AI documentary, 2D animation documentary, faceless YouTube channel, Google Flow, Claude Code, ElevenLabs voiceover, Hinglish documentary, animated documentary video maker, YouTube automation.

