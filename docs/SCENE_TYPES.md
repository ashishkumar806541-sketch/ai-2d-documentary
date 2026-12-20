# Scene Types — scenes.json guide

Har scene: `id`, `type`, `narration` (script ki exact line), `headline`
(2-6 words, Roman Hinglish/English), `subtext` (optional ek line),
`data` (type ke hisaab se), optional `asset`, `image_prompt`, `motion_prompt`.

Scene narration 15-45 words rakho. Poori script scenes me cover honi chahiye.

## title — video ki shuruaat
```json
{"type": "title", "headline": "Nokia Kyun Haara?", "subtext": "40% market se zero tak",
 "data": {"series": "Business Files", "stamp": "FILE 33"}}
```

## hook — bada ulta sach / statement
```json
{"type": "hook", "headline": "Hazard Light Jalana Galat Hai", "subtext": "Fog me yehi sabse badi galti hai",
 "data": {"icon": "warning", "big_text": "GALAT!", "alert": true}}
```
Icons: `file`, `phone`, `warning`, `shield`, `money`, `chart`.
`"character": true` doge to faceless 2D character silhouette aayega.

## counter — number badhta/ghatta hai
```json
{"type": "counter", "headline": "Market Share", "data": {"from": 40, "to": 3, "suffix": "%", "label": "2007 se 2013 tak"}}
```
Rupee ke liye `"format": "inr"` (₹1.20 Cr / ₹50 Lakh style me dikhega).

## ledger — paisa ek-ek karke minus (Paisa Decode style)
```json
{"type": "ledger", "headline": "Profit Kahan Gaya?",
 "data": {"start_total": 120000, "total_label": "Bacha kitna?",
  "rows": [{"label": "Mahine ki kamai", "value": 0},
           {"label": "Rent", "value": -45000},
           {"label": "Staff salary", "value": -30000},
           {"label": "Bijli + maintenance", "value": -18000}]}}
```
`start_total` se shuru hokar har row judti/ghatti hai, total neeche bada dikhta hai.

## chart — bars ya line
```json
{"type": "chart", "headline": "Sales Girti Gayi",
 "data": {"suffix": " Cr", "bars": [{"label": "2007", "value": 51}, {"label": "2010", "value": 42}, {"label": "2013", "value": 12, "alert": true}]}}
```
Line ke liye `"style": "line"` aur `points` use karo.

## timeline — saal-dar-saal
```json
{"type": "timeline", "headline": "Girne Ki Kahani",
 "data": {"events": [{"year": "2007", "label": "iPhone aaya"}, {"year": "2011", "label": "Windows phone deal"}, {"year": "2013", "label": "Microsoft ko becha"}]}}
```

## document — secret file card + stamp
```json
{"type": "document", "headline": "Andar Ki Report",
 "data": {"doc_title": "INTERNAL MEMO", "stamp": "LEAKED",
  "lines": ["Platform jal raha hai", "CEO ne khud likha tha", "Saal: 2011"]}}
```

## comparison — A vs B
```json
{"type": "comparison", "headline": "Nokia vs Apple",
 "data": {"left": {"title": "NOKIA", "lines": ["Keypad par bharosa", "100 models"]},
          "right": {"title": "APPLE", "lines": ["Ek touchscreen", "App Store"]}}}
```

## route — map par raasta (Operation Files)
```json
{"type": "route", "headline": "30 Second Ka Raasta",
 "data": {"from_label": "LAUNCH", "to_label": "TARGET", "big_text": "30 SECOND"}}
```

## quote — bada bayan
```json
{"type": "quote", "data": {"quote": "Humne kuch galat nahi kiya, phir bhi haar gaye.", "by": "Nokia CEO (reported)"}}
```
Quote asli ho to source research.md me ho; paraphrase hai to "reported" likho.

## checklist — points ek-ek tick
```json
{"type": "checklist", "headline": "Bachne Ke 3 Raaste",
 "data": {"items": ["Android apna lete", "Touchscreen jaldi laate", "App store banate"]}}
```

## outro — next file + subscribe
```json
{"type": "outro", "headline": "Agli File: Digital Arrest", "subtext": "Police call aaya, paisa gaya kaise?",
 "data": {"cta": "SUBSCRIBE KARO"}}
```

## image / clip — apna visual
`input/images/scene-03.png` ya `input/clips/scene-03.mp4` rakho to renderer
khud use kar lega (clip loop/trim hoga, image par slow zoom, headline upar).
Ya scene me `"asset": "input/clips/scene-03.mp4"` likh do.
Google Flow clips ke liye har scene me `image_prompt` + `motion_prompt`
ready rakho: character description word-for-word same, 16:9 ya 9:16,
Veo clip 10 second, subtle realistic movement.
