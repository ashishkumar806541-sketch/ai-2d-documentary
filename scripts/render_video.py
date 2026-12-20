"""Render the final SecretDoc 33 video from scenes.json + voiceover.

Visual priority per scene:
1. input/clips/scene-XX.mp4   (Google Flow / AI animated clip, if present)
2. input/images/scene-XX.png  (scene image with slow zoom, if present)
3. Built-in animated motion-graphics template (always available)

Usage:
    python scripts/render_video.py <project-slug>
    python scripts/render_video.py <project-slug> --preview   (720p, faster)
    python scripts/render_video.py <project-slug> --no-subtitles
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import (clamp01, ease_out, find_voice, load_json, probe_duration,
                    project_dir, require_tool, run)

BG = (11, 11, 16)
BG2 = (22, 20, 30)
GOLD = (212, 175, 55)
CREAM = (245, 239, 224)
MUTED = (168, 162, 150)
RED = (230, 57, 70)
GREEN = (46, 204, 143)
TEAL = (64, 196, 208)
CARD = (28, 27, 38)
LINE = (70, 66, 84)

FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
]
_font_cache: dict = {}


def font(size: int, bold: bool = True):
    key = (size, bold)
    if key not in _font_cache:
        for candidate in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES):
            if Path(candidate).exists():
                _font_cache[key] = ImageFont.truetype(candidate, size)
                break
        else:
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * clamp01(t)) for i in range(3))


def format_inr(value: float) -> str:
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1e7:
        return f"{sign}₹{value/1e7:.2f} Cr".rstrip("0").rstrip(".")
    if value >= 1e5:
        return f"{sign}₹{value/1e5:.2f} Lakh".rstrip("0").rstrip(".")
    return f"{sign}₹{value:,.0f}"


def format_number(value: float, data: dict) -> str:
    if data.get("format") == "inr":
        return format_inr(value)
    decimals = int(data.get("decimals", 0))
    text = f"{value:,.{decimals}f}"
    return f"{data.get('prefix', '')}{text}{data.get('suffix', '')}"


def wrap(draw, text, fnt, max_width):
    words = (text or "").split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_centered(draw, text, cx, y, fnt, fill, max_width, line_gap=1.12):
    lines = wrap(draw, text, fnt, max_width)
    line_h = int(fnt.size * line_gap)
    for i, line in enumerate(lines):
        w = draw.textlength(line, font=fnt)
        draw.text((cx - w / 2, y + i * line_h), line, font=fnt, fill=fill)
    return y + len(lines) * line_h


def make_background(width, height, meta, scene_index, scene_count):
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=lerp_color(BG, BG2, t))
    step = max(48, width // 24)
    for x in range(step, width, step):
        for y in range(step, height, step):
            draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(38, 36, 50))
    s = height / 1080
    margin = int(64 * s) if width > height else int(48 * s)
    # header tab
    draw.rounded_rectangle([margin, int(34 * s), margin + int(430 * s), int(92 * s)],
                           radius=int(14 * s), fill=(18, 17, 24), outline=GOLD, width=max(2, int(2 * s)))
    draw.text((margin + int(24 * s), int(48 * s)), "SECRET DOC 33",
              font=font(int(34 * s)), fill=GOLD)
    series = (meta.get("series") or "Documentary File").upper()
    fnt = font(int(28 * s))
    draw.text((width - margin - draw.textlength(series, font=fnt), int(50 * s)),
              series, font=fnt, fill=MUTED)
    # progress
    bar_y = height - int(26 * s)
    draw.rectangle([margin, bar_y, width - margin, bar_y + max(3, int(5 * s))], fill=(44, 42, 56))
    if scene_count:
        progress_w = (width - 2 * margin) * (scene_index + 1) / scene_count
        draw.rectangle([margin, bar_y, margin + progress_w, bar_y + max(3, int(5 * s))], fill=GOLD)
    return img


def draw_character(draw, cx, cy, scale, bob=0.0, color=GOLD):
    """Simple faceless 2D character silhouette with a gentle bob."""
    cy = cy + bob
    r = 46 * scale
    draw.ellipse([cx - r, cy - 150 * scale, cx + r, cy - 150 * scale + 2 * r], fill=(38, 36, 50), outline=color, width=max(2, int(3 * scale)))
    draw.rounded_rectangle([cx - 62 * scale, cy - 52 * scale, cx + 62 * scale, cy + 130 * scale],
                           radius=int(34 * scale), fill=(30, 29, 42), outline=color, width=max(2, int(3 * scale)))
    draw.rectangle([cx - 62 * scale, cy - 52 * scale, cx + 62 * scale, cy - 34 * scale], fill=color)


def draw_icon(draw, icon, cx, cy, scale, color=GOLD):
    w = max(3, int(6 * scale))
    r = 74 * scale
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=w)
    if icon == "phone":
        draw.rounded_rectangle([cx - 30 * scale, cy - 52 * scale, cx + 30 * scale, cy + 52 * scale],
                               radius=int(10 * scale), outline=CREAM, width=w)
        draw.line([(cx - 14 * scale, cy + 36 * scale), (cx + 14 * scale, cy + 36 * scale)], fill=CREAM, width=w)
    elif icon == "warning":
        draw.polygon([(cx, cy - 52 * scale), (cx - 52 * scale, cy + 42 * scale), (cx + 52 * scale, cy + 42 * scale)],
                     outline=RED, width=w)
        draw.text((cx - 8 * scale, cy - 26 * scale), "!", font=font(int(64 * scale)), fill=RED)
    elif icon == "shield":
        draw.polygon([(cx, cy - 56 * scale), (cx + 46 * scale, cy - 34 * scale), (cx + 40 * scale, cy + 30 * scale),
                      (cx, cy + 58 * scale), (cx - 40 * scale, cy + 30 * scale), (cx - 46 * scale, cy - 34 * scale)],
                     outline=GREEN, width=w)
        draw.line([(cx - 22 * scale, cy), (cx - 6 * scale, cy + 18 * scale), (cx + 26 * scale, cy - 22 * scale)], fill=GREEN, width=w)
    elif icon == "money":
        draw.text((cx - 26 * scale, cy - 48 * scale), "₹", font=font(int(92 * scale)), fill=color)
    elif icon == "chart":
        pts = [(cx - 48 * scale, cy + 34 * scale), (cx - 16 * scale, cy - 4 * scale),
               (cx + 12 * scale, cy + 14 * scale), (cx + 48 * scale, cy - 40 * scale)]
        draw.line(pts, fill=GREEN, width=w, joint="curve")
        draw.polygon([(cx + 48 * scale, cy - 52 * scale), (cx + 30 * scale, cy - 30 * scale), (cx + 54 * scale, cy - 24 * scale)], fill=GREEN)
    else:  # file / document
        draw.rounded_rectangle([cx - 38 * scale, cy - 54 * scale, cx + 38 * scale, cy + 54 * scale],
                               radius=int(8 * scale), outline=CREAM, width=w)
        for i in range(3):
            y = cy - 28 * scale + i * 26 * scale
            draw.line([(cx - 22 * scale, y), (cx + 22 * scale, y)], fill=color, width=w)


class SceneRenderer:
    def __init__(self, width, height, meta):
        self.w, self.h, self.meta = width, height, meta
        self.s = height / 1080
        self.margin = int(90 * self.s) if width > height else int(56 * self.s)
        self.cx = width // 2

    def headline_block(self, draw, scene, p, y=None):
        s = self.s
        y = int(150 * s) if y is None else y
        headline = scene.get("headline", "")
        if headline:
            size = int(76 * s) if self.w > self.h else int(64 * s)
            while size > 30 and len(wrap(draw, headline, font(size), self.w - 2 * self.margin)) > 2:
                size -= 6
            color = lerp_color(BG, CREAM, ease_out(p * 3))
            y = draw_centered(draw, headline, self.cx, y, font(size), color, self.w - 2 * self.margin)
            draw.rectangle([self.cx - int(70 * s), y + int(14 * s), self.cx + int(70 * s), y + int(20 * s)], fill=GOLD)
            y += int(44 * s)
        subtext = scene.get("subtext", "")
        if subtext:
            y = draw_centered(draw, subtext, self.cx, y, font(int(38 * s), bold=False),
                              MUTED, self.w - 2 * self.margin - int(120 * s))
            y += int(20 * s)
        return y

    def render(self, scene, background, p, t):
        img = background.copy()
        draw = ImageDraw.Draw(img)
        handler = getattr(self, f"scene_{scene.get('type', 'hook')}", self.scene_hook)
        handler(draw, scene, p, t)
        return img

    # ---- scene types ----
    def scene_title(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = int(300 * s)
        series = (data.get("series") or self.meta.get("series") or "").upper()
        if series:
            fnt = font(int(36 * s))
            w = draw.textlength(series, font=fnt) + int(56 * s)
            draw.rounded_rectangle([self.cx - w / 2, y, self.cx + w / 2, y + int(64 * s)],
                                   radius=int(32 * s), outline=GOLD, width=max(2, int(3 * s)))
            draw.text((self.cx - draw.textlength(series, font=fnt) / 2, y + int(12 * s)), series, font=fnt, fill=GOLD)
            y += int(110 * s)
        title = scene.get("headline") or self.meta.get("topic", "")
        size = int(104 * s)
        while size > 40 and len(wrap(draw, title, font(size), self.w - 2 * self.margin)) > 3:
            size -= 8
        draw_centered(draw, title, self.cx, y, font(size), CREAM, self.w - 2 * self.margin)
        stamp_p = ease_out(clamp01((p - 0.35) * 3))
        if stamp_p > 0:
            r = int(120 * s * (1.6 - 0.6 * stamp_p))
            cx, cy = self.w - self.margin - int(150 * s), self.h - int(300 * s)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=max(3, int(6 * s)))
            fnt = font(int(40 * s))
            label = data.get("stamp", "FILE 33")
            draw.text((cx - draw.textlength(label, font=fnt) / 2, cy - int(24 * s)), label, font=fnt, fill=RED)
        if scene.get("subtext"):
            draw_centered(draw, scene["subtext"], self.cx, self.h - int(330 * s),
                          font(int(40 * s), bold=False), MUTED, self.w - 2 * self.margin)

    def scene_hook(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        icon = data.get("icon", "file")
        bob = math.sin(t * 2.2) * 8 * s
        if data.get("character"):
            draw_character(draw, self.cx, int(660 * s), s, bob=bob)
        else:
            draw_icon(draw, icon, self.cx, int(640 * s) + bob, s * (0.9 + 0.1 * math.sin(t * 2)))
        big = data.get("big_text", "")
        if big:
            color = lerp_color(BG, RED if data.get("alert") else GOLD, ease_out(clamp01((p - 0.12) * 4)))
            draw_centered(draw, big, self.cx, int(752 * s), font(int(84 * s)), color, self.w - 2 * self.margin)

    def scene_counter(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        start_v = float(data.get("from", 0))
        end_v = float(data.get("to", 100))
        value = start_v + (end_v - start_v) * ease_out(clamp01(p * 1.15))
        color = RED if end_v < start_v else GREEN
        draw_centered(draw, format_number(value, data), self.cx, int(470 * s),
                      font(int(170 * s)), color, self.w - 2 * self.margin)
        if data.get("label"):
            draw_centered(draw, data["label"], self.cx, int(680 * s),
                          font(int(42 * s), bold=False), MUTED, self.w - 2 * self.margin)
        bar_w = self.w - 2 * self.margin - int(200 * s)
        x0 = self.cx - bar_w // 2
        draw.rounded_rectangle([x0, int(780 * s), x0 + bar_w, int(816 * s)], radius=int(18 * s), fill=(44, 42, 56))
        fill_w = int(bar_w * clamp01(p * 1.15))
        if fill_w > 4:
            draw.rounded_rectangle([x0, int(780 * s), x0 + fill_w, int(816 * s)], radius=int(18 * s), fill=color)

    def scene_ledger(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        rows = data.get("rows", [])
        total = float(data.get("start_total", 0))
        card_w = min(self.w - 2 * self.margin, int(1180 * s))
        x0 = self.cx - card_w // 2
        row_h = int(84 * s)
        visible = int(clamp01(p * 1.2) * (len(rows) + 0.99))
        for i, row in enumerate(rows):
            ry = y + i * row_h
            if i >= visible:
                draw.rounded_rectangle([x0, ry, x0 + card_w, ry + row_h - int(14 * s)],
                                       radius=int(16 * s), outline=(44, 42, 56), width=2)
                continue
            draw.rounded_rectangle([x0, ry, x0 + card_w, ry + row_h - int(14 * s)],
                                   radius=int(16 * s), fill=CARD, outline=LINE, width=2)
            draw.text((x0 + int(34 * s), ry + int(16 * s)), str(row.get("label", "")),
                      font=font(int(40 * s), bold=False), fill=CREAM)
            value = float(row.get("value", 0))
            total += value
            text = format_inr(value) if data.get("format", "inr") == "inr" else format_number(value, data)
            if value > 0 and not text.startswith("-"):
                text = "+" + text
            fnt = font(int(42 * s))
            draw.text((x0 + card_w - int(34 * s) - draw.textlength(text, font=fnt), ry + int(14 * s)),
                      text, font=fnt, fill=RED if value < 0 else GREEN)
        total_y = y + len(rows) * row_h + int(26 * s)
        label = data.get("total_label", "Bacha kitna?")
        draw.text((x0 + int(10 * s), total_y), label, font=font(int(44 * s)), fill=GOLD)
        text = format_inr(total) if data.get("format", "inr") == "inr" else format_number(total, data)
        fnt = font(int(76 * s))
        draw.text((x0 + card_w - draw.textlength(text, font=fnt), total_y - int(18 * s)),
                  text, font=fnt, fill=CREAM)

    def scene_chart(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        items = data.get("bars") or data.get("points") or []
        if not items:
            return
        chart_h = int(430 * s)
        base_y = y + chart_h
        x0, x1 = self.margin + int(60 * s), self.w - self.margin - int(60 * s)
        draw.line([(x0, base_y), (x1, base_y)], fill=LINE, width=max(2, int(3 * s)))
        max_v = max(abs(float(i.get("value", 0))) for i in items) or 1
        if data.get("style") == "line":
            pts = []
            for i, item in enumerate(items):
                x = x0 + (x1 - x0) * (i / max(1, len(items) - 1))
                yy = base_y - chart_h * float(item.get("value", 0)) / max_v
                pts.append((x, yy))
            shown = max(2, int(clamp01(p * 1.2) * len(pts)) + 1)
            draw.line(pts[:shown], fill=GOLD, width=max(3, int(7 * s)), joint="curve")
            for (x, yy), item in zip(pts[:shown], items):
                draw.ellipse([x - 10 * s, yy - 10 * s, x + 10 * s, yy + 10 * s], fill=RED)
                draw_centered(draw, str(item.get("label", "")), x, base_y + int(18 * s),
                              font(int(32 * s), bold=False), MUTED, int(220 * s))
        else:
            slot = (x1 - x0) / len(items)
            for i, item in enumerate(items):
                grow = ease_out(clamp01(p * 1.4 - i * 0.08))
                h = max(2.0, chart_h * float(item.get("value", 0)) / max_v * grow)
                bx0 = x0 + i * slot + slot * 0.18
                bx1 = x0 + (i + 1) * slot - slot * 0.18
                color = RED if item.get("alert") else GOLD
                radius = max(0, min(int(12 * s), int(h / 2) - 1))
                draw.rounded_rectangle([bx0, base_y - h, bx1, base_y], radius=radius, fill=color)
                draw_centered(draw, format_number(float(item.get("value", 0)), data),
                              (bx0 + bx1) / 2, base_y - h - int(58 * s), font(int(38 * s)), CREAM, slot)
                draw_centered(draw, str(item.get("label", "")), (bx0 + bx1) / 2,
                              base_y + int(18 * s), font(int(34 * s), bold=False), MUTED, slot)

    def scene_timeline(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        events = data.get("events", [])
        if not events:
            return
        line_y = int(620 * s)
        x0, x1 = self.margin + int(70 * s), self.w - self.margin - int(70 * s)
        draw.line([(x0, line_y), (x0 + (x1 - x0) * clamp01(p * 1.2), line_y)], fill=GOLD, width=max(3, int(6 * s)))
        for i, event in enumerate(events):
            appear = clamp01(p * 1.3 - i / max(1, len(events)) * 0.8)
            if appear <= 0:
                continue
            x = x0 + (x1 - x0) * (i / max(1, len(events) - 1) if len(events) > 1 else 0.5)
            r = 20 * s * ease_out(appear)
            draw.ellipse([x - r, line_y - r, x + r, line_y + r], fill=RED, outline=CREAM, width=3)
            above = i % 2 == 0
            year_y = line_y - int(150 * s) if above else line_y + int(56 * s)
            draw_centered(draw, str(event.get("year", "")), x, year_y, font(int(48 * s)), GOLD, int(300 * s))
            draw_centered(draw, str(event.get("label", "")), x,
                          year_y + int(62 * s) if above else year_y + int(62 * s),
                          font(int(32 * s), bold=False), CREAM, int(320 * s))

    def scene_document(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        card_w = min(self.w - 2 * self.margin, int(1040 * s))
        card_h = int(520 * s)
        x0 = self.cx - card_w // 2
        slide = int((1 - ease_out(clamp01(p * 3))) * 90 * s)
        draw.rounded_rectangle([x0, y + slide, x0 + card_w, y + slide + card_h],
                               radius=int(22 * s), fill=(240, 234, 218))
        draw.rectangle([x0, y + slide, x0 + card_w, y + slide + int(76 * s)], fill=(32, 30, 44))
        draw.text((x0 + int(36 * s), y + slide + int(18 * s)),
                  data.get("doc_title", "SECRET FILE"), font=font(int(38 * s)), fill=GOLD)
        lines = data.get("lines", [])
        visible = int(clamp01(p * 1.25) * (len(lines) + 0.99))
        for i, line in enumerate(lines[:visible]):
            draw.text((x0 + int(44 * s), y + slide + int(116 * s) + i * int(64 * s)),
                      f"•  {line}", font=font(int(38 * s), bold=False), fill=(34, 32, 44))
        stamp = data.get("stamp")
        if stamp and p > 0.55:
            sp = ease_out(clamp01((p - 0.55) * 4))
            fnt = font(int(64 * s * (1.5 - 0.5 * sp)))
            tw = draw.textlength(stamp, font=fnt)
            cx, cy = x0 + card_w - int(260 * s), y + card_h - int(120 * s)
            draw.rounded_rectangle([cx - tw / 2 - int(30 * s), cy - int(52 * s),
                                    cx + tw / 2 + int(30 * s), cy + int(52 * s)],
                                   radius=int(14 * s), outline=RED, width=max(3, int(6 * s)))
            draw.text((cx - tw / 2, cy - int(38 * s)), stamp, font=fnt, fill=RED)

    def scene_comparison(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        panel_w = (self.w - 2 * self.margin - int(90 * s)) // 2
        panel_h = int(500 * s)
        for side, key in enumerate(("left", "right")):
            info = data.get(key, {})
            slide = int((1 - ease_out(clamp01(p * 2.6))) * (120 if side == 0 else -120) * s)
            x0 = self.margin + side * (panel_w + int(90 * s)) + slide
            color = TEAL if side == 0 else RED
            draw.rounded_rectangle([x0, y, x0 + panel_w, y + panel_h], radius=int(24 * s),
                                   fill=CARD, outline=color, width=max(2, int(4 * s)))
            draw_centered(draw, info.get("title", ""), x0 + panel_w / 2, y + int(34 * s),
                          font(int(52 * s)), color, panel_w - int(50 * s))
            ly = y + int(140 * s)
            for line in info.get("lines", []):
                ly = draw_centered(draw, line, x0 + panel_w / 2, ly,
                                   font(int(38 * s), bold=False), CREAM, panel_w - int(60 * s))
                ly += int(18 * s)
        r = int(58 * s)
        cy = y + panel_h // 2
        draw.ellipse([self.cx - r, cy - r, self.cx + r, cy + r], fill=GOLD)
        fnt = font(int(48 * s))
        draw.text((self.cx - draw.textlength("VS", font=fnt) / 2, cy - int(32 * s)), "VS", font=fnt, fill=BG)

    def scene_route(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        x0, x1 = self.margin + int(120 * s), self.w - self.margin - int(120 * s)
        y0, y1 = int(760 * s), int(470 * s)
        points = []
        for i in range(41):
            tt = i / 40
            x = x0 + (x1 - x0) * tt
            yy = y0 + (y1 - y0) * tt - math.sin(tt * math.pi) * 130 * s
            points.append((x, yy))
        shown = max(2, int(clamp01(p * 1.15) * len(points)))
        for i in range(shown - 1):
            if i % 2 == 0:
                draw.line([points[i], points[i + 1]], fill=TEAL, width=max(3, int(6 * s)))
        for (x, yy), label in ((points[0], data.get("from_label", "START")),
                               (points[-1], data.get("to_label", "TARGET"))):
            draw.ellipse([x - 18 * s, yy - 18 * s, x + 18 * s, yy + 18 * s], fill=RED, outline=CREAM, width=3)
            draw_centered(draw, label, x, yy + int(34 * s), font(int(36 * s)), CREAM, int(340 * s))
        mx, my = points[shown - 1]
        draw.ellipse([mx - 14 * s, my - 14 * s, mx + 14 * s, my + 14 * s], fill=GOLD)
        if data.get("big_text"):
            draw_centered(draw, data["big_text"], self.cx, int(830 * s), font(int(72 * s)), GOLD, self.w - 2 * self.margin)

    def scene_quote(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        draw_centered(draw, "“", self.cx, int(230 * s), font(int(180 * s)), GOLD, self.w)
        quote = data.get("quote") or scene.get("headline", "")
        y = draw_centered(draw, quote, self.cx, int(430 * s), font(int(68 * s)),
                          lerp_color(BG, CREAM, ease_out(p * 2.5)), self.w - 2 * self.margin - int(160 * s))
        if data.get("by"):
            draw_centered(draw, f"— {data['by']}", self.cx, y + int(40 * s),
                          font(int(40 * s), bold=False), MUTED, self.w - 2 * self.margin)

    def scene_checklist(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        y = self.headline_block(draw, scene, p)
        items = data.get("items", [])
        card_w = min(self.w - 2 * self.margin, int(1120 * s))
        x0 = self.cx - card_w // 2
        visible = int(clamp01(p * 1.25) * (len(items) + 0.99))
        for i, item in enumerate(items[:visible]):
            ry = y + i * int(104 * s)
            draw.rounded_rectangle([x0, ry, x0 + card_w, ry + int(88 * s)],
                                   radius=int(18 * s), fill=CARD, outline=LINE, width=2)
            cx, cy = x0 + int(58 * s), ry + int(44 * s)
            draw.ellipse([cx - 28 * s, cy - 28 * s, cx + 28 * s, cy + 28 * s], fill=GREEN)
            draw.line([(cx - 14 * s, cy), (cx - 4 * s, cy + 12 * s), (cx + 16 * s, cy - 14 * s)],
                      fill=BG, width=max(3, int(6 * s)))
            draw.text((x0 + int(116 * s), ry + int(22 * s)), str(item),
                      font=font(int(42 * s), bold=False), fill=CREAM)

    def scene_outro(self, draw, scene, p, t):
        s = self.s
        data = scene.get("data", {})
        draw_centered(draw, "NEXT FILE", self.cx, int(260 * s), font(int(44 * s)), GOLD, self.w)
        draw_centered(draw, scene.get("headline", "Agli file jald aa rahi hai"), self.cx,
                      int(350 * s), font(int(84 * s)), CREAM, self.w - 2 * self.margin)
        if scene.get("subtext"):
            draw_centered(draw, scene["subtext"], self.cx, int(570 * s),
                          font(int(42 * s), bold=False), MUTED, self.w - 2 * self.margin)
        pulse = 1 + 0.04 * math.sin(t * 4)
        bw, bh = int(460 * s * pulse), int(104 * s * pulse)
        draw.rounded_rectangle([self.cx - bw / 2, int(720 * s), self.cx + bw / 2, int(720 * s) + bh],
                               radius=int(52 * s), fill=RED)
        fnt = font(int(48 * s))
        label = data.get("cta", "SUBSCRIBE KARO")
        draw.text((self.cx - draw.textlength(label, font=fnt) / 2, int(720 * s) + bh / 2 - int(32 * s)),
                  label, font=fnt, fill=(255, 255, 255))
        draw_centered(draw, "SECRET DOC 33", self.cx, int(858 * s), font(int(40 * s)), GOLD, self.w)

    scene_image = scene_hook
    scene_clip = scene_hook


def find_asset(project: Path, scene: dict, index: int):
    asset = scene.get("asset")
    if asset and (project / asset).exists():
        return project / asset
    for folder, exts in (("input/clips", (".mp4", ".mov", ".webm")),
                         ("input/images", (".png", ".jpg", ".jpeg", ".webp"))):
        for ext in exts:
            for name in (f"scene-{index:02d}{ext}", f"scene-{index}{ext}"):
                candidate = project / folder / name
                if candidate.exists():
                    return candidate
    return None


def render_template_segment(project, scene, duration, width, height, fps, meta, index, count, out_path):
    renderer = SceneRenderer(width, height, meta)
    background = make_background(width, height, meta, index - 1, count)
    ffmpeg = require_tool("ffmpeg")
    frames = max(1, int(round(duration * fps)))
    tmp_path = out_path.with_suffix(".tmp.mp4")
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
         "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", str(tmp_path)],
        stdin=subprocess.PIPE,
    )
    try:
        for frame in range(frames):
            t = frame / fps
            p = frame / max(1, frames - 1)
            # fade in/out 0.25s
            img = renderer.render(scene, background, p, t)
            fade = min(1.0, t / 0.25, max(0.0, (duration - t) / 0.25))
            if fade < 1.0:
                black = Image.new("RGB", (width, height), BG)
                img = Image.blend(black, img, fade)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode != 0:
        tmp_path.unlink(missing_ok=True)
        raise SystemExit(f"Segment render failed for scene {index}")
    tmp_path.replace(out_path)


def render_asset_segment(asset, scene, duration, width, height, fps, out_path):
    ffmpeg = require_tool("ffmpeg")
    headline = (scene.get("headline") or "").replace("'", "").replace(":", " -")
    font_file = next((c for c in FONT_CANDIDATES_BOLD if Path(c).exists()), None)
    drawtext = ""
    if headline and font_file:
        font_path = font_file.replace("\\", "/").replace(":", "\\:")
        size = int(height * 0.062)
        drawtext = (f",drawtext=fontfile='{font_path}':text='{headline}':fontsize={size}:"
                    f"fontcolor=white:borderw=4:bordercolor=black:x=(w-text_w)/2:y=h*0.08")
    vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
          f"crop={width}:{height},fps={fps},fade=t=in:st=0:d=0.25,"
          f"fade=t=out:st={max(0, duration - 0.25):.2f}:d=0.25{drawtext}")
    if asset.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        cmd = [ffmpeg, "-y", "-v", "error", "-loop", "1", "-i", str(asset),
               "-t", f"{duration:.3f}", "-vf",
               f"scale={int(width*1.12)}:{int(height*1.12)}:force_original_aspect_ratio=increase,"
               f"crop={width}:{height}:x='(in_w-out_w)/2+sin(t*0.25)*30':y='(in_h-out_h)/2',fps={fps}{drawtext}",
               "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", str(out_path)]
    else:
        cmd = [ffmpeg, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(asset),
               "-t", f"{duration:.3f}", "-vf", vf,
               "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", str(out_path)]
    cmd[-1] = str(out_path.with_suffix(".tmp.mp4"))
    run(cmd)
    out_path.with_suffix(".tmp.mp4").replace(out_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--preview", action="store_true", help="720p fast preview")
    parser.add_argument("--no-subtitles", action="store_true")
    parser.add_argument("--force", action="store_true", help="re-render all segments")
    args = parser.parse_args()

    project = project_dir(args.project)
    meta = load_json(project / "project.json")
    scenes = load_json(project / "scenes.json").get("scenes", [])
    if not scenes:
        raise SystemExit("scenes.json has no scenes.")

    # ensure timing exists and matches voice
    timing_path = project / "work" / "timing.json"
    voice = find_voice(project)
    if not timing_path.exists():
        run(["python3", str(Path(__file__).parent / "align_voice.py"), str(project)])
    timing = load_json(timing_path)
    if abs(timing.get("voice_duration", 0) - probe_duration(voice)) > 1.0:
        print("Voice file changed since timing was made. Re-aligning...")
        run(["python3", str(Path(__file__).parent / "align_voice.py"), str(project)])
        timing = load_json(timing_path)

    width, height = int(meta.get("width", 1920)), int(meta.get("height", 1080))
    if args.preview:
        scale = 720 / height
        width, height = int(width * scale) // 2 * 2, 720
    fps = int(meta.get("fps", 24))
    segments_dir = project / "work" / "segments"
    segments_dir.mkdir(parents=True, exist_ok=True)

    segment_files = []
    for i, (scene, scene_timing) in enumerate(zip(scenes, timing["scenes"]), 1):
        duration = float(scene_timing["duration"])
        asset = find_asset(project, scene, i)
        key = hashlib.sha1(json.dumps(
            {"scene": scene, "duration": round(duration, 2), "w": width, "h": height,
             "asset": str(asset), "asset_mtime": asset.stat().st_mtime if asset else None},
            sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
        out_path = segments_dir / f"scene-{i:02d}-{key}.mp4"
        segment_files.append(out_path)
        if out_path.exists() and not args.force:
            print(f"Scene {i}/{len(scenes)}: cached")
            continue
        kind = f"asset {asset.name}" if asset else f"template {scene.get('type')}"
        print(f"Scene {i}/{len(scenes)}: rendering {duration:.1f}s ({kind})...")
        if asset:
            render_asset_segment(asset, scene, duration, width, height, fps, out_path)
        else:
            render_template_segment(project, scene, duration, width, height, fps, meta, i, len(scenes), out_path)

    concat_list = project / "work" / "concat.txt"
    concat_list.write_text(
        "".join(f"file '{p.resolve()}'\n" for p in segment_files), encoding="utf-8")

    output = project / "output" / ("preview.mp4" if args.preview else "final.mp4")
    output.parent.mkdir(exist_ok=True)
    total = float(timing["total_duration"])
    head_ms = int(float(timing.get("head_pad", 0.4)) * 1000)
    music = project / "input" / "music.mp3"

    ffmpeg = require_tool("ffmpeg")
    cmd = [ffmpeg, "-y", "-v", "error",
           "-f", "concat", "-safe", "0", "-i", str(concat_list),
           "-i", str(voice)]
    if music.exists():
        cmd += ["-stream_loop", "-1", "-i", str(music)]
        audio_filter = (f"[1:a]adelay={head_ms}|{head_ms},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[voice];"
                        f"[2:a]volume=0.07,afade=t=out:st={max(0, total - 3):.2f}:d=3[music];"
                        f"[voice][music]amix=inputs=2:duration=longest:dropout_transition=0,apad,atrim=0:{total:.3f}[aout]")
    else:
        audio_filter = f"[1:a]adelay={head_ms}|{head_ms},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad,atrim=0:{total:.3f}[aout]"

    video_filter = "null"
    srt = project / "output" / "subtitles.srt"
    if not args.no_subtitles and srt.exists():
        rel = "output/subtitles.srt"
        style = ("FontName=Arial,FontSize=17,Bold=1,PrimaryColour=&H00FFFFFF,"
                 "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,"
                 "Alignment=2,MarginV=42")
        video_filter = f"subtitles='{rel}':force_style='{style}'"

    cmd += ["-filter_complex", f"[0:v]{video_filter}[vout];{audio_filter}",
            "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(output)]

    print(f"Final render -> {output}")
    result = subprocess.run(cmd, cwd=project)
    if result.returncode != 0 and video_filter != "null":
        print("Subtitle burn failed (libass missing?). Retrying without burned subtitles; subtitles.srt is still saved.")
        cmd[cmd.index(f"[0:v]{video_filter}[vout];{audio_filter}")] = f"[0:v]null[vout];{audio_filter}"
        run(cmd, cwd=project)
    elif result.returncode != 0:
        raise SystemExit("Final render failed.")

    meta["status"] = "rendered"
    (project / "project.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nDONE: {output}  ({probe_duration(output)/60:.1f} min)")
    print("Run QA:  python scripts/qa_video.py " + project.name)


if __name__ == "__main__":
    main()
