# Troubleshooting

## "ffmpeg not found"
- Windows: PowerShell me `winget install Gyan.FFmpeg`, phir terminal band karke dobara kholo.
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`
Check: `ffmpeg -version`

## "python not found" (Windows)
`winget install Python.Python.3.12`, terminal restart, phir `python --version`.
Kuch systems par command `py` hoti hai — `py scripts/render_video.py <slug>` bhi chalega.

## Pillow missing
`pip install -r requirements.txt`

## Voice sync thoda aage-peeche hai
Default proportional timing hai: voice script ko jaisa likha hai waisa padhe to
sync achha rehta hai. Exact word sync ke liye:
`pip install -r requirements-whisper.txt`
(phir `align_voice.py` khud transcribe karke align karega; pehli baar model download hoga).
Voice me script se zyada lines hon ya order badla ho to sync bigdega — script
aur voice ek jaise rakho.

## Subtitle burn nahi hue
Kuch ffmpeg builds me libass nahi hota. Renderer khud bina burn kiye render
kar dega aur `output/subtitles.srt` saved rahegi — YouTube par caption file
ke roop me upload kar sakte ho. Burn chahiye to full ffmpeg build install karo
(Windows par Gyan.FFmpeg full build).

## Render slow hai
- Pehle `--preview` se 720p me check karo, final baad me.
- Segments cache hote hain: sirf badla hua scene dobara banta hai.
  Sab dobara banana ho to `--force`.
- 8-10 minute ki 1080p video aam laptop par kuch minute leti hai.

## Scene ka text kat raha hai
Headline 2-6 words rakho, subtext ek chhoti line. `validate_project.py`
warnings deta hai — unhe ignore mat karo. QA contact sheet
(`output/qa-contact-sheet.jpg`) dekh kar confirm karo.

## Flow clip use nahi ho raha
File ka naam exact rakho: `input/clips/scene-01.mp4`, `scene-02.mp4`...
(scene number scenes.json ke order se). Ya scene me `"asset"` path likho.

## Music bahut tez / dheere hai
Music default 7% volume par mix hota hai. Apni file ka volume pehle se
normal rakho; voice hamesha loudnorm se -16 LUFS par aati hai.
