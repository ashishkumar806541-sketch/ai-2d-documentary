---
description: Naya SecretDoc 33 video shuru karo — topic aur minutes do, Claude research + script + scenes banayega
argument-hint: <topic> <minutes> [business|scam|operation]
---

Amelia ne naya video manga hai: $ARGUMENTS

Repo ke `CLAUDE.md` ka Phase 1 follow karo:

1. Arguments se topic, minutes aur category nikalo. Minutes na diye hon to
   8 minute default rakho aur batao. Category na di ho to topic se decide karo.
2. `python scripts/init_project.py` se project banao.
3. Web research karke `research.md` bharo — har number ke saath source link,
   jo confirm na ho wahan "confirm nahi hua".
4. `script.md` likho (target_words ke ±10%, pehle 30 second me hook,
   illusion → math/steps → reveal → next file tease, numbers shabdon me,
   ElevenLabs chunks ke saath).
5. `scenes.json` banao (`docs/SCENE_TYPES.md` ke hisaab se, visual variety,
   har scene me image_prompt + motion_prompt bhi).
6. `python scripts/validate_project.py <slug> --stage script` chalao aur fix karo.
7. Amelia ko 3 title options, hook line, script summary, scene count aur
   estimated duration dikha kar **script approval maango. Yahi ruko.**
