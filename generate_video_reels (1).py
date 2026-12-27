#!/usr/bin/env python3
"""
Lentiform Auto Reels Producer — GitHub Releases Edition v4.0 (100% Vector Motion Graphics Engine)
Terinspirasi langsung dari gaya animasi edukasi 2D TikTok (@ceritakedukanbukit / Kurzgesagt):
- ZERO AI raster image generator (tidak memakai FLUX/Pollinations -> 0% muka berubah-ubah, 0% teks ngawur, 0% nuansa AI murahan)
- 100% animasi vektor 2D mulus 30 FPS (outline hitam tegas, warna datar cerah, latar sunburst berputar, karakter maskot & molekul konsisten 100% dari detik 0 sampai selesai)
- Visual ilmiah super detail & kompleks:
  * Struktur kimia & gugus fungsi nyata (cincin heksagonal polifenol/benzena, ikatan rangkap, gugus -OH/-COOH/-NH2, muatan ion + garis penunjuk label!)
  * Mekanisme interaksi dinamis (ikatan kelasi/penangkapan molekul, blokade membran/pintu serap usus, penggabungan/koalesensi, pemisahan filtrasi, serangan vs pertahanan)
  * Penampang anatomi bergerak (vili usus, pembuluh darah, lapisan enamel-dentin-pulpa gigi, sinaps saraf, alveolus paru)
  * Diagram alur 3-4 kotak (Flowchart) + Sorotan Istilah ber-banner kuning miring + Meteran/Termometer/pH bergerak + Angka Statistik Besar
- Subtitle tunggal di bawah bergaya karaoke TikTok (HURUF BESAR TEBAL, kata yang sedang diucapkan menyala KUNING EMAS secara real-time!)
- Suara narator natural manusia (Gemini Studio TTS -> Edge Neural TTS -> Google TTS fallback)
- 100% GRATIS tanpa kartu kredit (cukup GEMINI_API_KEYS & FIREBASE_SERVICE_ACCOUNT — tidak butuh Cloudflare AI!)
"""

import asyncio
import base64
import json
import math
import os
import random
import re
import subprocess
import tempfile
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from datetime import datetime, timezone
from pathlib import Path

import edge_tts
import firebase_admin
from firebase_admin import credentials, firestore
from PIL import Image, ImageDraw, ImageFont

# ==============================================================================
# 1. KONFIGURASI PRODI, WARNA & MODEL GEMINI
# ==============================================================================

W, H = 720, 1280
FPS = 30
INK = (22, 30, 46)  # Garis tepi vektor hitam-navy tegas ala kartun 2D modern

PALETTES = {
    "blue":   ((34, 145, 224), (56, 168, 242)),
    "teal":   ((18, 152, 134), (36, 178, 158)),
    "orange": ((242, 126, 28), (255, 152, 58)),
    "purple": ((104, 80, 212), (126, 102, 232)),
    "pink":   ((222, 78, 134), (242, 102, 156)),
    "green":  ((40, 164, 92),  (60, 188, 114)),
    "red":    ((214, 62, 74),  (234, 86, 98)),
    "sky":    ((102, 196, 248), (168, 226, 255)),
    "navy":   ((24, 44, 84),   (36, 62, 114)),
}

PRODI_META = {
    "kedokteran": {
        "label": "Kedokteran",
        "audience": "mahasiswa Kedokteran dan audiens muda yang suka fakta medis detail tapi mudah dicerna",
        "accent": "#38BDF8",
        "default_palette": "blue",
        "gemini_voices": ["Kore", "Puck", "Aoede", "Charon", "Zephyr"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "coat_color": (248, 250, 252),
        "shirt_color": (56, 189, 248),
    },
    "kedokteran-gigi": {
        "label": "Kedokteran Gigi",
        "audience": "mahasiswa Kedokteran Gigi dan audiens muda yang peduli ilmu kesehatan gigi dan mulut",
        "accent": "#2DD4BF",
        "default_palette": "teal",
        "gemini_voices": ["Aoede", "Kore", "Zephyr", "Puck"],
        "edge_voices": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
        "coat_color": (248, 250, 252),
        "shirt_color": (45, 212, 191),
    },
    "kedokteran-hewan": {
        "label": "Kedokteran Hewan",
        "audience": "mahasiswa Kedokteran Hewan dan pecinta satwa yang suka sains biologi hewan",
        "accent": "#34D399",
        "default_palette": "green",
        "gemini_voices": ["Puck", "Charon", "Kore", "Aoede"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "coat_color": (248, 250, 252),
        "shirt_color": (52, 211, 153),
    },
}

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-4-hydrogen",
    "gemini-3.1-flash-lite",
    "gemini-helium",
    "gemini-2.5-flash-lite",
]

GEMINI_TTS_MODELS = [
    "gemini-3.8-flash-lite-tts",
    "gemini-3.8-flash-tts",
    "gemini-2.5-flash-preview-tts",
]

_FONT_CACHE = {}


def get_font(size: int, bold: bool = True):
    key = (int(size), bool(bold))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    font = ImageFont.load_default()
    for fp in candidates:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, int(size))
                break
            except Exception:
                pass
    _FONT_CACHE[key] = font
    return font


def hex_to_rgb(hx: str, default=(56, 189, 248)):
    if not isinstance(hx, str):
        return default
    s = hx.strip().lstrip("#")
    if len(s) == 6 and re.match(r"^[0-9A-Fa-f]{6}$", s):
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    return default


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def ease_out_back(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - ((1.0 - t) ** 3)


def lighten(rgb, amt=38):
    return tuple(min(255, int(c + amt)) for c in rgb)


def darken(rgb, amt=36):
    return tuple(max(0, int(c - amt)) for c in rgb)


# ==============================================================================
# 2. UTILITAS TEKS VEKTOR & PRIMITIF GAMBAR 2D (@ceritakedukanbukit STYLE)
# ==============================================================================

def draw_outlined_text(draw, pos, text, font, fill=(255, 255, 255), stroke_color=INK, stroke_w=5, anchor="mm", align="center"):
    draw.text(
        pos,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_w,
        stroke_fill=stroke_color,
        anchor=anchor,
        align=align,
    )


def draw_sunburst(draw, cx, cy, n_rays, angle_deg, c1, c2):
    r = 1650
    step = 360.0 / max(8, n_rays)
    for i in range(0, n_rays, 2):
        a1 = math.radians(angle_deg + i * step)
        a2 = math.radians(angle_deg + (i + 1) * step)
        pts = [
            (cx, cy),
            (cx + r * math.cos(a1), cy + r * math.sin(a1)),
            (cx + r * math.cos(a2), cy + r * math.sin(a2)),
        ]
        draw.polygon(pts, fill=c2)


def draw_sky_bg(img, draw, t_sec, c_top=(96, 192, 248), c_bot=(186, 232, 255), show_sun=True):
    # Smooth vertical sky bands (fast 16px strips)
    for y in range(0, H, 16):
        r = y / float(H)
        col = tuple(int(c_top[k] * (1 - r) + c_bot[k] * r) for k in range(3))
        draw.rectangle((0, y, W, y + 16), fill=col)

    # Puffy cartoon clouds drifting gently
    cloud_specs = [
        ((140 + t_sec * 14) % (W + 240) - 120, 210, 1.0),
        ((540 + t_sec * 9) % (W + 240) - 120, 320, 0.8),
    ]
    for cx, cy, sc in cloud_specs:
        r1, r2, r3 = int(42 * sc), int(54 * sc), int(38 * sc)
        # Black outer silhouette first, then white fill for crisp cartoon cloud
        for ox, oy, rr in [(-42 * sc, 8 * sc, r1), (0, -8 * sc, r2), (44 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr - 5, cy + oy - rr - 5, cx + ox + rr + 5, cy + oy + rr + 5), fill=INK)
        draw.rectangle((cx - 42 * sc, cy + 8 * sc, cx + 44 * sc, cy + 48 * sc + 5), fill=INK)
        for ox, oy, rr in [(-42 * sc, 8 * sc, r1), (0, -8 * sc, r2), (44 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr), fill=(255, 255, 255))
        draw.rectangle((cx - 42 * sc, cy + 6 * sc, cx + 44 * sc, cy + 46 * sc), fill=(255, 255, 255))

    if show_sun:
        sx, sy = W - 110, 145
        sr = 56
        for i in range(10):
            ang = math.radians(t_sec * 18 + i * 36)
            p1 = (sx + (sr + 10) * math.cos(ang), sy + (sr + 10) * math.sin(ang))
            p2 = (sx + (sr + 36) * math.cos(ang), sy + (sr + 36) * math.sin(ang))
            draw.line([p1, p2], fill=INK, width=10)
            draw.line([p1, p2], fill=(250, 204, 21), width=5)
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(250, 204, 21), outline=INK, width=6)


def draw_tilted_pill_badge(img, cx, cy, text, bg_rgb=(250, 204, 21), text_rgb=INK, angle_deg=-2.5, font_size=40, scale=1.0):
    """Ikonik banner kuning miring ber-outline hitam tebal & bayangan solid ala @ceritakedukanbukit!"""
    if scale <= 0.05:
        return
    txt = str(text or "").strip().upper()[:28]
    if not txt:
        return
    font = get_font(int(font_size * scale), bold=True)
    tmp_d = ImageDraw.Draw(img)
    bb = tmp_d.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(34 * scale), int(20 * scale)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    cw, ch = bw + 44, bh + 44

    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0, y0 = 18, 16
    x1, y1 = x0 + bw, y0 + bh
    rad = int(18 * scale)

    # Hard cartoon offset shadow
    sh = max(5, int(8 * scale))
    ld.rounded_rectangle((x0 + sh, y0 + sh, x1 + sh, y1 + sh), radius=rad, fill=(*INK, 235))
    # Main pill
    ld.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=(*bg_rgb, 255), outline=(*INK, 255), width=max(4, int(6 * scale)))
    ld.text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=font, fill=(*text_rgb, 255), anchor="mm")

    rotated = layer.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    px = int(cx - rotated.width / 2)
    py = int(cy - rotated.height / 2)
    img.paste(rotated, (px, py), rotated)


def draw_cartoon_arrow(draw, x1, y1, x2, y2, fill=(250, 204, 21), shaft_w=24, head_w=54, head_len=46):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 10:
        return
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux  # perpendicular
    body_len = max(4, dist - head_len)
    bx, by = x1 + ux * body_len, y1 + uy * body_len

    pts = [
        (x1 + px * shaft_w / 2, y1 + py * shaft_w / 2),
        (bx + px * shaft_w / 2, by + py * shaft_w / 2),
        (bx + px * head_w / 2, by + py * head_w / 2),
        (x2, y2),
        (bx - px * head_w / 2, by - py * head_w / 2),
        (bx - px * shaft_w / 2, by - py * shaft_w / 2),
        (x1 - px * shaft_w / 2, y1 - py * shaft_w / 2),
    ]
    # Hard shadow + fill + outline
    sh_pts = [(x + 5, y + 6) for x, y in pts]
    draw.polygon(sh_pts, fill=INK)
    draw.polygon(pts, fill=fill, outline=INK, width=6)


