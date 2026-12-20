"""Make a 1280x720 SecretDoc 33 thumbnail (black-gold, 2-4 big words).

Usage:
    python scripts/make_thumbnail.py <project-slug> --text "40% TO ZERO?" --sub "NOKIA"
    python scripts/make_thumbnail.py <project-slug> --text "OTP BINA CHORI?" --alert
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from common import project_dir
from render_video import BG, CREAM, GOLD, RED, draw_centered, draw_icon, font, wrap


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--text", required=True, help="2-4 big words, Roman Hinglish or English")
    parser.add_argument("--sub", default="", help="small line under the big text")
    parser.add_argument("--icon", default="file",
                        choices=["file", "phone", "warning", "shield", "money", "chart"])
    parser.add_argument("--alert", action="store_true", help="red accent instead of gold")
    args = parser.parse_args()

    project = project_dir(args.project)
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    accent = RED if args.alert else GOLD

    # gold frame + tab
    draw.rectangle([18, 18, width - 18, height - 18], outline=accent, width=6)
    draw.rounded_rectangle([48, 44, 430, 116], radius=16, fill=(18, 17, 24), outline=GOLD, width=3)
    draw.text((76, 62), "SECRET DOC 33", font=font(40), fill=GOLD)

    draw_icon(draw, args.icon, width - 250, 330, 1.7, color=accent)

    size = 150
    while size > 60 and len(wrap(draw, args.text.upper(), font(size), 760)) > 3:
        size -= 10
    y = draw_centered(draw, args.text.upper(), 450, 220, font(size), CREAM, 760)
    draw.rectangle([450 - 90, y + 24, 450 + 90, y + 34], fill=accent)
    if args.sub:
        draw_centered(draw, args.sub.upper(), 450, y + 64, font(52), accent, 760)

    out = project / "output" / "thumbnail.jpg"
    out.parent.mkdir(exist_ok=True)
    img.save(out, quality=92)
    print(f"Thumbnail saved: {out} (1280x720)")
    print("Mobile par chhota karke dekho: 2 second me padh sakte ho to sahi hai.")


if __name__ == "__main__":
    main()