def draw_face(draw, cx, cy, r, emotion="happy", t_sec=0.0, look_dx=0.0, look_dy=0.0):
    """Wajah ekspresif konsisten bergaya @ceritakedukanbukit (mata bulat besar, pipi merona, kedip natural)."""
    eye_dx = r * 0.30
    eye_y = cy - r * 0.04
    eye_r = max(8, r * 0.17)

    # Blink every ~2.6s for 0.14s
    blink_phase = (t_sec + 0.7) % 2.6
    is_blink = blink_phase > 2.46

    # Rosy cheeks
    cheek_r = max(5, r * 0.12)
    draw.ellipse((cx - eye_dx - cheek_r * 1.4, eye_y + eye_r * 0.85, cx - eye_dx + cheek_r * 0.6, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))
    draw.ellipse((cx + eye_dx - cheek_r * 0.6, eye_y + eye_r * 0.85, cx + eye_dx + cheek_r * 1.4, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))

    emo = str(emotion or "happy").lower()

    # Eyes
    if emo in ("excited", "cheer") or (emo == "happy" and is_blink):
        # Happy curved arcs ^_^
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw.arc((ex - eye_r, eye_y - eye_r * 0.8, ex + eye_r, eye_y + eye_r * 0.9), 200, 340, fill=INK, width=max(4, int(r * 0.07)))
    elif is_blink:
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw.line([(ex - eye_r, eye_y), (ex + eye_r, eye_y)], fill=INK, width=max(4, int(r * 0.07)))
    elif emo == "dizzy":
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw.line([(ex - eye_r * 0.7, eye_y - eye_r * 0.7), (ex + eye_r * 0.7, eye_y + eye_r * 0.7)], fill=INK, width=max(4, int(r * 0.07)))
            draw.line([(ex - eye_r * 0.7, eye_y + eye_r * 0.7), (ex + eye_r * 0.7, eye_y - eye_r * 0.7)], fill=INK, width=max(4, int(r * 0.07)))
    else:
        for side in (-1, 1):
            ex = cx + side * eye_dx
            # White sclera
            draw.ellipse((ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r), fill=(255, 255, 255), outline=INK, width=max(3, int(r * 0.05)))
            # Pupil
            pr = eye_r * (0.45 if emo == "shock" else 0.56)
            px = ex + clamp(look_dx, -1, 1) * eye_r * 0.22
            py = eye_y + clamp(look_dy, -1, 1) * eye_r * 0.22
            draw.ellipse((px - pr, py - pr, px + pr, py + pr), fill=INK)
            # Glossy shine dot
            sr = max(2, pr * 0.36)
            draw.ellipse((px - pr * 0.45 - sr, py - pr * 0.45 - sr, px - pr * 0.45 + sr, py - pr * 0.45 + sr), fill=(255, 255, 255))

    # Eyebrows for angry / sweat / sad / cool
    bw = max(4, int(r * 0.065))
    if emo == "angry":
        draw.line([(cx - eye_dx - eye_r, eye_y - eye_r * 1.4), (cx - eye_dx + eye_r * 0.8, eye_y - eye_r * 0.9)], fill=INK, width=bw)
        draw.line([(cx + eye_dx + eye_r, eye_y - eye_r * 1.4), (cx + eye_dx - eye_r * 0.8, eye_y - eye_r * 0.9)], fill=INK, width=bw)
    elif emo in ("sad", "sweat"):
        draw.line([(cx - eye_dx - eye_r, eye_y - eye_r * 1.0), (cx - eye_dx + eye_r * 0.8, eye_y - eye_r * 1.4)], fill=INK, width=bw)
        draw.line([(cx + eye_dx + eye_r, eye_y - eye_r * 1.0), (cx + eye_dx - eye_r * 0.8, eye_y - eye_r * 1.4)], fill=INK, width=bw)

    # Sweat drop
    if emo in ("sweat", "shock"):
        swx, swy = cx + r * 0.56, cy - r * 0.36 + math.sin(t_sec * 8) * 4
        swr = max(7, r * 0.11)
        draw.polygon([(swx, swy - swr * 1.5), (swx - swr, swy + swr * 0.4), (swx + swr, swy + swr * 0.4)], fill=(125, 211, 252), outline=INK)
        draw.ellipse((swx - swr, swy - swr * 0.2, swx + swr, swy + swr * 1.2), fill=(125, 211, 252), outline=INK, width=3)

    # Mouth
    my = cy + r * 0.30
    mw = r * 0.28
    if emo in ("happy", "excited", "cheer"):
        draw.pieslice((cx - mw, my - mw * 0.65, cx + mw, my + mw * 0.95), 0, 180, fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
        # Cute tongue
        draw.chord((cx - mw * 0.6, my + mw * 0.12, cx + mw * 0.6, my + mw * 0.90), 0, 180, fill=(244, 114, 182))
    elif emo == "shock":
        mr = max(7, r * 0.14)
        draw.ellipse((cx - mr, my - mr * 0.9, cx + mr, my + mr * 1.1), fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
    elif emo in ("sweat", "angry"):
        # Wavy worried mouth
        pts = [
            (cx - mw, my + 4),
            (cx - mw * 0.5, my - 5),
            (cx, my + 4),
            (cx + mw * 0.5, my - 5),
            (cx + mw, my + 4),
        ]
        draw.line(pts, fill=INK, width=max(4, int(r * 0.065)), joint="curve")
    elif emo == "sad":
        draw.arc((cx - mw * 0.85, my - 4, cx + mw * 0.85, my + mw * 1.0), 200, 340, fill=INK, width=max(4, int(r * 0.065)))
    else:  # smile / cool
        draw.arc((cx - mw * 0.8, my - mw * 0.5, cx + mw * 0.8, my + mw * 0.65), 15, 165, fill=INK, width=max(4, int(r * 0.065)))


def draw_hexagon(draw, cx, cy, r, fill, outline=INK, width=7, double_bonds=False, rot_deg=0.0):
    pts = []
    for i in range(6):
        a = math.radians(rot_deg + i * 60 - 30)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    draw.polygon(pts, fill=fill, outline=outline, width=width)
    if double_bonds:
        # Aromatic ring inner double bond lines (authentic chemistry visual!)
        ir = r * 0.72
        for i in (0, 2, 4):
            a1 = math.radians(rot_deg + i * 60 - 22)
            a2 = math.radians(rot_deg + (i + 1) * 60 - 38)
            p1 = (cx + ir * math.cos(a1), cy + ir * math.sin(a1))
            p2 = (cx + ir * math.cos(a2), cy + ir * math.sin(a2))
            draw.line([p1, p2], fill=outline, width=max(3, width - 2))


def draw_entity(draw, cx, cy, size, shape="droplet", color=(56, 189, 248), label="", emotion="happy", t_sec=0.0, with_arms=True):
    """
    Karakter/Entitas Ilmiah 2D Vektor yang 100% KONSISTEN di setiap frame & setiap adegan.
    Mendukung: polyphenol, ion, molecule, rbc, wbc, bacteria, virus, neuron, tooth, droplet, pill, heart, brain, cell, cat, dog.
    """
    sh = str(shape or "droplet").lower()
    r = float(size)
    ow = max(5, int(r * 0.085))

    # Optional cute waving cartoon arms behind/beside body
    if with_arms and sh not in ("human", "cat", "dog"):
        arm_wave = math.sin(t_sec * 6.5) * 16
        arm_col = darken(color, 15)
        if emotion in ("excited", "cheer"):
            # Both arms raised cheering!
            for side in (-1, 1):
                ax0, ay0 = cx + side * r * 0.78, cy - r * 0.05
                ax1, ay1 = cx + side * r * 1.18, cy - r * 0.62 + arm_wave * side * 0.4
                draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.22))
                draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.13))
                hr = r * 0.12
                draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))
        else:
            # Right arm friendly wave
            ax0, ay0 = cx + r * 0.80, cy + r * 0.08
            ax1, ay1 = cx + r * 1.24, cy - r * 0.25 + arm_wave * 0.5
            draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.20))
            draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.12))
            hr = r * 0.11
            draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))

    if sh in ("polyphenol", "tannin", "organic_ring"):
        # Authentic Multi-Ring Polyphenol Structure (center benzene ring + 2 side aromatic rings + -OH nodes!)
        sub_r = r * 0.58
        rot = math.sin(t_sec * 1.5) * 3.0
        left_cx, left_cy = cx - r * 0.86, cy - r * 0.36
        right_cx, right_cy = cx + r * 0.86, cy - r * 0.36
        # Covalent bridges
        draw.line([(left_cx, left_cy), (cx, cy)], fill=INK, width=ow + 3)
        draw.line([(right_cx, right_cy), (cx, cy)], fill=INK, width=ow + 3)
        # Side aromatic rings
        draw_hexagon(draw, left_cx, left_cy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=rot)
        draw_hexagon(draw, right_cx, right_cy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=-rot)
        # -OH hydroxyl functional groups sticking out
        oh_font = get_font(max(13, int(r * 0.18)), bold=True)
        for ox, oy in [
            (left_cx - sub_r * 1.05, left_cy - sub_r * 0.55),
            (left_cx - sub_r * 0.95, left_cy + sub_r * 0.65),
            (right_cx + sub_r * 1.05, right_cy - sub_r * 0.55),
            (right_cx + sub_r * 0.95, right_cy + sub_r * 0.65),
        ]:
            anchor_x = left_cx if ox < cx else right_cx
            anchor_y = left_cy if ox < cx else right_cy
            draw.line([(anchor_x, anchor_y), (ox, oy)], fill=INK, width=max(4, ow - 2))
            nr = r * 0.23
            draw.ellipse((ox - nr, oy - nr, ox + nr, oy + nr), fill=(254, 240, 138), outline=INK, width=max(3, ow - 2))
            draw.text((ox, oy), "OH", font=oh_font, fill=INK, anchor="mm")
        # Central hero ring
        draw_hexagon(draw, cx, cy, r * 0.84, color, INK, ow, double_bonds=False, rot_deg=rot * 0.5)
        draw_face(draw, cx, cy + r * 0.03, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh in ("ion", "molecule", "atom"):
        # Glowing metallic/chemical ion with orbital ring + chemical symbol badge!
        orb_r = r * 1.18
        draw.arc((cx - orb_r, cy - orb_r * 0.45, cx + orb_r, cy + orb_r * 0.45), 0, 360, fill=(255, 255, 255), width=4)
        # Orbiting electron dot
        ea = t_sec * 3.8
        ex = cx + orb_r * math.cos(ea)
        ey = cy + orb_r * 0.45 * math.sin(ea)
        draw.ellipse((ex - 9, ey - 9, ex + 9, ey + 9), fill=(250, 204, 21), outline=INK, width=3)
        # Main sphere
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color, outline=INK, width=ow)
        # Glossy highlight
        draw.arc((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), 205, 255, fill=lighten(color, 75), width=max(6, int(r * 0.11)))
        draw_face(draw, cx, cy + r * 0.08, r * 0.82, emotion=emotion, t_sec=t_sec)

    elif sh == "rbc":
        # Biconcave Red Blood Cell (cute glossy disc with soft inner dimple!)
        draw.ellipse((cx - r * 1.05, cy - r * 0.92, cx + r * 1.05, cy + r * 0.92), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.64, cy - r * 0.54, cx + r * 0.64, cy + r * 0.54), fill=darken(color, 28))
        draw.arc((cx - r * 0.82, cy - r * 0.70, cx + r * 0.82, cy + r * 0.70), 200, 255, fill=lighten(color, 65), width=max(6, int(r * 0.10)))
        draw_face(draw, cx, cy, r * 0.78, emotion=emotion, t_sec=t_sec)

    elif sh in ("wbc", "immune", "cell"):
        # Fluffy scalloped immune cell / eukaryotic cell
        n_lobes = 12
        for i in range(n_lobes):
            a = math.radians(i * (360 / n_lobes) + t_sec * 18)
            lx = cx + r * 0.72 * math.cos(a)
            ly = cy + r * 0.72 * math.sin(a)
            lr = r * 0.38
            draw.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.84, cy - r * 0.84, cx + r * 0.84, cy + r * 0.84), fill=color)
        draw_face(draw, cx, cy, r * 0.76, emotion=emotion, t_sec=t_sec)

    elif sh == "bacteria":
        # Pill-shaped bacteria with wiggly flagella tails
        for off in (-r * 0.32, 0, r * 0.32):
            pts = []
            for k in range(6):
                fx = cx - r * 0.95 - k * (r * 0.18)
                fy = cy + off + math.sin(t_sec * 10 + k * 1.2 + off) * (r * 0.10)
                pts.append((fx, fy))
            draw.line(pts, fill=INK, width=max(5, ow - 2))
        draw.rounded_rectangle((cx - r * 1.05, cy - r * 0.68, cx + r * 1.05, cy + r * 0.68), radius=int(r * 0.65), fill=color, outline=INK, width=ow)
        # Cute bacteria spots
        for sx, sy, sr in [(-0.55, -0.30, 0.11), (0.62, -0.28, 0.09), (0.58, 0.32, 0.10)]:
            draw.ellipse((cx + sx * r - sr * r, cy + sy * r - sr * r, cx + sx * r + sr * r, cy + sy * r + sr * r), fill=darken(color, 26))
        draw_face(draw, cx + r * 0.05, cy, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh == "virus":
        # Spiky corona/icosahedral virus
        n_spikes = 10
        for i in range(n_spikes):
            a = math.radians(i * (360 / n_spikes) + t_sec * 16)
            p1 = (cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a))
            p2 = (cx + r * 1.15 * math.cos(a), cy + r * 1.15 * math.sin(a))
            draw.line([p1, p2], fill=INK, width=max(6, ow))
            kr = r * 0.15
            draw.ellipse((p2[0] - kr, p2[1] - kr, p2[0] + kr, p2[1] + kr), fill=lighten(color, 30), outline=INK, width=max(4, ow - 2))
        draw.ellipse((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.74, emotion=emotion, t_sec=t_sec)

    elif sh == "tooth":
        # Cute glossy cartoon molar tooth (Kedokteran Gigi hero!)
        # Crown + 2 rounded roots
        w_t, h_t = r * 0.92, r * 1.02
        pts = [
            (cx - w_t * 0.92, cy - h_t * 0.30),
            (cx - w_t * 0.82, cy - h_t * 0.88),
            (cx - w_t * 0.30, cy - h_t * 0.98),
            (cx, cy - h_t * 0.76),
            (cx + w_t * 0.30, cy - h_t * 0.98),
            (cx + w_t * 0.82, cy - h_t * 0.88),
            (cx + w_t * 0.92, cy - h_t * 0.30),
            (cx + w_t * 0.74, cy + h_t * 0.88),
            (cx + w_t * 0.38, cy + h_t * 0.98),
            (cx + w_t * 0.12, cy + h_t * 0.42),
            (cx - w_t * 0.12, cy + h_t * 0.42),
            (cx - w_t * 0.38, cy + h_t * 0.98),
            (cx - w_t * 0.74, cy + h_t * 0.88),
        ]
        draw.polygon(pts, fill=color, outline=INK, width=ow)
        draw.line([(cx - w_t * 0.62, cy - h_t * 0.56), (cx - w_t * 0.42, cy - h_t * 0.74)], fill=(255, 255, 255), width=max(5, int(r * 0.09)))
        draw_face(draw, cx, cy - h_t * 0.10, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh == "pill":
        # Two-tone medical capsule
        w_p, h_p = r * 1.05, r * 0.62
        draw.rounded_rectangle((cx - w_p, cy - h_p, cx + w_p, cy + h_p), radius=int(h_p), fill=(248, 250, 252), outline=INK, width=ow)
        # Left colored half
        draw.pieslice((cx - w_p, cy - h_p, cx - w_p + h_p * 2, cy + h_p), 90, 270, fill=color, outline=INK, width=ow)
        draw.rectangle((cx - w_p + h_p, cy - h_p + ow // 2, cx, cy + h_p - ow // 2), fill=color)
        draw.line([(cx, cy - h_p), (cx, cy + h_p)], fill=INK, width=ow)
        draw.rounded_rectangle((cx - w_p, cy - h_p, cx + w_p, cy + h_p), radius=int(h_p), outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.62, emotion=emotion, t_sec=t_sec)

    elif sh == "heart":
        # Cute pulsing anatomical/stylized heart
        pulse = 1.0 + 0.05 * math.sin(t_sec * 8.0)
        hr = r * pulse
        draw.ellipse((cx - hr * 0.92, cy - hr * 0.82, cx + hr * 0.08, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - hr * 0.08, cy - hr * 0.82, cx + hr * 0.92, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.polygon([(cx - hr * 0.88, cy - hr * 0.15), (cx + hr * 0.88, cy - hr * 0.15), (cx, cy + hr * 0.98)], fill=color, outline=INK, width=ow)
        # Clean inner fill to hide seams
        draw.ellipse((cx - hr * 0.86, cy - hr * 0.76, cx + hr * 0.02, cy + hr * 0.12), fill=color)
        draw.ellipse((cx - hr * 0.02, cy - hr * 0.76, cx + hr * 0.86, cy + hr * 0.12), fill=color)
        draw.polygon([(cx - hr * 0.80, cy - hr * 0.16), (cx + hr * 0.80, cy - hr * 0.16), (cx, cy + hr * 0.86)], fill=color)
        draw_face(draw, cx, cy - hr * 0.08, hr * 0.66, emotion=emotion, t_sec=t_sec)

    elif sh == "brain":
        # Cute bumpy cartoon brain with lightning spark
        for ox, oy, br in [(-0.46, -0.24, 0.50), (0.46, -0.24, 0.50), (-0.52, 0.24, 0.44), (0.52, 0.24, 0.44), (0, -0.36, 0.52), (0, 0.22, 0.50)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color, outline=INK, width=ow)
        for ox, oy, br in [(-0.44, -0.22, 0.44), (0.44, -0.22, 0.44), (-0.48, 0.22, 0.38), (0.48, 0.22, 0.38), (0, -0.34, 0.46), (0, 0.20, 0.44)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color)
        draw.line([(cx, cy - r * 0.78), (cx, cy - r * 0.32)], fill=darken(color, 45), width=max(4, ow - 2))
        draw_face(draw, cx, cy + r * 0.04, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh == "neuron":
        # Star-shaped neuron soma + radiating dendrites + electric pulses!
        for i in range(7):
            a = math.radians(i * (360 / 7) + 12)
            p1 = (cx + r * 0.65 * math.cos(a), cy + r * 0.65 * math.sin(a))
            p2 = (cx + r * 1.28 * math.cos(a), cy + r * 1.28 * math.sin(a))
            draw.line([p1, p2], fill=INK, width=max(6, ow))
            draw.line([p1, p2], fill=color, width=max(3, ow - 4))
            # Electric spark traveling along dendrite
            sp = (t_sec * 1.6 + i * 0.25) % 1.0
            sx = p1[0] + (p2[0] - p1[0]) * sp
            sy = p1[1] + (p2[1] - p1[1]) * sp
            draw.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=(250, 204, 21))
        draw.ellipse((cx - r * 0.80, cy - r * 0.80, cx + r * 0.80, cy + r * 0.80), fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh in ("cat", "dog"):
        # Adorable thick-outlined 2D cartoon cat or dog head (Kedokteran Hewan!)
        if sh == "cat":
            # Pointed cat ears
            for side in (-1, 1):
                ear = [
                    (cx + side * r * 0.78, cy - r * 0.28),
                    (cx + side * r * 0.82, cy - r * 1.12),
                    (cx + side * r * 0.20, cy - r * 0.76),
                ]
                draw.polygon(ear, fill=color, outline=INK, width=ow)
        else:
            # Floppy dog ears
            for side in (-1, 1):
                draw.ellipse((cx + side * r * 0.92 - r * 0.34, cy - r * 0.45, cx + side * r * 0.92 + r * 0.34, cy + r * 0.55), fill=darken(color, 32), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.92, cy - r * 0.82, cx + r * 0.92, cy + r * 0.82), fill=color, outline=INK, width=ow)
        # Cute snout + whiskers
        draw.ellipse((cx - r * 0.14, cy + r * 0.04, cx + r * 0.14, cy + r * 0.22), fill=(244, 114, 182), outline=INK, width=3)
        if sh == "cat":
            for side in (-1, 1):
                for dy in (-6, 8):
                    draw.line([(cx + side * r * 0.55, cy + r * 0.16 + dy), (cx + side * r * 1.10, cy + r * 0.12 + dy * 1.4)], fill=INK, width=4)
        draw_face(draw, cx, cy - r * 0.04, r * 0.74, emotion=emotion, t_sec=t_sec)

    else:
        # Classic Genang-style glossy teardrop ("droplet" — default!)
        # Top cone + round bottom
        top_pt = (cx, cy - r * 1.18)
        left_pt = (cx - r * 0.88, cy + r * 0.02)
        right_pt = (cx + r * 0.88, cy + r * 0.02)
        # Draw smooth teardrop polygon + circle
        pts = [top_pt]
        for deg in range(-20, 201, 12):
            ang = math.radians(deg)
            pts.append((cx + r * 0.88 * math.cos(ang), cy + r * 0.18 + r * 0.82 * math.sin(ang)))
        draw.polygon(pts, fill=color, outline=INK, width=ow)
        # Glossy white highlight on left curve
        draw.arc((cx - r * 0.68, cy - r * 0.38, cx + r * 0.40, cy + r * 0.78), 155, 215, fill=(255, 255, 255), width=max(6, int(r * 0.10)))
        draw_face(draw, cx, cy + r * 0.18, r * 0.76, emotion=emotion, t_sec=t_sec)

    # Optional crisp chemical symbol / entity name badge directly below the character
    if label:
        lb = str(label).strip().upper()[:16]
        lf = get_font(max(18, int(r * 0.25)), bold=True)
        bb = draw.textbbox((0, 0), lb, font=lf)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        by = cy + r * 1.18
        draw.rounded_rectangle((cx - lw / 2 - 16, by - lh / 2 - 8, cx + lw / 2 + 16, by + lh / 2 + 8), radius=14, fill=(255, 255, 255), outline=INK, width=4)
        draw.text((cx, by), lb, font=lf, fill=INK, anchor="mm")


def draw_consistent_human(draw, cx, cy, scale=1.0, emotion="smile", is_doctor=False, shirt_rgb=(46, 196, 110), t_sec=0.0):
    """Karakter manusia 2D bergaya persis @ceritakedukanbukit — 100% IDENTIK di setiap adegan!"""
    s = float(scale)
    ow = max(4, int(6 * s))
    skin = (224, 172, 126)
    hair = (38, 30, 28)

    # Legs / pants
    draw.rounded_rectangle((cx - 38 * s, cy + 125 * s, cx - 4 * s, cy + 225 * s), radius=int(14 * s), fill=(51, 65, 85), outline=INK, width=ow)
    draw.rounded_rectangle((cx + 4 * s, cy + 125 * s, cx + 38 * s, cy + 225 * s), radius=int(14 * s), fill=(51, 65, 85), outline=INK, width=ow)

    # Torso (shirt or doctor white coat)
    draw.rounded_rectangle((cx - 58 * s, cy + 22 * s, cx + 58 * s, cy + 148 * s), radius=int(26 * s), fill=shirt_rgb, outline=INK, width=ow)
    if is_doctor:
        # White lab coat flaps + simple stethoscope
        draw.rounded_rectangle((cx - 60 * s, cy + 22 * s, cx - 14 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.rounded_rectangle((cx + 14 * s, cy + 22 * s, cx + 60 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.arc((cx - 34 * s, cy + 18 * s, cx + 34 * s, cy + 88 * s), 0, 180, fill=(30, 41, 59), width=max(4, int(6 * s)))
        draw.ellipse((cx + 22 * s, cy + 78 * s, cx + 42 * s, cy + 98 * s), fill=(148, 163, 184), outline=INK, width=3)

    # Arms
    wave = math.sin(t_sec * 5.0) * 8 * s
    arm_fill = (248, 250, 252) if is_doctor else shirt_rgb
    draw.rounded_rectangle((cx - 82 * s, cy + 34 * s, cx - 50 * s, cy + 122 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
    draw.rounded_rectangle((cx + 50 * s, cy + 26 * s + wave, cx + 82 * s, cy + 114 * s + wave), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)

    # Head
    hr = 68 * s
    hy = cy - 44 * s
    draw.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=skin, outline=INK, width=ow)
    # Neat round helmet-style hair cap (exact @ceritakedukanbukit silhouette!)
    draw.chord((cx - hr - 2, hy - hr - 4, cx + hr + 2, hy + hr * 0.35), 185, 355, fill=hair, outline=INK, width=ow)
    draw_face(draw, cx, hy + 10 * s, hr * 0.78, emotion=emotion, t_sec=t_sec)


def draw_mini_icon(draw, cx, cy, r, icon_name="molecule", accent=(56, 189, 248)):
    """Ikon vektor bersih untuk kotak Flowchart (seperti RUMAH -> SELOKAN -> SUNGAI -> LAUT di video_2.mp4)."""
    ic = str(icon_name or "molecule").lower()
    ow = max(3, int(r * 0.11))

    if ic in ("food", "cup", "tea", "coffee", "drink"):
        # Cup with steam
        draw.rounded_rectangle((cx - r * 0.55, cy - r * 0.25, cx + r * 0.45, cy + r * 0.65), radius=8, fill=(217, 119, 6), outline=INK, width=ow)
        draw.arc((cx + r * 0.25, cy - r * 0.10, cx + r * 0.78, cy + r * 0.45), 270, 90, fill=INK, width=ow + 1)
        for ox in (-r * 0.2, r * 0.1):
            draw.line([(cx + ox, cy - r * 0.42), (cx + ox, cy - r * 0.75)], fill=(148, 163, 184), width=4)
    elif ic in ("stomach", "gut", "villi"):
        # Wavy intestinal villi cross-section
        pts = [(cx - r * 0.75, cy + r * 0.62)]
        for i in range(7):
            px = cx - r * 0.75 + i * (r * 0.25)
            py = cy - r * 0.42 if i % 2 == 1 else cy + r * 0.12
            pts.append((px, py))
        pts.append((cx + r * 0.75, cy + r * 0.62))
        draw.polygon(pts, fill=(251, 146, 160), outline=INK, width=ow)
    elif ic in ("blood", "vessel", "heart"):
        # Blood droplet + mini RBC
        pts = [(cx, cy - r * 0.72), (cx + r * 0.58, cy + r * 0.18), (cx, cy + r * 0.72), (cx - r * 0.58, cy + r * 0.18)]
        draw.polygon(pts, fill=(239, 68, 68), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.55, cy - r * 0.08, cx + r * 0.55, cy + r * 0.72), fill=(239, 68, 68), outline=INK, width=ow)
    elif ic in ("molecule", "chemical", "tannin", "ring", "bond"):
        draw_hexagon(draw, cx - r * 0.25, cy, r * 0.46, (245, 158, 11), INK, ow, double_bonds=True)
        draw.line([(cx + r * 0.20, cy), (cx + r * 0.62, cy)], fill=INK, width=ow)
        draw.ellipse((cx + r * 0.44, cy - r * 0.26, cx + r * 0.88, cy + r * 0.26), fill=accent, outline=INK, width=ow)
    elif ic in ("lock", "trap", "block", "shield"):
        # Padlock / blocked bond
        draw.arc((cx - r * 0.36, cy - r * 0.76, cx + r * 0.36, cy - r * 0.02), 180, 360, fill=INK, width=ow + 2)
        draw.rounded_rectangle((cx - r * 0.56, cy - r * 0.28, cx + r * 0.56, cy + r * 0.66), radius=10, fill=(250, 204, 21), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.14, cy + r * 0.04, cx + r * 0.14, cy + r * 0.32), fill=INK)
    elif ic in ("tooth", "enamel", "dental"):
        draw_entity(draw, cx, cy, r * 0.70, shape="tooth", color=(241, 245, 249), emotion="smile", with_arms=False)
    elif ic in ("bacteria", "germ", "virus"):
        draw_entity(draw, cx, cy, r * 0.66, shape="virus", color=(168, 85, 247), emotion="angry", with_arms=False)
    elif ic in ("brain", "neuron", "nerve"):
        draw_entity(draw, cx, cy, r * 0.68, shape="brain", color=(244, 114, 182), emotion="happy", with_arms=False)
    elif ic in ("clock", "time", "wait"):
        draw.ellipse((cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.68), fill=(254, 249, 195), outline=INK, width=ow)
        draw.line([(cx, cy), (cx, cy - r * 0.42)], fill=INK, width=ow)
        draw.line([(cx, cy), (cx + r * 0.34, cy + r * 0.12)], fill=(220, 38, 38), width=ow)
    elif ic in ("waste", "exit", "drop", "water"):
        # Blue waves / exit arrow
        draw.rectangle((cx - r * 0.72, cy + r * 0.05, cx + r * 0.72, cy + r * 0.66), fill=(56, 189, 248), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.24, cy - r * 0.56, cx + r * 0.24, cy - r * 0.08), fill=(245, 158, 11), outline=INK, width=ow)
    elif ic in ("cat", "dog", "animal", "pet"):
        draw_entity(draw, cx, cy + 4, r * 0.68, shape="cat", color=(251, 191, 36), emotion="happy", with_arms=False)
    elif ic in ("pill", "medicine", "drug"):
        draw_entity(draw, cx, cy, r * 0.68, shape="pill", color=(239, 68, 68), emotion="happy", with_arms=False)
    else:
        draw.ellipse((cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), fill=accent, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.24, cy - r * 0.24, cx + r * 0.24, cy + r * 0.24), fill=(255, 255, 255))


# ==============================================================================
# 3. ENGINE 10 TIPE ADEGAN ANIMASI VEKTOR 2D KOMPLEKS (30 FPS)
# ==============================================================================

def render_scene_frame(sc: dict, hero: dict, prodi_meta: dict, t_local: float, dur: float, video_title: str) -> Image.Image:
    progress = clamp(t_local / max(0.2, dur), 0.0, 1.0)
    st = str(sc.get("scene_type") or "hero_intro").lower()
    pal_name = str(sc.get("palette") or prodi_meta["default_palette"]).lower()
    c1, c2 = PALETTES.get(pal_name, PALETTES[prodi_meta["default_palette"]])

    hero_shape = hero.get("shape", "droplet")
    hero_color = hex_to_rgb(hero.get("color"), hex_to_rgb(prodi_meta["accent"]))
    hero_label = hero.get("symbol") or hero.get("name") or ""
    emo = sc.get("emotion", "happy")

    img = Image.new("RGB", (W, H), c1)
    draw = ImageDraw.Draw(img)

    # ------------------------------------------------------------------
    # TIPE 1: EVERYDAY_INTRO (Pembuka kehidupan nyata + judul besar di atas, persis 0:00 video_2.mp4)
    # ------------------------------------------------------------------
    if st == "everyday_intro":
        draw_sky_bg(img, draw, t_local, c_top=(112, 200, 250), c_bot=(196, 236, 255), show_sun=False)
        # Warm clinic/room wall + table floor
        draw.rectangle((0, 390, W, 930), fill=(246, 224, 186), outline=INK, width=7)
        draw.rectangle((0, 930, W, H), fill=(182, 134, 86), outline=INK, width=7)
        # Clean decorative window on right
        draw.rounded_rectangle((468, 468, 656, 676), radius=14, fill=(186, 230, 253), outline=INK, width=7)
        draw.line([(562, 468), (562, 676)], fill=INK, width=6)
        draw.line([(468, 572), (656, 572)], fill=INK, width=6)

        # Consistent human character (left-center)
        draw_consistent_human(
            draw,
            cx=235,
            cy=705,
            scale=1.18,
            emotion=emo,
            is_doctor=bool(sc.get("is_doctor", False)),
            shirt_rgb=prodi_meta["shirt_color"],
            t_sec=t_local,
        )

        # Foreground table + prop + microscopic magnifying bubble showing our hero!
        draw.rectangle((0, 860, W, 945), fill=(146, 100, 58), outline=INK, width=7)
        # Prop icon on table (cup/food/tooth/pet)
        draw_mini_icon(draw, 470, 810, 68, icon_name=sc.get("prop_icon", "cup"), accent=hero_color)

        # Magnifier pop-in revealing the microscopic hero character!
        pop = ease_out_back(clamp((t_local - 0.35) / 0.55, 0.0, 1.0))
        if pop > 0.05:
            mx, my, mr = 525, 620, int(128 * pop)
            # Dashed zoom lines from prop to magnifier
            draw.line([(470, 760), (mx - mr * 0.5, my + mr * 0.7)], fill=INK, width=5)
            draw.line([(510, 760), (mx + mr * 0.4, my + mr * 0.8)], fill=INK, width=5)
            draw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(240, 249, 255), outline=INK, width=8)
            draw_entity(
                draw, mx, my - 4, max(24, int(mr * 0.54)),
                shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local, with_arms=False
            )

        # Bold crisp opening Title at top (exact @ceritakedukanbukit opening look!)
        title_txt = (video_title or sc.get("headline") or "").strip().upper()
        t_lines = textwrap.wrap(title_txt, width=16)[:3]
        tf = get_font(56, bold=True)
        y_t = 128
        for line in t_lines:
            draw_outlined_text(draw, (W // 2, y_t), line, tf, fill=(255, 255, 255), stroke_color=INK, stroke_w=8)
            y_t += 68

    # ------------------------------------------------------------------
    # TIPE 2: HERO_INTRO ("Kenalin, ini..." di atas sunburst berputar, persis 0:02 video_2.mp4)
    # ------------------------------------------------------------------
    elif st == "hero_intro":
        draw_sunburst(draw, W // 2, H // 2 - 40, 24, t_local * 14.0, c1, c2)
        # Subtle curved ground arc at bottom
        draw.ellipse((-180, 880, W + 180, 1480), fill=darken(c1, 24), outline=INK, width=7)

        pop = ease_out_back(clamp(t_local / 0.45, 0.0, 1.0))
        bob = math.sin(t_local * 5.0) * 14
        draw_entity(
            draw,
            W // 2,
            615 + bob,
            max(30, int(148 * pop)),
            shape=hero_shape,
            color=hero_color,
            label="",
            emotion=emo,
            t_sec=t_local,
            with_arms=True,
        )

        # Crisp Hero Name / Chemical Formula Tilted Yellow Pill at top
        badge = sc.get("badge_text") or hero.get("name") or hero_label
        draw_tilted_pill_badge(img, W // 2, 245, badge, bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=42, scale=pop)
        sub_badge = sc.get("sub_text") or hero.get("formula") or ""
        if sub_badge:
            draw_outlined_text(draw, (W // 2, 338), str(sub_badge).upper()[:30], get_font(30, bold=True), fill=(255, 255, 255), stroke_w=6)

    # ------------------------------------------------------------------
    # TIPE 3: CHEMICAL_ANATOMY (Struktur Kimia / Molekul Detail + 3 Callout Garis Penunjuk!)
    # ------------------------------------------------------------------
    elif st == "chemical_anatomy":
        draw_sunburst(draw, W // 2, 580, 24, t_local * 8.0, c1, c2)
        # Clean scientific blueprint panel in center-upper area
        px0, py0, px1, py1 = 44, 185, W - 44, 920
        draw.rounded_rectangle((px0 + 8, py0 + 10, px1 + 8, py1 + 10), radius=30, fill=INK)
        draw.rounded_rectangle((px0, py0, px1, py1), radius=30, fill=(248, 251, 255), outline=INK, width=8)
        # Subtle lab grid lines inside panel
        for gx in range(px0 + 44, px1, 48):
            draw.line([(gx, py0 + 8), (gx, py1 - 8)], fill=(226, 236, 248), width=2)
        for gy in range(py0 + 44, py1, 48):
            draw.line([(px0 + 8, gy), (px1 - 8, gy)], fill=(226, 236, 248), width=2)

        # Chemical title pill on top edge of panel
        chem_name = sc.get("badge_text") or sc.get("chemical_name") or hero.get("name") or "STRUKTUR KIMIA"
        chem_formula = sc.get("formula") or hero.get("formula") or ""
        draw_tilted_pill_badge(img, W // 2, py0, chem_name, bg_rgb=(250, 204, 21), angle_deg=-1.5, font_size=34)
        if chem_formula:
            draw_outlined_text(draw, (W // 2, py0 + 62), str(chem_formula)[:28], get_font(28, bold=True), fill=(30, 58, 138), stroke_color=(255, 255, 255), stroke_w=4)

        # Draw REAL intricate molecular / chemical structure in center of panel!
        mcx, mcy = W // 2, 555 + math.sin(t_local * 3.0) * 6
        mol_col = hex_to_rgb(sc.get("molecule_color"), hero_color)
        groups = sc.get("functional_groups") or ["-OH", "-OH", "-OH", "O", "-OH", "-OH"]
        if isinstance(groups, str):
            groups = [g.strip() for g in groups.split(",") if g.strip()]
        groups = [str(g).strip()[:6] for g in groups] or ["-OH"] * 6

        # Multi-ring polyphenol / organic chemical backbone (center ring + 3 surrounding aromatic rings!)
        ring_r = 74
        ring_centers = [
            (mcx, mcy),
            (mcx - 142, mcy - 76),
            (mcx + 142, mcy - 76),
            (mcx, mcy + 150),
        ]
        # Covalent ester/ether bridges
        for rcx, rcy in ring_centers[1:]:
            draw.line([(mcx, mcy), (rcx, rcy)], fill=INK, width=9)
            # Oxygen bridge atom in middle
            bx, by = (mcx + rcx) / 2, (mcy + rcy) / 2
            draw.ellipse((bx - 20, by - 20, bx + 20, by + 20), fill=(254, 202, 202), outline=INK, width=4)
            draw.text((bx, by), "O", font=get_font(20, True), fill=INK, anchor="mm")

        # Draw the 4 aromatic hexagonal rings with double bonds
        rot_w = math.sin(t_local * 1.4) * 3.5
        for idx_r, (rcx, rcy) in enumerate(ring_centers):
            col_r = mol_col if idx_r == 0 else lighten(mol_col, 24)
            draw_hexagon(draw, rcx, rcy, ring_r if idx_r == 0 else 64, col_r, INK, 7, double_bonds=(idx_r > 0), rot_deg=rot_w)

        # Cute face on the central molecular ring so it stays recognizable!
        draw_face(draw, mcx, mcy, 54, emotion=emo, t_sec=t_local)

        # Functional group nodes around outer rings (pulsing active binding sites!)
        node_anchors = [
            (mcx - 228, mcy - 122, ring_centers[1]),
            (mcx - 216, mcy - 22,  ring_centers[1]),
            (mcx + 228, mcy - 122, ring_centers[2]),
            (mcx + 216, mcy - 22,  ring_centers[2]),
            (mcx - 94,  mcy + 196, ring_centers[3]),
            (mcx + 94,  mcy + 196, ring_centers[3]),
        ]
        nf = get_font(18, bold=True)
        for idx_n, (nx, ny, (ax, ay)) in enumerate(node_anchors):
            g_lbl = groups[idx_n % len(groups)]
            pulse_r = 26 + int(3 * math.sin(t_local * 5.0 + idx_n))
            draw.line([(ax, ay), (nx, ny)], fill=INK, width=6)
            node_col = (254, 240, 138) if "OH" in g_lbl.upper() else (186, 230, 253)
            draw.ellipse((nx - pulse_r, ny - pulse_r, nx + pulse_r, ny + pulse_r), fill=node_col, outline=INK, width=4)
            draw.text((nx, ny), g_lbl, font=nf, fill=INK, anchor="mm")

        # 3 Animated Callout Labels pointing straight to parts of the molecule!
        callouts = sc.get("callouts") or ["Cincin Aromatik", "Gugus Aktif (-OH)", "Situs Pengikat"]
        callout_coords = [
            ((205, 312), (mcx - 142, mcy - 110)),
            ((515, 366), (mcx + 220, mcy - 120)),
            ((510, 848), (mcx + 94,  mcy + 196)),
        ]
        cf = get_font(19, bold=True)
        for i_c, txt_c in enumerate(callouts[:3]):
            reveal = ease_out_back(clamp((t_local - i_c * 0.45) / 0.4, 0.0, 1.0))
            if reveal <= 0.1:
                continue
            (lx, ly), (tx, ty) = callout_coords[i_c]
            label_s = str(txt_c).strip().upper()[:18]
            bb = draw.textbbox((0, 0), label_s, font=cf)
            lw, lh = bb[2] - bb[0], bb[3] - bb[1]
            lx = int(clamp(lx, px0 + lw / 2 + 24, px1 - lw / 2 - 24))
            draw.line([(lx, ly), (tx, ty)], fill=(220, 38, 38), width=5)
            draw.ellipse((tx - 8, ty - 8, tx + 8, ty + 8), fill=(220, 38, 38), outline=INK, width=2)
            draw.rounded_rectangle((lx - lw / 2 - 14, ly - lh / 2 - 9, lx + lw / 2 + 14, ly + lh / 2 + 9), radius=12, fill=(30, 41, 59), outline=(250, 204, 21), width=4)
            draw.text((lx, ly), label_s, font=cf, fill=(255, 255, 255), anchor="mm")

    # ------------------------------------------------------------------
    # TIPE 4: PATHWAY_FLOW (Perjalanan di dalam organ/saluran tubuh, persis 0:05-0:08 video_2.mp4)
    # ------------------------------------------------------------------
    elif st == "pathway_flow":
        env = str(sc.get("pathway_type") or "blood_vessel").lower()
        # Cross-section biological tube/environment
        if "gut" in env or "digest" in env or "usus" in env or "villi" in env:
            # Warm pink intestinal lumen with animated undulating villi walls!
            draw.rectangle((0, 0, W, H), fill=(244, 152, 168))
            draw.rectangle((0, 300, W, 880), fill=(255, 232, 214))
            # Top & bottom intestinal villi bumps
            for x in range(-40, W + 80, 76):
                draw.ellipse((x, 220, x + 76, 365), fill=(244, 152, 168), outline=INK, width=6)
                draw.ellipse((x, 815, x + 76, 960), fill=(244, 152, 168), outline=INK, width=6)
            draw.rectangle((0, 0, W, 285), fill=(244, 152, 168))
            draw.rectangle((0, 895, W, H), fill=(244, 152, 168))
            # Epithelial cell nuclei dots
            for x in range(18, W, 76):
                draw.ellipse((x + 12, 255, x + 28, 271), fill=(190, 62, 92))
                draw.ellipse((x + 12, 910, x + 28, 926), fill=(190, 62, 92))
            lane_y = 590
        elif "tooth" in env or "enamel" in env or "gigi" in env:
            # Layered tooth cross-section: Enamel -> Dentin -> Pulp
            draw.rectangle((0, 0, W, 430), fill=(186, 230, 253))  # Oral cavity
            draw.rectangle((0, 430, W, 620), fill=(248, 250, 252), outline=INK, width=7)  # Enamel
            draw.rectangle((0, 620, W, 840), fill=(254, 240, 178), outline=INK, width=7)  # Dentin
            draw.rectangle((0, 840, W, H), fill=(251, 113, 133), outline=INK, width=7)  # Pulp
            for ly, lbl in [(465, "ENAMEL"), (655, "DENTIN"), (875, "PULPA SARAF")]:
                draw_outlined_text(draw, (118, ly), lbl, get_font(22, True), fill=(30, 41, 59), stroke_color=(255, 255, 255), stroke_w=4)
            lane_y = 370
        elif "nerve" in env or "synapse" in env or "brain" in env:
            draw.rectangle((0, 0, W, H), fill=(30, 27, 75))
            # Glowing neural axon pathway
            draw.rectangle((0, 430, W, 750), fill=(67, 56, 202), outline=INK, width=7)
            for mx in range(40, W, 160):
                draw.rounded_rectangle((mx, 395, mx + 125, 455), radius=24, fill=(165, 180, 252), outline=INK, width=6)
                draw.rounded_rectangle((mx, 725, mx + 125, 785), radius=24, fill=(165, 180, 252), outline=INK, width=6)
            lane_y = 590
        else:
            # Default: Blood Vessel cross-section (crimson plasma + endothelial walls + moving mini RBCs!)
            draw.rectangle((0, 0, W, H), fill=(153, 27, 27))
            draw.rectangle((0, 330, W, 860), fill=(220, 38, 38), outline=INK, width=7)
            # Endothelial cells lining top & bottom
            for x in range(0, W, 120):
                draw.rounded_rectangle((x, 285, x + 116, 345), radius=18, fill=(248, 113, 113), outline=INK, width=5)
                draw.rounded_rectangle((x, 845, x + 116, 905), radius=18, fill=(248, 113, 113), outline=INK, width=5)
            lane_y = 595

        # Animated speed/flow lines moving across the tube
        for i in range(8):
            fx = int((i * 130 + t_local * 210) % (W + 120) - 60)
            fy = lane_y - 160 + (i % 5) * 80
            draw.line([(fx, fy), (fx + 52, fy)], fill=(255, 255, 255), width=5)

        # Companion particles flowing in background
        for i in range(4):
            px = int((i * 210 + t_local * 140) % (W + 140) - 70)
            py = lane_y - 115 + (i % 3) * 115
            draw.ellipse((px - 22, py - 22, px + 22, py + 22), fill=lighten(hero_color, 45), outline=INK, width=4)

        # Hero character actively traveling left-to-right with bouncy motion!
        hx = int(150 + progress * (W - 300))
        hy = int(lane_y + math.sin(t_local * 7.0) * 20)
        draw_entity(draw, hx, hy, 112, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)

        # Location badge at top (e.g. "USUS HALUS (DUODENUM)" / "PEMBULUH DARAH")
        loc_badge = sc.get("badge_text") or sc.get("location_label") or "JALUR TUBUH"
        draw_tilted_pill_badge(img, W // 2, 165, loc_badge, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=34)

    # ------------------------------------------------------------------
    # TIPE 5: FLOWCHART_STEPS (Persis 0:11 & 0:37 video_2.mp4: [KOTAK 1] > [KOTAK 2] > [KOTAK 3])
    # ------------------------------------------------------------------
    elif st == "flowchart_steps":
        draw_sunburst(draw, W // 2, H // 2 - 40, 24, t_local * 12.0, c1, c2)
        steps = sc.get("steps") or [
            {"label": "MASUK", "icon": "food"},
            {"label": "IKAT", "icon": "molecule"},
            {"label": "TERBLOKIR", "icon": "lock"},
        ]
        steps = steps[:4]
        n = max(2, len(steps))
        box_s = 136 if n <= 3 else 124
        gap = 56 if n <= 3 else 36
        total_w = n * box_s + (n - 1) * gap
        start_x = (W - total_w) // 2
        box_y = 325

        lf = get_font(24 if n <= 3 else 20, bold=True)
        for i, stp in enumerate(steps):
            pop = ease_out_back(clamp((t_local - i * 0.32) / 0.35, 0.0, 1.0))
            if pop <= 0.05:
                continue
            bx = start_x + i * (box_s + gap) + box_s // 2
            by = box_y + box_s // 2
            hs = int((box_s / 2) * pop)

            # Shadow + crisp white rounded card
            draw.rounded_rectangle((bx - hs + 6, by - hs + 8, bx + hs + 6, by + hs + 8), radius=22, fill=INK)
            draw.rounded_rectangle((bx - hs, by - hs, bx + hs, by + hs), radius=22, fill=(255, 255, 255), outline=INK, width=7)
            draw_mini_icon(draw, bx, by, max(16, int(hs * 0.72)), icon_name=stp.get("icon", "molecule"), accent=hero_color)

            # Label underneath each box
            lbl = str(stp.get("label") or f"TAHAP {i+1}").strip().upper()[:13]
            draw_outlined_text(draw, (bx, box_y + box_s + 36), lbl, lf, fill=(255, 255, 255), stroke_w=5)

            # Yellow triangle arrow between boxes
            if i < n - 1:
                ax = start_x + (i + 1) * box_s + i * gap + gap // 2
                tri = [(ax - 12, by - 16), (ax + 14, by), (ax - 12, by + 16)]
                draw.polygon(tri, fill=(250, 204, 21), outline=INK, width=4)

        # Optional tilted term pill in middle (like KONDENSASI)
        if sc.get("badge_text"):
            draw_tilted_pill_badge(img, W // 2, 575, sc["badge_text"], bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=36)

        # Expressive hero reacting below (exact 0:11 & 0:37 composition!)
        bob = math.sin(t_local * 6.5) * 10
        draw_entity(draw, W // 2, 780 + bob, 118, shape=hero_shape, color=hero_color, emotion=emo, t_sec=t_local)

    # ------------------------------------------------------------------
    # TIPE 6: INTERACTION_MECHANISM (Aksi Biokimia Nyata: Kelasi/Tangkap, Blokir Membran, Gabung, Pisah!)
    # ------------------------------------------------------------------
    elif st == "interaction_mechanism":
        mode = str(sc.get("interaction_mode") or "trap_bind").lower()
        draw_sunburst(draw, W // 2, 560, 24, t_local * 10.0, c1, c2)

        ant_shape = sc.get("partner_shape") or "polyphenol"
        ant_color = hex_to_rgb(sc.get("partner_color"), (217, 119, 6))
        ant_label = sc.get("partner_label") or "SENYAWA"

        if "barrier" in mode or "block" in mode or "wall" in mode:
            # Membrane / Intestinal wall gate with pores — bulky complex bounces off!
            wall_y = 665
            draw.rectangle((0, wall_y, W, H), fill=(244, 152, 168), outline=INK, width=7)
            # Small absorption pore channel in center
            draw.rectangle((W // 2 - 48, wall_y - 4, W // 2 + 48, wall_y + 150), fill=(255, 241, 242), outline=INK, width=6)
            draw_outlined_text(draw, (W // 2, wall_y + 185), str(sc.get("barrier_label") or "PINTU SERAP SEL").upper()[:22], get_font(26, True), fill=(255, 255, 255), stroke_w=5)

            # Bulky bound complex tries to enter pore and bounces back!
            bounce = abs(math.sin(t_local * 4.5)) * 75
            cy_b = wall_y - 135 - bounce
            draw_entity(draw, W // 2 - 58, cy_b, 86, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, W // 2 + 58, cy_b, 84, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock", t_sec=t_local, with_arms=False)
            # Red X impact badge when bouncing
            if bounce < 25:
                draw_outlined_text(draw, (W // 2, wall_y - 12), "X", get_font(78, True), fill=(239, 68, 68), stroke_w=8)
            draw_tilted_pill_badge(img, W // 2, 200, sc.get("badge_text") or "TERLALU BESAR!", bg_rgb=(250, 204, 21), angle_deg=-2.5, font_size=38)

        elif "separate" in mode or "filter" in mode:
            # Exact 0:22-0:25 of video_2.mp4: hero rises across dashed line while companions stay below!
            draw_sky_bg(img, draw, t_local, show_sun=True)
            draw.rectangle((0, 740, W, H), fill=c1, outline=INK, width=7)
            # Dashed threshold line
            for dx in range(20, W - 20, 44):
                draw.line([(dx, 560), (dx + 24, 560)], fill=(255, 255, 255), width=6)
            # Hero rising upward
            hy = int(680 - ease_out_cubic(progress) * 320)
            draw_entity(draw, W // 2, hy, 102, shape=hero_shape, color=hero_color, label=hero_label, emotion="happy", t_sec=t_local)
            # Left-behind companions at bottom surface
            comps = sc.get("left_behind") or [ant_label, "RESIDU"]
            positions = [165, 555] if len(comps) <= 2 else [145, 360, 575]
            for idx_cp, (px, clbl) in enumerate(zip(positions, comps[:3])):
                draw_entity(draw, px, 745 + math.sin(t_local * 4 + idx_cp) * 6, 56, shape=ant_shape, color=ant_color, label=str(clbl)[:10], emotion="shock", t_sec=t_local, with_arms=False)
            if sc.get("badge_text"):
                draw_tilted_pill_badge(img, W // 2, 165, sc["badge_text"], bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=34)

        elif "merge" in mode or "combine" in mode:
            # Exact 0:42-0:48 of video_2.mp4: two entities collide and merge with shockwave rings!
            if progress < 0.55:
                p = ease_out_cubic(progress / 0.55)
                dx = int(170 * (1.0 - p))
                draw_entity(draw, W // 2 - dx - 40, 585, 92, shape=hero_shape, color=hero_color, label=hero_label, emotion="happy", t_sec=t_local)
                draw_entity(draw, W // 2 + dx + 40, 585, 86, shape=ant_shape, color=ant_color, label=ant_label, emotion="excited", t_sec=t_local)
            else:
                p2 = clamp((progress - 0.55) / 0.45, 0.0, 1.0)
                ring_r = int(110 + p2 * 240)
                draw.ellipse((W // 2 - ring_r, 585 - ring_r, W // 2 + ring_r, 585 + ring_r), outline=(255, 255, 255), width=6)
                scale_m = 1.0 + 0.28 * ease_out_back(p2)
                draw_entity(draw, W // 2, 585, int(120 * scale_m), shape=hero_shape, color=hero_color, label=sc.get("result_label") or hero_label, emotion="excited", t_sec=t_local)
            if sc.get("badge_text"):
                draw_tilted_pill_badge(img, W // 2, 230, sc["badge_text"], bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)

        else:
            # Default: TRAP_BIND (e.g., Tannin polyphenol clamping onto Iron Fe2+ with chemical bond links!)
            p_move = ease_out_cubic(clamp(progress / 0.55, 0.0, 1.0))
            sep = int(195 - p_move * 105)  # Moves close together and binds!
            hx_l = W // 2 - sep
            hx_r = W // 2 + sep
            cy_m = 585 + math.sin(t_local * 5.0) * 10

            # Bond beams / chemical clamp appearing once close
            if p_move > 0.72:
                for off_y in (-28, 0, 28):
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=(250, 204, 21), width=12)
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=INK, width=5)

            draw_entity(draw, hx_l, cy_m, 102, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, hx_r, cy_m, 94, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock" if p_move > 0.7 else "sweat", t_sec=t_local, with_arms=False)

            if p_move > 0.75:
                # Padlock / Bond badge right in center!
                draw_mini_icon(draw, W // 2, cy_m - 125, 44, icon_name="lock", accent=hero_color)
            draw_tilted_pill_badge(img, W // 2, 225, sc.get("badge_text") or "IKATAN KELASI!", bg_rgb=(250, 204, 21), angle_deg=-2.2, font_size=40)

    # ------------------------------------------------------------------
    # TIPE 7: TERM_SPOTLIGHT (Persis 0:20, 0:48, 1:00 video_2.mp4: Diagram Kotak + Banner Kuning + Maskot!)
    # ------------------------------------------------------------------
    elif st == "term_spotlight":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 14.0, c1, c2)

        # Top framed animated mini-diagram box (exact 0:20 & 1:00 composition!)
        bx0, by0, bx1, by1 = 92, 165, W - 92, 465
        draw.rounded_rectangle((bx0 + 8, by0 + 10, bx1 + 8, by1 + 10), radius=24, fill=INK)
        draw.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(224, 244, 255), outline=INK, width=7)

        # Mini animated visual inside box: A + B -> C or rising/falling reaction waves
        diag_a = sc.get("diagram_left") or hero_label or "A"
        diag_b = sc.get("diagram_right") or sc.get("partner_label") or "B"
        draw_mini_icon(draw, bx0 + 112, (by0 + by1) // 2 - 12, 54, icon_name=sc.get("icon_left", "molecule"), accent=hero_color)
        draw_outlined_text(draw, (bx0 + 112, by1 - 36), str(diag_a).upper()[:12], get_font(20, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=3)

        # Animated arrow in center of mini-diagram
        ax_shift = math.sin(t_local * 7.0) * 8
        draw_cartoon_arrow(draw, W // 2 - 58 + ax_shift, (by0 + by1) // 2 - 12, W // 2 + 58 + ax_shift, (by0 + by1) // 2 - 12, fill=(250, 204, 21), shaft_w=18, head_w=42, head_len=34)

        draw_mini_icon(draw, bx1 - 112, (by0 + by1) // 2 - 12, 54, icon_name=sc.get("icon_right", "lock"), accent=c1)
        draw_outlined_text(draw, (bx1 - 112, by1 - 36), str(diag_b).upper()[:12], get_font(20, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=3)

        # Iconic huge tilted yellow term pill!
        pop = ease_out_back(clamp(t_local / 0.40, 0.0, 1.0))
        term_txt = sc.get("badge_text") or sc.get("term") or "MEKANISME"
        draw_tilted_pill_badge(img, W // 2, 565, term_txt, bg_rgb=(250, 204, 21), angle_deg=-2.6, font_size=46, scale=pop)

        # Expressive hero cheering below
        bob = math.sin(t_local * 7.0) * 12
        draw_entity(draw, W // 2, 795 + bob, 118, shape=hero_shape, color=hero_color, emotion=emo or "excited", t_sec=t_local)

    # ------------------------------------------------------------------
    # TIPE 8: GAUGE_SHIFT (Persis 0:28 video_2.mp4: Termometer/Meteran + Panah Kuning + Maskot!)
    # ------------------------------------------------------------------
    elif st == "gauge_shift":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 9.0, c1, c2)
        direction = str(sc.get("direction") or "down").lower()
        going_up = direction in ("up", "naik", "increase", "high")

        # Animated vertical scientific meter / thermometer on left
        gx = 152
        gy_top, gy_bot = 310, 810
        # Tube
        draw.rounded_rectangle((gx - 28, gy_top, gx + 28, gy_bot), radius=28, fill=(248, 250, 252), outline=INK, width=7)
        # Animated fill level
        start_lvl = 0.22 if going_up else 0.86
        end_lvl = 0.88 if going_up else 0.24
        cur_lvl = start_lvl + (end_lvl - start_lvl) * ease_out_cubic(progress)
        fill_y = int(gy_bot - (gy_bot - gy_top - 40) * cur_lvl)
        fill_col = (239, 68, 68) if going_up else (59, 130, 246)
        draw.rounded_rectangle((gx - 18, fill_y, gx + 18, gy_bot - 6), radius=16, fill=fill_col)
        # Bottom bulb
        draw.ellipse((gx - 48, gy_bot - 42, gx + 48, gy_bot + 54), fill=fill_col, outline=INK, width=7)
        # Scale tick marks
        for ty in range(gy_top + 45, gy_bot - 50, 55):
            draw.line([(gx + 28, ty), (gx + 46, ty)], fill=INK, width=5)

        # Big animated yellow arrow on right (exact 0:28 of video_2.mp4!)
        arr_x = W - 118
        if going_up:
            draw_cartoon_arrow(draw, arr_x, 825, arr_x, 340, fill=(250, 204, 21), shaft_w=26, head_w=64, head_len=54)
        else:
            draw_cartoon_arrow(draw, arr_x, 340, arr_x, 825, fill=(250, 204, 21), shaft_w=26, head_w=64, head_len=54)

        # Tilted yellow badge at top
        draw_tilted_pill_badge(img, W // 2 + 20, 205, sc.get("badge_text") or ("MAKIN TINGGI" if going_up else "TURUN DRASTIS"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=40)

        # Live percentage/value label next to hero
        val_lbl = sc.get("meter_label") or ""
        if val_lbl:
            draw_outlined_text(draw, (W // 2 + 20, 325), str(val_lbl).upper()[:20], get_font(34, True), fill=(255, 255, 255), stroke_w=6)

        # Hero reacting in center
        bob = math.sin(t_local * 8.0) * 10
        draw_entity(draw, W // 2 + 12, 600 + bob, 118, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo or "sweat", t_sec=t_local)

    # ------------------------------------------------------------------
    # TIPE 9: BIG_STAT_IMPACT (Persis 0:51 video_2.mp4: Angka Raksasa + Maskot Scaling!)
    # ------------------------------------------------------------------
    elif st == "big_stat_impact":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 14.0, c1, c2)
        stat_num = str(sc.get("stat_number") or "60%").strip().upper()[:14]
        stat_sub = str(sc.get("stat_label") or "EFEK KLINIS").strip().upper()[:24]

        pop = ease_out_back(clamp(t_local / 0.45, 0.0, 1.0))
        draw_outlined_text(draw, (W // 2, 240), stat_num, get_font(max(44, int(92 * pop)), bold=True), fill=(255, 255, 255), stroke_w=10)
        draw_outlined_text(draw, (W // 2, 330), stat_sub, get_font(38, bold=True), fill=(250, 204, 21), stroke_w=7)

        # Orbiting tiny particles around the hero
        for i in range(8):
            a = math.radians(t_local * 55 + i * 45)
            ox = W // 2 + 215 * math.cos(a)
            oy = 665 + 165 * math.sin(a)
            draw.ellipse((ox - 14, oy - 14, ox + 14, oy + 14), fill=(250, 204, 21), outline=INK, width=4)

        draw_entity(draw, W // 2, 665, int(142 * (0.92 + 0.14 * pop)), shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)

    # ------------------------------------------------------------------
    # TIPE 10: OUTRO_PUNCHLINE (Persis 1:02 video_2.mp4: Penutup Kocak/Praktis + Karakter Konsisten!)
    # ------------------------------------------------------------------
    else:
        draw_sky_bg(img, draw, t_local, show_sun=True)
        # Clean clinic/room backdrop
        draw.rectangle((0, 440, W, 940), fill=(246, 224, 186), outline=INK, width=7)
        draw.rectangle((0, 940, W, H), fill=(182, 134, 86), outline=INK, width=7)

        # Same consistent human character on right!
        draw_consistent_human(
            draw,
            cx=505,
            cy=715,
            scale=1.18,
            emotion="happy",
            is_doctor=True,
            shirt_rgb=prodi_meta["shirt_color"],
            t_sec=t_local,
        )
        # Comic exclamation mark !! (exact 1:02 of video_2.mp4!)
        draw_outlined_text(draw, (635, 535 + math.sin(t_local * 8) * 6), "!!", get_font(62, True), fill=(250, 204, 21), stroke_w=8)

        # Mascot cheering on left
        draw_entity(draw, 220, 725 + math.sin(t_local * 6) * 10, 112, shape=hero_shape, color=hero_color, label=hero_label, emotion="excited", t_sec=t_local)

        # Crisp actionable takeaway pill at top!
        tip = sc.get("badge_text") or "INGAT INI YA!"
        draw_tilted_pill_badge(img, W // 2, 235, tip, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=42)
        if sc.get("sub_text"):
            draw_outlined_text(draw, (W // 2, 332), str(sc["sub_text"]).upper()[:32], get_font(28, True), fill=(255, 255, 255), stroke_w=6)

    # Subtle bottom dark gradient ONLY in the very bottom strip for razor-sharp subtitle contrast
    # (Fast direct strip drawing)
    return img


# ==============================================================================
# 4. BANK API GEMINI, TTS 3-LAPIS, SUBTITLE KARAOKE KUNING & RENDER PIPE FFmpeg
# ==============================================================================

def parse_api_keys():
    raw = (os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not raw:
        raise RuntimeError("Secret GEMINI_API_KEYS belum diatur di GitHub Secrets!")
    if raw.startswith("["):
        try:
            items = json.loads(raw)
            keys = [str(k).strip().strip('"').strip("'") for k in items if str(k).strip()]
            if keys:
                return keys
        except Exception:
            pass
    parts = re.split(r"[\s,;]+", raw)
    keys = [p.strip().strip('"').strip("'") for p in parts if len(p.strip().strip('"').strip("'")) >= 20]
    if not keys:
        raise RuntimeError("Format GEMINI_API_KEYS tidak valid — tidak ditemukan API key yang terbaca.")
    return keys


def pick_prodi():
    forced = (os.environ.get("FORCE_PRODI") or "").strip().lower()
    if forced in PRODI_META:
        return forced
    wib_hour = (datetime.now(timezone.utc).hour + 7) % 24
    if 9 <= wib_hour <= 11:
        return "kedokteran-gigi"
    if 15 <= wib_hour <= 17:
        return "kedokteran-hewan"
    return "kedokteran"


def init_firestore():
    raw_sa = (os.environ.get("FIREBASE_SERVICE_ACCOUNT") or "").strip()
    if not raw_sa:
        raise RuntimeError("Secret FIREBASE_SERVICE_ACCOUNT belum diatur di GitHub Secrets!")
    cred = credentials.Certificate(json.loads(raw_sa))
    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred)
    return firestore.client()


def http_json(url, payload=None, headers=None, method="POST", timeout=60):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if payload is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw.strip() else {})


def ensure_github_release(repo: str, token: str, tag: str) -> dict:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "LentiformReelsBot/4.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    get_url = f"https://api.github.com/repos/{repo}/releases/tags/{urllib.parse.quote(tag)}"
    try:
        _, rel = http_json(get_url, payload=None, headers=headers, method="GET", timeout=30)
        return rel
    except urllib.error.HTTPError as err:
        if err.code != 404:
            body = err.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Gagal membaca GitHub Release ({err.code}): {body}")

    create_url = f"https://api.github.com/repos/{repo}/releases"
    payload = {
        "tag_name": tag,
        "name": f"Lentiform Reels Media ({tag})",
        "body": "Penyimpanan otomatis video MP4 & thumbnail untuk Lentiform Reels.",
        "draft": False,
        "prerelease": False,
    }
    _, rel = http_json(create_url, payload=payload, headers=headers, method="POST", timeout=30)
    return rel


def upload_github_asset(repo: str, token: str, release_id: int, file_path: Path, content_type: str) -> str:
    asset_name = file_path.name
    upload_url = (
        f"https://uploads.github.com/repos/{repo}/releases/{release_id}/assets"
        f"?name={urllib.parse.quote(asset_name)}"
    )
    data = file_path.read_bytes()
    req = urllib.request.Request(upload_url, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", content_type)
    req.add_header("User-Agent", "LentiformReelsBot/4.0")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        dl_url = res.get("browser_download_url")
        if not dl_url:
            raise RuntimeError("GitHub tidak mengembalikan browser_download_url.")
        return dl_url


def discover_available_models(api_key: str) -> list:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote(api_key)}&pageSize=50"
    try:
        _, data = http_json(url, payload=None, method="GET", timeout=20)
        found = []
        for m in data.get("models") or []:
            methods = m.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            name = str(m.get("name") or "").replace("models/", "")
            low = name.lower()
            if not low.startswith("gemini-"):
                continue
            if any(skip in low for skip in ["embedding", "tts", "image", "audio", "live", "vision", "aqa", "robotics", "computer-use", "deep-research"]):
                continue
            found.append(name)
        found.sort(key=lambda s: (0 if "flash" in s else (1 if "hydrogen" in s or "helium" in s else 2), s))
        return found[:8]
    except Exception:
        return []


def extract_json_text(data: dict) -> dict:
    parts = data["candidates"][0]["content"]["parts"]
    text = ""
    for part in parts:
        if isinstance(part, dict) and part.get("text") and not part.get("thought"):
            text += part["text"]
    if not text:
        text = parts[0].get("text", "")
    cleaned = re.sub(r"^```json\s*|\s*```$", "", text.strip(), flags=re.I)
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        cleaned = m.group(0)
    return json.loads(cleaned)


def call_gemini_bank(keys, prompt):
    start = random.randrange(len(keys))
    errors_seen = []

    for ki in range(len(keys)):
        key_num = (start + ki) % len(keys) + 1
        key = keys[(start + ki) % len(keys)]

        model_queue = list(GEMINI_MODELS)
        discovered_done = False
        idx = 0

        while idx < len(model_queue):
            model = model_queue[idx]
            idx += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.75,
                    "responseMimeType": "application/json",
                },
            }
            try:
                status, data = http_json(url, payload, timeout=75)
                if status != 200:
                    errors_seen.append(f"Key#{key_num} {model}: HTTP {status}")
                    continue
                result = extract_json_text(data)
                print(f"   -> Storyboard vektor berhasil dibuat memakai Key#{key_num} ({model})")
                return result
            except urllib.error.HTTPError as err:
                body = ""
                try:
                    body = err.read().decode("utf-8", errors="ignore")[:180].replace("\n", " ")
                except Exception:
                    pass
                msg = f"Key#{key_num} {model}: HTTP {err.code} {body}".strip()
                errors_seen.append(msg)
                print(f"[WARN] {msg}")
                if err.code == 403 or "API_KEY_INVALID" in body or "API key not valid" in body:
                    break
                if err.code == 404 and not discovered_done:
                    discovered_done = True
                    extra = [m for m in discover_available_models(key) if m not in model_queue]
                    if extra:
                        print(f"   -> Auto-discover model aktif: {', '.join(extra[:5])}")
                        model_queue.extend(extra)
                continue
            except Exception as exc:
                msg = f"Key#{key_num} {model}: {exc}"
                errors_seen.append(msg)
                print(f"[WARN] {msg}")
                continue

    summary = " | ".join(errors_seen[-4:]) if errors_seen else "Tidak ada key aktif"
    raise RuntimeError(f"Semua key Bank API Gemini gagal: {summary}")


def save_gemini_audio_to_mp3(raw_audio: bytes, mime_type: str, mp3_path: Path):
    wav_path = mp3_path.with_suffix(".wav")
    if raw_audio[:4] == b"RIFF":
        wav_path.write_bytes(raw_audio)
    else:
        rate = 24000
        m = re.search(r"rate=(\d+)", str(mime_type or ""))
        if m:
            rate = int(m.group(1))
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(raw_audio)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-i", str(wav_path),
        "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        str(mp3_path),
    ], check=True)
    try:
        wav_path.unlink(missing_ok=True)
    except Exception:
        pass


def synth_via_gemini_tts(keys, text: str, voice_name: str, mp3_path: Path):
    start = random.randrange(len(keys))
    for ki in range(len(keys)):
        key_num = (start + ki) % len(keys) + 1
        key = keys[(start + ki) % len(keys)]

        for model in GEMINI_TTS_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}"
            voice_configs = [
                {"prebuiltVoiceConfig": {"voiceName": voice_name}},
                {"voice": voice_name},
            ]
            for vcfg in voice_configs:
                payload = {
                    "contents": [{"role": "user", "parts": [{"text": text}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": vcfg},
                    },
                }
                try:
                    status, data = http_json(url, payload, timeout=75)
                    if status != 200:
                        continue
                    parts = (((data.get("candidates") or [{}])[0]).get("content") or {}).get("parts") or []
                    for p in parts:
                        inline = p.get("inlineData") or p.get("inline_data")
                        if inline and inline.get("data"):
                            raw_bytes = base64.b64decode(inline["data"])
                            if len(raw_bytes) > 1000:
                                mime = inline.get("mimeType") or inline.get("mime_type") or ""
                                save_gemini_audio_to_mp3(raw_bytes, mime, mp3_path)
                                return f"gemini-tts:{model}:{voice_name}"
                except urllib.error.HTTPError as err:
                    body = ""
                    try:
                        body = err.read().decode("utf-8", errors="ignore")[:160].replace("\n", " ")
                    except Exception:
                        pass
                    print(f"[WARN] Gemini TTS Key#{key_num} {model}: HTTP {err.code} {body}")
                    if err.code == 400 and ("voice" in body.lower() or "prebuilt" in body.lower()):
                        continue
                    if err.code in (403, 429):
                        break
                    break
                except Exception as exc:
                    print(f"[WARN] Gemini TTS Key#{key_num} {model}: {exc}")
                    break
    return None


async def synth_via_edge_tts(text: str, edge_voices: list, mp3_path: Path):
    for v in edge_voices:
        for attempt in range(2):
            try:
                communicate = edge_tts.Communicate(text=text, voice=v, rate="+8%")
                word_events = []
                with open(mp3_path, "wb") as audio_file:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            audio_file.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            word_events.append({
                                "offset": chunk["offset"] / 10_000_000.0,
                                "duration": chunk["duration"] / 10_000_000.0,
                                "text": chunk["text"],
                            })
                if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                    return f"edge-tts:{v}", word_events
            except Exception as exc:
                print(f"[WARN] Edge TTS {v} attempt {attempt + 1} gagal: {exc}")
                await asyncio.sleep(1.5)
    return None, []


def synth_via_google_http_tts(text: str, mp3_path: Path):
    raw_parts = re.split(r"(?<=[.!?,;])\s+", text.strip())
    chunks = []
    cur = ""
    for p in raw_parts:
        if len(cur) + len(p) + 1 <= 175:
            cur = f"{cur} {p}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = p[:175]
    if cur:
        chunks.append(cur)

    seg_files = []
    for i, ch in enumerate(chunks):
        q = urllib.parse.quote(ch)
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=id&client=tw-ob&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        seg = mp3_path.with_name(f"{mp3_path.stem}_seg{i}.mp3")
        with urllib.request.urlopen(req, timeout=30) as resp:
            seg.write_bytes(resp.read())
        seg_files.append(seg)

    if len(seg_files) == 1:
        seg_files[0].replace(mp3_path)
    else:
        lst = mp3_path.with_suffix(".txt")
        lst.write_text("\n".join(f"file '{s.resolve()}'" for s in seg_files), encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "concat", "-safe", "0", "-i", str(lst),
            "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            str(mp3_path),
        ], check=True)
        lst.unlink(missing_ok=True)
        for s in seg_files:
            s.unlink(missing_ok=True)
    return "google-http-tts:id"


async def synth_scene_voice(keys, text: str, gemini_voice: str, edge_voices: list, mp3_path: Path):
    provider = synth_via_gemini_tts(keys, text, gemini_voice, mp3_path)
    if provider:
        return provider, []

    print("[INFO] Gemini TTS sedang penuh, mencoba Edge Neural TTS...")
    provider, words = await synth_via_edge_tts(text, edge_voices, mp3_path)
    if provider:
        return provider, words

    print("[INFO] Edge TTS dibatasi jaringan, memakai Google Indonesian TTS fallback...")
    provider = synth_via_google_http_tts(text, mp3_path)
    return provider, []


def probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(1.6, float(out))


def ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def build_karaoke_ass(scenes_timing, ass_path: Path):
    """
    Subtitle persis gaya @ceritakedukanbukit:
    - HURUF KAPITAL TEBAL, outline hitam tebal, posisi bawah rapi (1 baris / maks 2 baris pendek)
    - Kata yang SEDANG DIUCAPKAN menyala KUNING EMAS (&H0015CCFA&) di dalam frasa putih!
    """
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TikTokSub,DejaVu Sans,42,&H00FFFFFF,&H00FFFFFF,&H00121826,&H96121826,1,0,0,0,100,100,0,0,1,6,2,2,42,42,210,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    cursor = 0.0
    YELLOW = "{\\c&H0015CCFA&}"
    WHITE = "{\\c&H00FFFFFF&}"

    for sc in scenes_timing:
        dur = sc["duration"]
        speech_dur = max(1.0, dur - 0.16)
        raw_words = sc.get("words") or []

        if raw_words:
            # Build timed word list from Edge TTS WordBoundary
            timed = [
                {
                    "w": str(w["text"]).strip().upper(),
                    "t0": cursor + w["offset"],
                    "t1": cursor + w["offset"] + max(0.18, w["duration"]),
                }
                for w in raw_words
                if str(w.get("text") or "").strip()
            ]
        else:
            # Build character-weighted word timings for Gemini Studio TTS
            toks = [t.strip().upper() for t in sc["narration"].split() if t.strip()]
            weights = [max(2, len(t) + (5 if t.endswith((".", "!", "?")) else (2 if t.endswith(",") else 0))) for t in toks]
            total_w = sum(weights) or 1
            timed = []
            tc = cursor + 0.04
            for t, wt in zip(toks, weights):
                dt = speech_dur * (wt / total_w)
                timed.append({"w": t, "t0": tc, "t1": tc + dt})
                tc += dt

        # Group into crisp 3-word phrases; inside each phrase highlight the active word in YELLOW!
        grp_size = 3
        for gi in range(0, len(timed), grp_size):
            grp = timed[gi:gi + grp_size]
            for wi, item in enumerate(grp):
                t_start = item["t0"]
                if wi + 1 < len(grp):
                    t_end = max(t_start + 0.10, grp[wi + 1]["t0"])
                elif gi + grp_size < len(timed):
                    t_end = min(cursor + dur - 0.03, max(item["t1"], timed[gi + grp_size]["t0"]))
                else:
                    t_end = min(cursor + dur - 0.03, max(item["t1"], cursor + dur - 0.05))

                parts = []
                for j, gitem in enumerate(grp):
                    w_esc = ass_escape(gitem["w"])
                    if j == wi:
                        parts.append(f"{YELLOW}{w_esc}{WHITE}")
                    else:
                        parts.append(w_esc)
                phrase = " ".join(parts)
                # Auto-break into 2 balanced lines if total visible chars > 20
                plain_len = sum(len(x["w"]) + 1 for x in grp)
                if plain_len > 21 and len(parts) == 3:
                    phrase = f"{parts[0]} {parts[1]}\\N{parts[2]}"
                lines.append(f"Dialogue: 1,{ass_time(t_start)},{ass_time(t_end)},TikTokSub,,0,0,0,,{phrase}")

        cursor += dur

    ass_path.write_text("\n".join(lines), encoding="utf-8")


def render_vector_mp4(scenes_timing, hero: dict, prodi_meta: dict, work_dir: Path, out_mp4: Path, video_title: str, poster_jpg: Path):
    clip_paths = []
    poster_saved = False

    for idx, sc in enumerate(scenes_timing):
        dur = sc["duration"]
        n_frames = max(30, int(round(dur * FPS)))
        clip_path = work_dir / f"clip_{idx}.mp4"

        # Pipe raw RGB24 frames directly to FFmpeg (super fast, zero temp PNG bloat!)
        cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-i", str(sc["audio_path"]),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(clip_path),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        for fi in range(n_frames):
            t_local = fi / float(FPS)
            frame = render_scene_frame(sc, hero, prodi_meta, t_local, dur, video_title)
            if not poster_saved and idx == 0 and fi == min(n_frames - 1, int(FPS * 1.1)):
                frame.save(poster_jpg, format="JPEG", quality=92)
                poster_saved = True
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg gagal merender adegan {idx + 1} (exit {ret}).")
        clip_paths.append(clip_path)

    if not poster_saved and scenes_timing:
        frame = render_scene_frame(scenes_timing[0], hero, prodi_meta, 0.8, scenes_timing[0]["duration"], video_title)
        frame.save(poster_jpg, format="JPEG", quality=92)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{c.resolve()}'" for c in clip_paths), encoding="utf-8")
    merged_mp4 = work_dir / "merged.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(merged_mp4),
    ], check=True)

    ass_path = work_dir / "subs.ass"
    build_karaoke_ass(scenes_timing, ass_path)
    esc_ass = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-i", str(merged_mp4),
        "-vf", f"ass='{esc_ass}'",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
        "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True)


# ==============================================================================
# 5. PROMPT SUTRADARA STORYBOARD ILMIAH KOMPLEKS (ALA @ceritakedukanbukit)
# ==============================================================================

def build_prompt(prodi_id: str, recent_titles: list):
    meta = PRODI_META[prodi_id]
    titles_txt = "\n".join(f"- {t}" for t in recent_titles[:30]) or "- (Belum ada)"
    return f"""Kamu adalah sutradara animasi sains edukasi 2D bergaya TikTok viral (seperti @ceritakedukanbukit — "Perjalanan Air Hujan") khusus untuk {meta['audience']} di Indonesia.

TUJUAN UTAMA:
Buat 1 video Reels SINGKAT (35-48 detik, 8 adegan cepat) tapi SUPER DETAIL, ILMIAH, KOMPLEKS, dan MUDAH DIPAHAMI dengan cara menjadikan 1 molekul/sel/ion/organ/patogen sebagai TOKOH UTAMA ("Kenalin, ini..."), lalu mengikuti perjalanan & reaksi biokimianya tahap demi tahap dari kehidupan sehari-hari sampai mekanisme molekuler dan kesimpulan klinis!

GAYA NARASI WAJIB:
- Gaya bercerita asyik, akrab, ritme cepat (1 kalimat pendek 9-16 kata per adegan!).
- WAJIB memuat detail ilmiah nyata (nama senyawa, rumus kimia, gugus fungsi seperti -OH/-COOH, ion Fe2+/Ca2+/H+, nama proses biologis nyata seperti Kelasi, Demineralisasi, Vasokonstriksi, Fagositosis, dll.) TETAPI dijelaskan dengan alur sebab-akibat yang gampang dibayangkan!
- ZERO emoji. 100% akurat secara ilmiah.

Judul yang SUDAH ADA (WAJIB pilih topik baru yang benar-benar berbeda):
{titles_txt}

Keluarkan HARUS berupa 1 objek JSON valid persis dengan skema berikut:
{{
  "topic": "Bidang singkat (maks 3 kata)",
  "title": "Judul besar singkat di layar pembuka (maks 36 karakter, contoh: PERJALANAN TANIN & ZAT BESI)",
  "accent": "{meta['accent']}",
  "hero": {{
    "name": "Nama tokoh utama singkat (contoh: ION BESI / ENAMEL / SEL DARAH / DOPAMIN)",
    "symbol": "Simbol pendek di lencana tokoh (maks 8 karakter, contoh: Fe2+ / Ca2+ / RBC / O2 / H+)",
    "formula": "Rumus kimia atau identitas biologis (contoh: Fe2+ (Heme/Non-Heme) atau C76H52O46)",
    "shape": "PILIH SALAH SATU: ion | polyphenol | rbc | wbc | bacteria | virus | neuron | tooth | droplet | pill | heart | brain | cat | dog",
    "color": "Kode hex warna cerah tokoh (contoh: #38BDF8 atau #EF4444 atau #F59E0B)"
  }},
  "scenes": [
    {{
      "scene_type": "PILIH SALAH SATU: everyday_intro | hero_intro | chemical_anatomy | pathway_flow | flowchart_steps | interaction_mechanism | term_spotlight | gauge_shift | big_stat_impact | outro_punchline",
      "palette": "PILIH SALAH SATU: blue | teal | orange | purple | pink | green | red | navy",
      "emotion": "PILIH SALAH SATU: happy | smile | excited | shock | sweat | angry | sad | dizzy",
      "narration": "1-2 kalimat singkat padat Bahasa Indonesia lisan yang mengalir (9-16 kata saja per adegan!)",
      "badge_text": "Teks pendek untuk banner kuning miring (maks 22 karakter, contoh: KELASI TANIN / SERAPAN TURUN / JEDA 1 JAM)",
      "sub_text": "Subteks opsional singkat (maks 26 karakter)",
      "prop_icon": "Khusus everyday_intro: cup | food | tooth | pill | blood | cat | clock",
      "is_doctor": false,
      "chemical_name": "Khusus chemical_anatomy: nama senyawa yang dibedah strukturnya (contoh: SENYAWA TANIN)",
      "formula": "Khusus chemical_anatomy: rumus kimianya (contoh: C76H52O46 • POLIFENOL)",
      "molecule_color": "#D97706",
      "functional_groups": ["-OH", "-OH", "-OH", "-OH", "O", "-OH"],
      "callouts": ["CINCIN FENOL", "GUGUS -OH AKTIF", "PENGIKAT LOGAM"],
      "pathway_type": "Khusus pathway_flow: digestive_villi | blood_vessel | tooth_enamel | nerve_synapse",
      "steps": [
        {{"label": "TAHAP 1", "icon": "cup"}},
        {{"label": "TAHAP 2", "icon": "gut"}},
        {{"label": "TAHAP 3", "icon": "molecule"}},
        {{"label": "TAHAP 4", "icon": "lock"}}
      ],
      "interaction_mode": "Khusus interaction_mechanism: trap_bind | barrier_block | merge_combine | separate_filter",
      "partner_shape": "polyphenol | ion | bacteria | virus | droplet | pill | tooth | rbc",
      "partner_color": "#D97706",
      "partner_label": "TANIN",
      "barrier_label": "PINTU SERAP USUS",
      "left_behind": ["TANIN", "SERAT"],
      "diagram_left": "TANIN",
      "diagram_right": "KOMPLEKS",
      "icon_left": "molecule",
      "icon_right": "lock",
      "direction": "Khusus gauge_shift: up | down",
      "meter_label": "SERAPAN -60%",
      "stat_number": "Khusus big_stat_impact: 60%",
      "stat_label": "ZAT BESI GAGAL DISERAP"
    }}
  ],
  "quiz": {{
    "question": "1 pertanyaan singkat menguji inti mekanisme ilmiah dari video ini",
    "options": ["Pilihan A", "Pilihan B", "Pilihan C"],
    "answerIndex": 1,
    "explanation": "Penjelasan 1 kalimat padat dan akurat mengapa pilihan tersebut benar"
  }}
}}

URUTAN WAJIB 8 ADEGAN (VARIATIF, KOMPLEKS, DAN SERAGAM 1 PAKET!):
1. `everyday_intro`: Kejadian sehari-hari yang langsung bikin penasaran + zoom ke tokoh utama.
2. `hero_intro`: Perkenalan tokoh utama ("Kenalin, ini...") lengkap dengan peran/rumusnya.
3. `pathway_flow`: Perjalanan tokoh masuk ke saluran/jaringan tubuh yang sesuai (`digestive_villi` / `blood_vessel` / `tooth_enamel` / `nerve_synapse`).
4. `chemical_anatomy`: BEDAH STRUKTUR KIMIA / MOLEKUL NYATA (tampilkan cincin kimia, rumus, gugus fungsi `-OH`/`-COOH`/`-NH2`, dan 3 label callout penunjuk bagian molekulnya!).
5. `interaction_mechanism`: Aksi mekanisme biokimianya (`trap_bind`, `barrier_block`, `merge_combine`, atau `separate_filter`) — tunjukkan interaksi nyata antara 2 entitas!
6. `term_spotlight` ATAU `flowchart_steps`: Sebut istilah ilmiah resminya ("Ini disebut...") dengan diagram alur atau kartu banner kuning miring ikonik!
7. `gauge_shift` ATAU `big_stat_impact`: Tunjukkan dampak terukurnya (meteran naik/turun atau angka dampak klinis besar).
8. `outro_punchline`: Penutup praktis & kocak/ngena untuk kehidupan sehari-hari ("Jadi mulai sekarang...").

Catatan: Isi field yang relevan saja untuk tiap `scene_type`, tapi pastikan semua 8 adegan punya `scene_type`, `palette`, `emotion`, dan `narration` yang nyambung mulus dari adegan 1 sampai 8!"""


async def produce_one_reel(db, repo, gh_token, release_id, keys, prodi_id, recent_titles):
    meta = PRODI_META[prodi_id]
    print(f"[STEP 1/5] Menyusun storyboard animasi vektor ilmiah 8 adegan via Bank API Gemini ({meta['label']})...")
    raw = call_gemini_bank(keys, build_prompt(prodi_id, recent_titles))

    scenes_raw = raw.get("scenes") or []
    if len(scenes_raw) < 5:
        raise RuntimeError("Gemini menghasilkan kurang dari 5 adegan storyboard.")
    scenes_raw = scenes_raw[:8]

    accent = raw.get("accent") if re.match(r"^#[0-9A-Fa-f]{6}$", str(raw.get("accent") or "")) else meta["accent"]
    video_title = str(raw.get("title") or meta["label"]).strip()[:60]
    hero = raw.get("hero") or {"name": meta["label"], "symbol": "", "shape": "ion", "color": accent}
    gemini_voice = random.choice(meta["gemini_voices"])
    edge_voices = meta["edge_voices"]
    reel_id = f"reel_{prodi_id.replace('-', '_')}_{int(time.time())}"
    used_voice_label = f"gemini-tts:{gemini_voice}"

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        scenes_timing = []

        for idx, sc in enumerate(scenes_raw):
            narration = str(sc.get("narration") or "").strip()
            if not narration:
                continue

            print(f"[STEP 2/5] Adegan {idx + 1}/{len(scenes_raw)} ({sc.get('scene_type')}): Sintesis suara natural ({gemini_voice})...")
            aud_path = work_dir / f"scene_{idx}.mp3"
            tts_provider, words = await synth_scene_voice(keys, narration, gemini_voice, edge_voices, aud_path)
            used_voice_label = tts_provider
            dur = probe_duration(aud_path) + 0.18
            print(f"   -> Adegan {idx + 1} audio siap: suara={tts_provider}, durasi={dur:.1f} dtk")

            sc_copy = dict(sc)
            sc_copy["narration"] = narration
            sc_copy["audio_path"] = aud_path
            sc_copy["words"] = words
            sc_copy["duration"] = dur
            scenes_timing.append(sc_copy)

        if len(scenes_timing) < 4:
            raise RuntimeError("Adegan valid setelah sintesis suara kurang dari 4.")

        print("[STEP 3/5] Merender animasi vektor 2D 30 FPS + subtitle karaoke putih-kuning via Pillow & FFmpeg...")
        out_mp4 = work_dir / f"{reel_id}.mp4"
        poster_jpg = work_dir / f"{reel_id}_poster.jpg"

        render_vector_mp4(scenes_timing, hero, meta, work_dir, out_mp4, video_title, poster_jpg)
        total_dur = round(sum(s["duration"] for s in scenes_timing), 1)
        mp4_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"   -> Selesai render animasi vektor: {mp4_mb:.2f} MB ({total_dur} detik, {FPS} FPS)")

        print("[STEP 4/5] Mengunggah MP4 & poster thumbnail ke GitHub Releases...")
        video_url = upload_github_asset(repo, gh_token, release_id, out_mp4, "video/mp4")
        poster_url = upload_github_asset(repo, gh_token, release_id, poster_jpg, "image/jpeg")

        q_raw = raw.get("quiz") or {}
        opts = [str(o).strip() for o in (q_raw.get("options") or []) if str(o).strip()][:3]
        quiz = None
        if len(opts) == 3:
            quiz = {
                "question": str(q_raw.get("question") or "").strip()[:180],
                "options": opts,
                "answerIndex": max(0, min(2, int(q_raw.get("answerIndex") or 0))),
                "explanation": str(q_raw.get("explanation") or "").strip()[:240],
            }

        auto_pub = str(os.environ.get("AUTO_PUBLISH", "true")).lower() != "false"
        doc = {
            "id": reel_id,
            "prodiId": prodi_id,
            "prodi": meta["label"],
            "topic": str(raw.get("topic") or meta["label"]).strip()[:52],
            "title": video_title[:110],
            "accent": accent,
            "videoUrl": video_url,
            "posterUrl": poster_url,
            "durationSec": total_dur,
            "voice": used_voice_label,
            "narrationSummary": " ".join(s["narration"] for s in scenes_timing),
            "quiz": quiz,
            "status": "published" if auto_pub else "draft",
            "storage": "github-releases",
            "seriesStyle": "lentiform-vector-2d-v40",
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }

        print("[STEP 5/5] Menyimpan metadata & Mini-Quiz ke Cloud Firestore (`lentiform_reels`)...")
        db.collection("lentiform_reels").document(reel_id).set(doc)
        recent_titles.insert(0, doc["title"])
        print(f"[SUKSES] [{doc['prodi']}] {doc['title']} -> {video_url}")


async def main():
    keys = parse_api_keys()
    db = init_firestore()

    repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
    gh_token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if not repo or not gh_token:
        raise RuntimeError("GITHUB_REPOSITORY / GITHUB_TOKEN tidak tersedia. Jalankan skrip ini melalui GitHub Actions.")

    max_total = int(os.environ.get("MAX_TOTAL_VIDEOS") or "300")
    existing_docs = list(db.collection("lentiform_reels").order_by("createdAt", direction=firestore.Query.DESCENDING).limit(max_total + 1).stream())
    if len(existing_docs) >= max_total:
        print(f"[STOP AMAN] Total koleksi sudah mencapai batas aman {max_total} video. Tidak membuat video baru.")
        return

    recent_titles = [d.to_dict().get("title") for d in existing_docs[:60] if d.to_dict().get("title")]

    month_tag = f"reels-{datetime.now(timezone.utc).strftime('%Y-%m')}"
    rel = ensure_github_release(repo, gh_token, month_tag)
    release_id = int(rel["id"])

    count = max(1, min(5, int(os.environ.get("REELS_COUNT") or "1")))
    forced = (os.environ.get("FORCE_PRODI") or "").strip().lower()
    if forced in PRODI_META:
        batch_plan = [forced] * count
    elif count == 5:
        batch_plan = ["kedokteran", "kedokteran", "kedokteran", "kedokteran-gigi", "kedokteran-hewan"]
    elif count == 1:
        batch_plan = [pick_prodi()]
    else:
        cycle = ["kedokteran", "kedokteran-gigi", "kedokteran-hewan", "kedokteran", "kedokteran"]
        batch_plan = cycle[:count]

    for idx, pid in enumerate(batch_plan):
        print(f"\n=== Memproduksi Video {idx + 1}/{len(batch_plan)} ({PRODI_META[pid]['label']}) ===")
        await produce_one_reel(db, repo, gh_token, release_id, keys, pid, recent_titles)


if __name__ == "__main__":
    asyncio.run(main())
