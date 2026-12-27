#!/usr/bin/env python3
"""
Lentiform Auto Reels Producer — GitHub Releases Edition v4.1 (100% Vector 2D Motion Graphics Engine)
Terinspirasi langsung dari animasi edukasi 2D TikTok (@ceritakedukanbukit — Perjalanan Air Hujan):
- 0% AI RASTER IMAGE GENERATOR (tidak ada panggilan FLUX/Pollinations/Cloudflare -> mustahil kepala hilang atau muka berubah-ubah!)
- 100% ANIMASI VEKTOR 2D 30 FPS (outline hitam tegas, warna datar cerah, latar sunburst berputar, langit berawan, grid sains, template wajah & karakter manusia 100% IDENTIK di semua adegan!)
- BATASAN TOPIK PRODI KETAT:
  * kedokteran        -> MURNI Kedokteran Umum (kardiologi, neurologi, hematologi, nefrologi, imunologi, farmakologi, gastro, endokrin) — DILARANG topik gigi atau hewan
  * kedokteran-gigi   -> MURNI Kedokteran Gigi & Mulut (enamel, dentin, pulpa, biofilm plak, fluorida, gingiva, saliva)
  * kedokteran-hewan  -> MURNI Kedokteran Hewan (fisiologi/patologi kucing, anjing, ruminansia, kuda, unggas, toksikologi hewan, zoonosis)
- 10 TIPE ADEGAN VEKTOR KOMPLEKS (30 FPS):
  1) everyday_intro        : Adegan sehari-hari (bangunan, karakter manusia template, meja, kaca pembesar zoom ke tokoh mikroskopis) + Judul Besar di atas
  2) hero_intro            : "Kenalin, ini..." tokoh molekul/sel utama di atas sunburst berputar + banner kuning miring
  3) pathway_flow          : Penampang anatomi bergerak (vili usus, pembuluh darah, lapisan enamel-dentin-pulpa, akson saraf, alveolus paru)
  4) chemical_anatomy      : Bedah struktur kimia/molekul NYATA (cincin aromatik heksagonal, ikatan rangkap, jembatan O, gugus fungsi -OH/-COOH/-NH2, + panah kuning lengkung & callout label!)
  5) interaction_mechanism : Aksi biokimia langsung (trap_bind kelasi, barrier_block pintu sel, merge_combine tabrakan, separate_filter pemisahan dengan label kuning)
  6) equation_spotlight    : Persamaan visual [A] + [B] > [HASIL BOX] + banner kuning miring besar + maskot bersorak (persis adegan KOALESENSI!)
  7) flowchart_steps       : Alur 3-4 kotak putih berikon dengan panah segitiga kuning + maskot bereaksi (persis adegan KONDENSASI!)
  8) term_spotlight        : Kotak diagram mini di atas + banner istilah kuning miring besar + maskot bersorak (persis adegan EVAPORASI!)
  9) gauge_shift           : Termometer/meteran bergerak real-time + panah kuning besar naik/turun + banner kuning miring (persis adegan MAKIN TINGGI!)
 10) big_stat_impact       : Persamaan statistik besar (ANGKA / LABEL / = / [BANNER KUNING]) + maskot membesar (persis adegan 1.000.000 TITIK AWAN!)
 11) outro_punchline       : Close-up karakter manusia template yang SAMA PERSIS di atas sunburst pink + tanda ?! / !! + tetes keringat + pesan praktis (persis penutup video referensi!)
- Subtitle karaoke tunggal di bawah (HURUF KAPITAL TEBAL, kata yang sedang diucapkan menyala KUNING EMAS real-time!)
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
# 1. KONFIGURASI PRODI KETAT, PALET WARNA & MODEL GEMINI
# ==============================================================================

W, H = 720, 1280
FPS = 30
INK = (20, 26, 40)  # Garis outline hitam tegas khas vektor 2D @ceritakedukanbukit

PALETTES = {
    "blue":   ((36, 146, 226), (62, 172, 244)),
    "teal":   ((20, 154, 136), (40, 182, 162)),
    "orange": ((244, 126, 28), (255, 154, 62)),
    "purple": ((104, 82, 214), (128, 106, 236)),
    "pink":   ((244, 108, 156), (252, 140, 178)),
    "green":  ((44, 176, 102), (68, 200, 126)),
    "red":    ((216, 62, 74),  (238, 88, 98)),
    "sky":    ((102, 196, 248), (174, 228, 255)),
    "navy":   ((28, 48, 92),   (42, 68, 124)),
}

PRODI_META = {
    "kedokteran": {
        "label": "Kedokteran",
        "audience": "mahasiswa Kedokteran dan audiens muda yang menyukai mekanisme medis klinis detail",
        "accent": "#38BDF8",
        "default_palette": "blue",
        "gemini_voices": ["Kore", "Puck", "Aoede", "Charon", "Zephyr"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "shirt_color": (46, 196, 110),
        "allowed_scope": (
            "MURNI KEDOKTERAN UMUM MANUSIA: kardiologi (pembuluh darah, tekanan darah, oksigenasi), "
            "hematologi (zat besi Fe2+, hemoglobin, koagulasi, anemia), gastroenterologi & metabolisme "
            "(tanin vs zat besi, asam lambung HCl, insulin-glukosa, alkohol di hati), neurologi (dopamin, adenosin kafein, migrain, stroke), "
            "imunologi (demam prostaglandin, makrofag, antibodi), nefrologi (ginjal, ADH, elektrolit), farmakologi (parasetamol, antibiotik, interaksi obat)."
        ),
        "forbidden_scope": (
            "DILARANG KERAS membahas kesehatan gigi/mulut (sikat gigi, enamel, dentin, karies, karang gigi, gusi, pasta gigi) "
            "dan DILARANG membahas kesehatan hewan/kucing/anjing!"
        ),
        "example_title": "PERJALANAN TANIN & ZAT BESI",
        "example_hero": "ION BESI (Fe2+)",
        "example_chem": "SENYAWA TANIN (C76H52O46)",
        "default_pathway": "digestive_villi",
        "default_prop": "cup",
    },
    "kedokteran-gigi": {
        "label": "Kedokteran Gigi",
        "audience": "mahasiswa Kedokteran Gigi dan audiens muda yang menyukai sains kesehatan gigi dan mulut",
        "accent": "#2DD4BF",
        "default_palette": "teal",
        "gemini_voices": ["Aoede", "Kore", "Zephyr", "Puck"],
        "edge_voices": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
        "shirt_color": (45, 212, 191),
        "allowed_scope": (
            "MURNI KEDOKTERAN GIGI & MULUT: demineralisasi & remineralisasi hidroksiapatit enamel, "
            "peran ion fluorida membentuk fluorapatit, asam laktat bakteri Streptococcus mutans, "
            "buffer bikarbonat saliva, sensitivitas tubulus dentin, biofilm plak & kalkulus, radang gingiva, pulpa saraf gigi."
        ),
        "forbidden_scope": "DILARANG membahas penyakit hewan atau organ tubuh lain di luar rongga mulut/gigi!",
        "example_title": "PERJALANAN ION FLUORIDA",
        "example_hero": "KRISTAL ENAMEL (Ca10)",
        "example_chem": "ASAM LAKTAT (C3H6O3)",
        "default_pathway": "tooth_enamel",
        "default_prop": "tooth",
    },
    "kedokteran-hewan": {
        "label": "Kedokteran Hewan",
        "audience": "mahasiswa Kedokteran Hewan dan pecinta satwa yang menyukai biologi & klinis hewan",
        "accent": "#34D399",
        "default_palette": "green",
        "gemini_voices": ["Puck", "Charon", "Kore", "Aoede"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "shirt_color": (52, 211, 153),
        "allowed_scope": (
            "MURNI KEDOKTERAN HEWAN & BIOLOGI SATWA: keracunan teobromin cokelat pada anjing/kucing, "
            "toksisitas parasetamol pada kucing akibat defisiensi enzim glukuronosiltransferase, "
            "fermentasi rumen sapi, tapetum lucidum mata kucing, mekanisme pendinginan panting pada anjing, "
            "toksoplasma/zoonosis, sirkulasi unik hewan peliharaan & ternak."
        ),
        "forbidden_scope": "DILARANG membahas topik kedokteran manusia biasa atau sikat gigi manusia!",
        "example_title": "BAHAYA TEOBROMIN DI ANJING",
        "example_hero": "TEOBROMIN (C7H8N4O2)",
        "example_chem": "TEOBROMIN COKELAT",
        "default_pathway": "blood_vessel",
        "default_prop": "cat",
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
# 2. PRIMITIF VEKTOR 2D PERSIS GAYA @ceritakedukanbukit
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


def draw_grid_bg(draw, base_rgb=(44, 184, 108), line_rgb=(32, 152, 86), step=34):
    """Latar kotak-kotak halus seperti adegan 01:00 (PRESIPITASI) di video referensi."""
    draw.rectangle((0, 0, W, H), fill=base_rgb)
    for x in range(0, W, step):
        draw.line([(x, 0), (x, H)], fill=line_rgb, width=2)
    for y in range(0, H, step):
        draw.line([(0, y), (W, y)], fill=line_rgb, width=2)


def draw_sky_bg(img, draw, t_sec, c_top=(104, 196, 248), c_bot=(188, 234, 255), show_sun=True):
    for y in range(0, H, 16):
        r = y / float(H)
        col = tuple(int(c_top[k] * (1 - r) + c_bot[k] * r) for k in range(3))
        draw.rectangle((0, y, W, y + 16), fill=col)

    cloud_specs = [
        ((140 + t_sec * 14) % (W + 240) - 120, 210, 1.0),
        ((540 + t_sec * 9) % (W + 240) - 120, 320, 0.8),
    ]
    for cx, cy, sc in cloud_specs:
        r1, r2, r3 = int(40 * sc), int(52 * sc), int(36 * sc)
        for ox, oy, rr in [(-40 * sc, 8 * sc, r1), (0, -8 * sc, r2), (42 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr - 5, cy + oy - rr - 5, cx + ox + rr + 5, cy + oy + rr + 5), fill=INK)
        draw.rectangle((cx - 40 * sc, cy + 8 * sc, cx + 42 * sc, cy + 44 * sc + 5), fill=INK)
        for ox, oy, rr in [(-40 * sc, 8 * sc, r1), (0, -8 * sc, r2), (42 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr), fill=(255, 255, 255))
        draw.rectangle((cx - 40 * sc, cy + 6 * sc, cx + 42 * sc, cy + 42 * sc), fill=(255, 255, 255))

    if show_sun:
        sx, sy = W - 110, 145
        sr = 54
        for i in range(12):
            ang = math.radians(t_sec * 18 + i * 30)
            a_l = ang - 0.14
            a_r = ang + 0.14
            tri = [
                (sx + (sr + 36) * math.cos(ang), sy + (sr + 36) * math.sin(ang)),
                (sx + (sr + 6) * math.cos(a_l), sy + (sr + 6) * math.sin(a_l)),
                (sx + (sr + 6) * math.cos(a_r), sy + (sr + 6) * math.sin(a_r)),
            ]
            draw.polygon(tri, fill=(250, 204, 21), outline=INK, width=4)
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(250, 204, 21), outline=INK, width=6)


def draw_tilted_pill_badge(img, cx, cy, text, bg_rgb=(250, 204, 21), text_rgb=INK, angle_deg=-2.2, font_size=40, scale=1.0):
    """Banner kuning miring ber-outline hitam tebal & bayangan solid persis EVAPORASI / KOALESENSI / MAKIN TINGGI."""
    if scale <= 0.05:
        return
    txt = str(text or "").strip().upper()[:26]
    if not txt:
        return
    font = get_font(int(font_size * scale), bold=True)
    tmp_d = ImageDraw.Draw(img)
    bb = tmp_d.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(32 * scale), int(18 * scale)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    cw, ch = bw + 44, bh + 44

    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0, y0 = 18, 16
    x1, y1 = x0 + bw, y0 + bh
    rad = int(16 * scale)

    sh = max(5, int(8 * scale))
    ld.rounded_rectangle((x0 + sh, y0 + sh, x1 + sh, y1 + sh), radius=rad, fill=(*INK, 235))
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
    px, py = -uy, ux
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
    sh_pts = [(x + 5, y + 6) for x, y in pts]
    draw.polygon(sh_pts, fill=INK)
    draw.polygon(pts, fill=fill, outline=INK, width=6)


def draw_curved_pointer(draw, x0, y0, x1, y1, curve_dx=35, fill=(250, 204, 21)):
    """Panah lengkung kuning ber-outline hitam seperti penunjuk DEBU di detik 00:32 video referensi!"""
    mx = (x0 + x1) / 2 + curve_dx
    my = (y0 + y1) / 2
    pts = []
    for k in range(13):
        t = k / 12.0
        px = ((1 - t) ** 2) * x0 + 2 * (1 - t) * t * mx + (t ** 2) * x1
        py = ((1 - t) ** 2) * y0 + 2 * (1 - t) * t * my + (t ** 2) * y1
        pts.append((px, py))
    draw.line(pts, fill=INK, width=16, joint="curve")
    draw.line(pts, fill=fill, width=8, joint="curve")
    # Arrowhead at (x1, y1)
    dx, dy = x1 - pts[-3][0], y1 - pts[-3][1]
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d
    px, py = -uy, ux
    head = [
        (x1 + ux * 10, y1 + uy * 10),
        (x1 - ux * 20 + px * 16, y1 - uy * 20 + py * 16),
        (x1 - ux * 20 - px * 16, y1 - uy * 20 - py * 16),
    ]
    draw.polygon(head, fill=fill, outline=INK, width=4)


def draw_face(draw, cx, cy, r, emotion="happy", t_sec=0.0, look_dx=0.0, look_dy=0.0):
    """TEMPLATE WAJAH TUNGGAL 100% KONSISTEN — persis gaya @ceritakedukanbukit."""
    eye_dx = r * 0.30
    eye_y = cy - r * 0.04
    eye_r = max(8, r * 0.17)

    blink_phase = (t_sec + 0.7) % 2.6
    is_blink = blink_phase > 2.46

    cheek_r = max(5, r * 0.12)
    draw.ellipse((cx - eye_dx - cheek_r * 1.4, eye_y + eye_r * 0.85, cx - eye_dx + cheek_r * 0.6, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))
    draw.ellipse((cx + eye_dx - cheek_r * 0.6, eye_y + eye_r * 0.85, cx + eye_dx + cheek_r * 1.4, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))

    emo = str(emotion or "happy").lower()

    if emo in ("excited", "cheer") or (emo == "happy" and is_blink):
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
            draw.ellipse((ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r), fill=(255, 255, 255), outline=INK, width=max(3, int(r * 0.05)))
            pr = eye_r * (0.44 if emo == "shock" else 0.56)
            px = ex + clamp(look_dx, -1, 1) * eye_r * 0.22
            py = eye_y + clamp(look_dy, -1, 1) * eye_r * 0.22
            draw.ellipse((px - pr, py - pr, px + pr, py + pr), fill=INK)
            sr = max(2, pr * 0.36)
            draw.ellipse((px - pr * 0.45 - sr, py - pr * 0.45 - sr, px - pr * 0.45 + sr, py - pr * 0.45 + sr), fill=(255, 255, 255))

    bw = max(4, int(r * 0.065))
    if emo == "angry":
        draw.line([(cx - eye_dx - eye_r, eye_y - eye_r * 1.4), (cx - eye_dx + eye_r * 0.8, eye_y - eye_r * 0.9)], fill=INK, width=bw)
        draw.line([(cx + eye_dx + eye_r, eye_y - eye_r * 1.4), (cx + eye_dx - eye_r * 0.8, eye_y - eye_r * 0.9)], fill=INK, width=bw)
    elif emo in ("sad", "sweat"):
        draw.line([(cx - eye_dx - eye_r, eye_y - eye_r * 1.0), (cx - eye_dx + eye_r * 0.8, eye_y - eye_r * 1.4)], fill=INK, width=bw)
        draw.line([(cx + eye_dx + eye_r, eye_y - eye_r * 1.0), (cx + eye_dx - eye_r * 0.8, eye_y - eye_r * 1.4)], fill=INK, width=bw)

    if emo in ("sweat", "shock"):
        swx, swy = cx + r * 0.62, cy - r * 0.38 + math.sin(t_sec * 8) * 4
        swr = max(7, r * 0.11)
        draw.polygon([(swx, swy - swr * 1.5), (swx - swr, swy + swr * 0.4), (swx + swr, swy + swr * 0.4)], fill=(125, 211, 252), outline=INK)
        draw.ellipse((swx - swr, swy - swr * 0.2, swx + swr, swy + swr * 1.2), fill=(125, 211, 252), outline=INK, width=3)

    my = cy + r * 0.30
    mw = r * 0.28
    if emo in ("happy", "excited", "cheer"):
        draw.pieslice((cx - mw, my - mw * 0.65, cx + mw, my + mw * 0.95), 0, 180, fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
        draw.chord((cx - mw * 0.6, my + mw * 0.12, cx + mw * 0.6, my + mw * 0.90), 0, 180, fill=(244, 114, 182))
    elif emo == "shock":
        mr = max(7, r * 0.14)
        draw.ellipse((cx - mr, my - mr * 0.9, cx + mr, my + mr * 1.1), fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
    elif emo in ("sweat", "angry"):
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
    else:
        draw.arc((cx - mw * 0.8, my - mw * 0.5, cx + mw * 0.8, my + mw * 0.65), 15, 165, fill=INK, width=max(4, int(r * 0.065)))


def draw_hexagon(draw, cx, cy, r, fill, outline=INK, width=7, double_bonds=False, rot_deg=0.0):
    pts = []
    for i in range(6):
        a = math.radians(rot_deg + i * 60 - 30)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    draw.polygon(pts, fill=fill, outline=outline, width=width)
    if double_bonds:
        ir = r * 0.72
        for i in (0, 2, 4):
            a1 = math.radians(rot_deg + i * 60 - 22)
            a2 = math.radians(rot_deg + (i + 1) * 60 - 38)
            p1 = (cx + ir * math.cos(a1), cy + ir * math.sin(a1))
            p2 = (cx + ir * math.cos(a2), cy + ir * math.sin(a2))
            draw.line([p1, p2], fill=outline, width=max(3, width - 2))


def draw_entity(draw, cx, cy, size, shape="droplet", color=(56, 189, 248), label="", emotion="happy", t_sec=0.0, with_arms=True):
    """Entitas/Molekul/Sel 2D Vektor 100% Konsisten."""
    sh = str(shape or "droplet").lower()
    r = float(size)
    ow = max(5, int(r * 0.085))

    if with_arms and sh not in ("human", "cat", "dog"):
        arm_wave = math.sin(t_sec * 6.5) * 14
        arm_col = darken(color, 12)
        if emotion in ("excited", "cheer"):
            for side in (-1, 1):
                ax0, ay0 = cx + side * r * 0.74, cy + r * 0.06
                ax1, ay1 = cx + side * r * 1.12, cy - r * 0.42 + arm_wave * side * 0.35
                draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.24))
                draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.14))
                hr = r * 0.13
                draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))
        else:
            ax0, ay0 = cx + r * 0.78, cy + r * 0.08
            ax1, ay1 = cx + r * 1.22, cy - r * 0.22 + arm_wave * 0.5
            draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.22))
            draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.13))
            hr = r * 0.12
            draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))

    if sh in ("polyphenol", "tannin", "organic_ring"):
        sub_r = r * 0.56
        rot = math.sin(t_sec * 1.5) * 3.0
        left_cx, left_cy = cx - r * 0.86, cy - r * 0.34
        right_cx, right_cy = cx + r * 0.86, cy - r * 0.34
        draw.line([(left_cx, left_cy), (cx, cy)], fill=INK, width=ow + 3)
        draw.line([(right_cx, right_cy), (cx, cy)], fill=INK, width=ow + 3)
        draw_hexagon(draw, left_cx, left_cy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=rot)
        draw_hexagon(draw, right_cx, right_cy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=-rot)
        oh_font = get_font(max(13, int(r * 0.18)), bold=True)
        for ox, oy in [
            (left_cx - sub_r * 1.02, left_cy - sub_r * 0.55),
            (left_cx - sub_r * 0.92, left_cy + sub_r * 0.62),
            (right_cx + sub_r * 1.02, right_cy - sub_r * 0.55),
            (right_cx + sub_r * 0.92, right_cy + sub_r * 0.62),
        ]:
            anchor_x = left_cx if ox < cx else right_cx
            anchor_y = left_cy if ox < cx else right_cy
            draw.line([(anchor_x, anchor_y), (ox, oy)], fill=INK, width=max(4, ow - 2))
            nr = r * 0.22
            draw.ellipse((ox - nr, oy - nr, ox + nr, oy + nr), fill=(254, 240, 138), outline=INK, width=max(3, ow - 2))
            draw.text((ox, oy), "OH", font=oh_font, fill=INK, anchor="mm")
        draw_hexagon(draw, cx, cy, r * 0.84, color, INK, ow, double_bonds=False, rot_deg=rot * 0.5)
        draw_face(draw, cx, cy + r * 0.03, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh in ("ion", "molecule", "atom"):
        orb_r = r * 1.18
        draw.arc((cx - orb_r, cy - orb_r * 0.44, cx + orb_r, cy + orb_r * 0.44), 0, 360, fill=(255, 255, 255), width=4)
        ea = t_sec * 3.8
        ex = cx + orb_r * math.cos(ea)
        ey = cy + orb_r * 0.44 * math.sin(ea)
        draw.ellipse((ex - 9, ey - 9, ex + 9, ey + 9), fill=(250, 204, 21), outline=INK, width=3)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color, outline=INK, width=ow)
        draw.arc((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), 205, 255, fill=lighten(color, 75), width=max(6, int(r * 0.11)))
        draw_face(draw, cx, cy + r * 0.06, r * 0.82, emotion=emotion, t_sec=t_sec)

    elif sh == "rbc":
        draw.ellipse((cx - r * 1.05, cy - r * 0.92, cx + r * 1.05, cy + r * 0.92), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.64, cy - r * 0.54, cx + r * 0.64, cy + r * 0.54), fill=darken(color, 28))
        draw.arc((cx - r * 0.82, cy - r * 0.70, cx + r * 0.82, cy + r * 0.70), 200, 255, fill=lighten(color, 65), width=max(6, int(r * 0.10)))
        draw_face(draw, cx, cy, r * 0.78, emotion=emotion, t_sec=t_sec)

    elif sh in ("wbc", "immune", "cell"):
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
        for off in (-r * 0.32, 0, r * 0.32):
            pts = []
            for k in range(6):
                fx = cx - r * 0.95 - k * (r * 0.18)
                fy = cy + off + math.sin(t_sec * 10 + k * 1.2 + off) * (r * 0.10)
                pts.append((fx, fy))
            draw.line(pts, fill=INK, width=max(5, ow - 2))
        draw.rounded_rectangle((cx - r * 1.05, cy - r * 0.68, cx + r * 1.05, cy + r * 0.68), radius=int(r * 0.65), fill=color, outline=INK, width=ow)
        for sx, sy, sr in [(-0.55, -0.30, 0.11), (0.62, -0.28, 0.09), (0.58, 0.32, 0.10)]:
            draw.ellipse((cx + sx * r - sr * r, cy + sy * r - sr * r, cx + sx * r + sr * r, cy + sy * r + sr * r), fill=darken(color, 26))
        draw_face(draw, cx + r * 0.05, cy, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh == "virus":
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
        w_p, h_p = r * 1.05, r * 0.62
        draw.rounded_rectangle((cx - w_p, cy - h_p, cx + w_p, cy + h_p), radius=int(h_p), fill=(248, 250, 252), outline=INK, width=ow)
        draw.pieslice((cx - w_p, cy - h_p, cx - w_p + h_p * 2, cy + h_p), 90, 270, fill=color, outline=INK, width=ow)
        draw.rectangle((cx - w_p + h_p, cy - h_p + ow // 2, cx, cy + h_p - ow // 2), fill=color)
        draw.line([(cx, cy - h_p), (cx, cy + h_p)], fill=INK, width=ow)
        draw.rounded_rectangle((cx - w_p, cy - h_p, cx + w_p, cy + h_p), radius=int(h_p), outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.62, emotion=emotion, t_sec=t_sec)

    elif sh == "heart":
        pulse = 1.0 + 0.05 * math.sin(t_sec * 8.0)
        hr = r * pulse
        draw.ellipse((cx - hr * 0.92, cy - hr * 0.82, cx + hr * 0.08, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - hr * 0.08, cy - hr * 0.82, cx + hr * 0.92, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.polygon([(cx - hr * 0.88, cy - hr * 0.15), (cx + hr * 0.88, cy - hr * 0.15), (cx, cy + hr * 0.98)], fill=color, outline=INK, width=ow)
        draw.ellipse((cx - hr * 0.86, cy - hr * 0.76, cx + hr * 0.02, cy + hr * 0.12), fill=color)
        draw.ellipse((cx - hr * 0.02, cy - hr * 0.76, cx + hr * 0.86, cy + hr * 0.12), fill=color)
        draw.polygon([(cx - hr * 0.80, cy - hr * 0.16), (cx + hr * 0.80, cy - hr * 0.16), (cx, cy + hr * 0.86)], fill=color)
        draw_face(draw, cx, cy - hr * 0.08, hr * 0.66, emotion=emotion, t_sec=t_sec)

    elif sh == "brain":
        for ox, oy, br in [(-0.46, -0.24, 0.50), (0.46, -0.24, 0.50), (-0.52, 0.24, 0.44), (0.52, 0.24, 0.44), (0, -0.36, 0.52), (0, 0.22, 0.50)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color, outline=INK, width=ow)
        for ox, oy, br in [(-0.44, -0.22, 0.44), (0.44, -0.22, 0.44), (-0.48, 0.22, 0.38), (0.48, 0.22, 0.38), (0, -0.34, 0.46), (0, 0.20, 0.44)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color)
        draw.line([(cx, cy - r * 0.78), (cx, cy - r * 0.32)], fill=darken(color, 45), width=max(4, ow - 2))
        draw_face(draw, cx, cy + r * 0.04, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh == "neuron":
        for i in range(7):
            a = math.radians(i * (360 / 7) + 12)
            p1 = (cx + r * 0.65 * math.cos(a), cy + r * 0.65 * math.sin(a))
            p2 = (cx + r * 1.28 * math.cos(a), cy + r * 1.28 * math.sin(a))
            draw.line([p1, p2], fill=INK, width=max(6, ow))
            draw.line([p1, p2], fill=color, width=max(3, ow - 4))
            sp = (t_sec * 1.6 + i * 0.25) % 1.0
            sx = p1[0] + (p2[0] - p1[0]) * sp
            sy = p1[1] + (p2[1] - p1[1]) * sp
            draw.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=(250, 204, 21))
        draw.ellipse((cx - r * 0.80, cy - r * 0.80, cx + r * 0.80, cy + r * 0.80), fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.72, emotion=emotion, t_sec=t_sec)

    elif sh in ("cat", "dog"):
        if sh == "cat":
            for side in (-1, 1):
                ear = [
                    (cx + side * r * 0.78, cy - r * 0.28),
                    (cx + side * r * 0.82, cy - r * 1.12),
                    (cx + side * r * 0.20, cy - r * 0.76),
                ]
                draw.polygon(ear, fill=color, outline=INK, width=ow)
        else:
            for side in (-1, 1):
                draw.ellipse((cx + side * r * 0.92 - r * 0.34, cy - r * 0.45, cx + side * r * 0.92 + r * 0.34, cy + r * 0.55), fill=darken(color, 32), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.92, cy - r * 0.82, cx + r * 0.92, cy + r * 0.82), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.14, cy + r * 0.04, cx + r * 0.14, cy + r * 0.22), fill=(244, 114, 182), outline=INK, width=3)
        if sh == "cat":
            for side in (-1, 1):
                for dy in (-6, 8):
                    draw.line([(cx + side * r * 0.55, cy + r * 0.16 + dy), (cx + side * r * 1.10, cy + r * 0.12 + dy * 1.4)], fill=INK, width=4)
        draw_face(draw, cx, cy - r * 0.04, r * 0.74, emotion=emotion, t_sec=t_sec)

    else:
        # Classic Genang glossy teardrop ("droplet")
        pts = [(cx, cy - r * 1.18)]
        for deg in range(-20, 201, 12):
            ang = math.radians(deg)
            pts.append((cx + r * 0.88 * math.cos(ang), cy + r * 0.18 + r * 0.82 * math.sin(ang)))
        draw.polygon(pts, fill=color, outline=INK, width=ow)
        draw.arc((cx - r * 0.68, cy - r * 0.38, cx + r * 0.40, cy + r * 0.78), 155, 215, fill=(255, 255, 255), width=max(6, int(r * 0.10)))
        draw_face(draw, cx, cy + r * 0.18, r * 0.76, emotion=emotion, t_sec=t_sec)

    if label:
        lb = str(label).strip().upper()[:14]
        lf = get_font(max(18, int(r * 0.25)), bold=True)
        bb = draw.textbbox((0, 0), lb, font=lf)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        by = cy + r * 1.18
        draw.rounded_rectangle((cx - lw / 2 - 16, by - lh / 2 - 8, cx + lw / 2 + 16, by + lh / 2 + 8), radius=14, fill=(255, 255, 255), outline=INK, width=4)
        draw.text((cx, by), lb, font=lf, fill=INK, anchor="mm")


def draw_consistent_human(draw, cx, cy, scale=1.0, emotion="smile", is_doctor=False, shirt_rgb=(46, 196, 110), t_sec=0.0, closeup=False):
    """
    TEMPLATE KARAKTER MANUSIA TUNGGAL (100% IDENTIK di semua adegan & semua video Lentiform —
    persis karakter baju hijau @ceritakedukanbukit, mustahil kepala hilang atau beda muka!).
    """
    s = float(scale)
    ow = max(5, int(7 * s))
    skin = (188, 134, 92)   # Warm Indonesian skin tone matching reference
    hair = (28, 24, 24)

    if closeup:
        # Close-up shoulders & giant head (exact 01:04 outro composition!)
        draw.rounded_rectangle((cx - 210 * s, cy + 95 * s, cx + 210 * s, cy + 360 * s), radius=int(130 * s), fill=shirt_rgb, outline=INK, width=ow)
        if is_doctor:
            draw.rounded_rectangle((cx - 210 * s, cy + 95 * s, cx - 55 * s, cy + 360 * s), radius=int(60 * s), fill=(248, 250, 252), outline=INK, width=ow)
            draw.rounded_rectangle((cx + 55 * s, cy + 95 * s, cx + 210 * s, cy + 360 * s), radius=int(60 * s), fill=(248, 250, 252), outline=INK, width=ow)
        # Neck
        draw.rounded_rectangle((cx - 38 * s, cy + 55 * s, cx + 38 * s, cy + 135 * s), radius=int(16 * s), fill=skin, outline=INK, width=ow)
        # Ears
        hr = 148 * s
        hy = cy - 45 * s
        draw.ellipse((cx - hr - 22 * s, hy - 22 * s, cx - hr + 28 * s, hy + 42 * s), fill=skin, outline=INK, width=ow)
        draw.ellipse((cx + hr - 28 * s, hy - 22 * s, cx + hr + 22 * s, hy + 42 * s), fill=skin, outline=INK, width=ow)
        # Head
        draw.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=skin, outline=INK, width=ow)
        # Hair cap with cute small side bangs
        draw.chord((cx - hr - 3, hy - hr - 5, cx + hr + 3, hy + hr * 0.25), 185, 355, fill=hair, outline=INK, width=ow)
        draw_face(draw, cx, hy + 16 * s, hr * 0.78, emotion=emotion, t_sec=t_sec)
        return

    # Full-body standing character (exact 00:00 opening composition!)
    # Shoes + Legs
    draw.rounded_rectangle((cx - 40 * s, cy + 125 * s, cx - 4 * s, cy + 225 * s), radius=int(14 * s), fill=(71, 85, 105), outline=INK, width=ow)
    draw.rounded_rectangle((cx + 4 * s, cy + 125 * s, cx + 40 * s, cy + 225 * s), radius=int(14 * s), fill=(71, 85, 105), outline=INK, width=ow)
    draw.rounded_rectangle((cx - 46 * s, cy + 208 * s, cx - 2 * s, cy + 236 * s), radius=int(10 * s), fill=(30, 41, 59), outline=INK, width=ow)
    draw.rounded_rectangle((cx + 2 * s, cy + 208 * s, cx + 46 * s, cy + 236 * s), radius=int(10 * s), fill=(30, 41, 59), outline=INK, width=ow)

    # Torso
    draw.rounded_rectangle((cx - 58 * s, cy + 22 * s, cx + 58 * s, cy + 148 * s), radius=int(26 * s), fill=shirt_rgb, outline=INK, width=ow)
    if is_doctor:
        draw.rounded_rectangle((cx - 60 * s, cy + 22 * s, cx - 14 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.rounded_rectangle((cx + 14 * s, cy + 22 * s, cx + 60 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.arc((cx - 34 * s, cy + 18 * s, cx + 34 * s, cy + 88 * s), 0, 180, fill=(30, 41, 59), width=max(4, int(6 * s)))
        draw.ellipse((cx + 22 * s, cy + 78 * s, cx + 42 * s, cy + 98 * s), fill=(148, 163, 184), outline=INK, width=3)

    # Arms
    wave = math.sin(t_sec * 5.0) * 8 * s
    arm_fill = (248, 250, 252) if is_doctor else shirt_rgb
    draw.rounded_rectangle((cx - 82 * s, cy + 34 * s, cx - 50 * s, cy + 122 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
    draw.rounded_rectangle((cx + 50 * s, cy + 24 * s + wave, cx + 82 * s, cy + 112 * s + wave), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)

    # Ears + Head + Hair (ALWAYS attached!)
    hr = 68 * s
    hy = cy - 44 * s
    draw.ellipse((cx - hr - 10 * s, hy - 8 * s, cx - hr + 12 * s, hy + 18 * s), fill=skin, outline=INK, width=ow)
    draw.ellipse((cx + hr - 12 * s, hy - 8 * s, cx + hr + 10 * s, hy + 18 * s), fill=skin, outline=INK, width=ow)
    draw.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=skin, outline=INK, width=ow)
    draw.chord((cx - hr - 2, hy - hr - 4, cx + hr + 2, hy + hr * 0.30), 185, 355, fill=hair, outline=INK, width=ow)
    draw_face(draw, cx, hy + 10 * s, hr * 0.78, emotion=emotion, t_sec=t_sec)


def draw_mini_icon(draw, cx, cy, r, icon_name="molecule", accent=(56, 189, 248)):
    ic = str(icon_name or "molecule").lower()
    ow = max(3, int(r * 0.11))

    if ic in ("food", "cup", "tea", "coffee", "drink"):
        draw.rounded_rectangle((cx - r * 0.55, cy - r * 0.25, cx + r * 0.45, cy + r * 0.65), radius=8, fill=(217, 119, 6), outline=INK, width=ow)
        draw.arc((cx + r * 0.25, cy - r * 0.10, cx + r * 0.78, cy + r * 0.45), 270, 90, fill=INK, width=ow + 1)
        for ox in (-r * 0.2, r * 0.1):
            draw.line([(cx + ox, cy - r * 0.42), (cx + ox, cy - r * 0.75)], fill=(148, 163, 184), width=4)
    elif ic in ("stomach", "gut", "villi"):
        pts = [(cx - r * 0.75, cy + r * 0.62)]
        for i in range(7):
            px = cx - r * 0.75 + i * (r * 0.25)
            py = cy - r * 0.42 if i % 2 == 1 else cy + r * 0.12
            pts.append((px, py))
        pts.append((cx + r * 0.75, cy + r * 0.62))
        draw.polygon(pts, fill=(251, 146, 160), outline=INK, width=ow)
    elif ic in ("blood", "vessel", "heart"):
        pts = [(cx, cy - r * 0.72), (cx + r * 0.58, cy + r * 0.18), (cx, cy + r * 0.72), (cx - r * 0.58, cy + r * 0.18)]
        draw.polygon(pts, fill=(239, 68, 68), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.55, cy - r * 0.08, cx + r * 0.55, cy + r * 0.72), fill=(239, 68, 68), outline=INK, width=ow)
    elif ic in ("molecule", "chemical", "tannin", "ring", "bond"):
        draw_hexagon(draw, cx - r * 0.25, cy, r * 0.46, (245, 158, 11), INK, ow, double_bonds=True)
        draw.line([(cx + r * 0.20, cy), (cx + r * 0.62, cy)], fill=INK, width=ow)
        draw.ellipse((cx + r * 0.44, cy - r * 0.26, cx + r * 0.88, cy + r * 0.26), fill=accent, outline=INK, width=ow)
    elif ic in ("lock", "trap", "block", "shield"):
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
# 3. ENGINE 11 TIPE ADEGAN VEKTOR 2D KOMPLEKS (30 FPS)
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

    # 1. EVERYDAY_INTRO (persis 00:00 video referensi: gedung/ruang, karakter template, jalan/meja, kaca pembesar zoom)
    if st == "everyday_intro":
        draw_sky_bg(img, draw, t_local, c_top=(112, 200, 250), c_bot=(196, 236, 255), show_sun=False)
        # Building facade + brown roof trim (matching 00:00 aesthetic!)
        draw.rectangle((0, 345, W, 385), fill=(168, 114, 72), outline=INK, width=7)
        draw.rectangle((0, 385, W, 910), fill=(242, 220, 186), outline=INK, width=7)
        # Clean door + window
        draw.rounded_rectangle((34, 515, 168, 910), radius=10, fill=(166, 98, 56), outline=INK, width=7)
        draw.ellipse((136, 705, 152, 721), fill=(250, 204, 21), outline=INK, width=3)
        draw.rounded_rectangle((468, 468, 668, 656), radius=14, fill=(186, 230, 253), outline=INK, width=7)
        draw.line([(568, 468), (568, 656)], fill=INK, width=6)
        draw.line([(468, 562), (668, 562)], fill=INK, width=6)
        # Floor / sidewalk + underground cross-section strip
        draw.rectangle((0, 910, W, 985), fill=(203, 213, 225), outline=INK, width=7)
        draw.rectangle((0, 985, W, H), fill=(176, 126, 78), outline=INK, width=7)

        draw_consistent_human(
            draw,
            cx=255,
            cy=685,
            scale=1.12,
            emotion=emo,
            is_doctor=bool(sc.get("is_doctor", False)),
            shirt_rgb=prodi_meta["shirt_color"],
            t_sec=t_local,
        )

        # Prop + animated magnifier zooming into our microscopic hero!
        draw_mini_icon(draw, 470, 845, 64, icon_name=sc.get("prop_icon", prodi_meta["default_prop"]), accent=hero_color)
        pop = ease_out_back(clamp((t_local - 0.30) / 0.50, 0.0, 1.0))
        if pop > 0.05:
            mx, my, mr = 532, 625, int(124 * pop)
            draw.line([(470, 795), (mx - mr * 0.5, my + mr * 0.7)], fill=INK, width=5)
            draw.line([(508, 795), (mx + mr * 0.4, my + mr * 0.8)], fill=INK, width=5)
            draw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(240, 249, 255), outline=INK, width=8)
            draw_entity(
                draw, mx, my - 4, max(24, int(mr * 0.54)),
                shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local, with_arms=False,
            )

        # Bold white opening Title at top (persis PERJALANAN AIR HUJAN!)
        title_txt = (video_title or sc.get("headline") or "").strip().upper()
        t_lines = textwrap.wrap(title_txt, width=16)[:3]
        tf = get_font(56, bold=True)
        y_t = 122
        for line in t_lines:
            draw_outlined_text(draw, (W // 2, y_t), line, tf, fill=(255, 255, 255), stroke_color=INK, stroke_w=8)
            y_t += 68

    # 2. HERO_INTRO ("Kenalin, ini..." di atas sunburst berputar)
    elif st == "hero_intro":
        draw_sunburst(draw, W // 2, H // 2 - 40, 24, t_local * 14.0, c1, c2)
        draw.ellipse((-180, 880, W + 180, 1480), fill=darken(c1, 24), outline=INK, width=7)

        pop = ease_out_back(clamp(t_local / 0.45, 0.0, 1.0))
        bob = math.sin(t_local * 5.0) * 14
        draw_entity(
            draw, W // 2, 615 + bob, max(30, int(148 * pop)),
            shape=hero_shape, color=hero_color, label="", emotion=emo, t_sec=t_local, with_arms=True,
        )
        badge = sc.get("badge_text") or hero.get("name") or hero_label
        draw_tilted_pill_badge(img, W // 2, 238, badge, bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=42, scale=pop)
        sub_badge = sc.get("sub_text") or hero.get("formula") or ""
        if sub_badge:
            draw_outlined_text(draw, (W // 2, 332), str(sub_badge).upper()[:30], get_font(29, bold=True), fill=(255, 255, 255), stroke_w=6)

    # 3. CHEMICAL_ANATOMY (Struktur Kimia/Molekul NYATA + Panah Kuning Lengkung ala 00:32 DEBU!)
    elif st == "chemical_anatomy":
        draw_sunburst(draw, W // 2, 580, 24, t_local * 8.0, c1, c2)
        px0, py0, px1, py1 = 42, 185, W - 42, 920
        draw.rounded_rectangle((px0 + 8, py0 + 10, px1 + 8, py1 + 10), radius=28, fill=INK)
        draw.rounded_rectangle((px0, py0, px1, py1), radius=28, fill=(248, 252, 255), outline=INK, width=8)
        for gx in range(px0 + 44, px1, 44):
            draw.line([(gx, py0 + 8), (gx, py1 - 8)], fill=(226, 236, 248), width=2)
        for gy in range(py0 + 44, py1, 44):
            draw.line([(px0 + 8, gy), (px1 - 8, gy)], fill=(226, 236, 248), width=2)

        chem_name = sc.get("badge_text") or sc.get("chemical_name") or hero.get("name") or "STRUKTUR KIMIA"
        chem_formula = sc.get("formula") or hero.get("formula") or ""
        draw_tilted_pill_badge(img, W // 2, py0, chem_name, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=34)
        if chem_formula:
            draw_outlined_text(draw, (W // 2, py0 + 62), str(chem_formula)[:30], get_font(26, bold=True), fill=(30, 58, 138), stroke_color=(255, 255, 255), stroke_w=4)

        mcx, mcy = W // 2, 560 + math.sin(t_local * 3.0) * 6
        mol_col = hex_to_rgb(sc.get("molecule_color"), hero_color)
        groups = sc.get("functional_groups") or ["-OH", "-OH", "-OH", "O", "-OH", "-OH"]
        if isinstance(groups, str):
            groups = [g.strip() for g in groups.split(",") if g.strip()]
        groups = [str(g).strip()[:6] for g in groups] or ["-OH"] * 6

        ring_centers = [
            (mcx, mcy),
            (mcx - 140, mcy - 76),
            (mcx + 140, mcy - 76),
            (mcx, mcy + 148),
        ]
        for rcx, rcy in ring_centers[1:]:
            draw.line([(mcx, mcy), (rcx, rcy)], fill=INK, width=9)
            bx, by = (mcx + rcx) / 2, (mcy + rcy) / 2
            draw.ellipse((bx - 20, by - 20, bx + 20, by + 20), fill=(254, 202, 202), outline=INK, width=4)
            draw.text((bx, by), "O", font=get_font(20, True), fill=INK, anchor="mm")

        rot_w = math.sin(t_local * 1.4) * 3.5
        for idx_r, (rcx, rcy) in enumerate(ring_centers):
            col_r = mol_col if idx_r == 0 else lighten(mol_col, 24)
            draw_hexagon(draw, rcx, rcy, 74 if idx_r == 0 else 62, col_r, INK, 7, double_bonds=(idx_r > 0), rot_deg=rot_w)
        draw_face(draw, mcx, mcy, 54, emotion=emo, t_sec=t_local)

        node_anchors = [
            (mcx - 224, mcy - 120, ring_centers[1]),
            (mcx - 212, mcy - 20,  ring_centers[1]),
            (mcx + 224, mcy - 120, ring_centers[2]),
            (mcx + 212, mcy - 20,  ring_centers[2]),
            (mcx - 92,  mcy + 194, ring_centers[3]),
            (mcx + 92,  mcy + 194, ring_centers[3]),
        ]
        nf = get_font(18, bold=True)
        for idx_n, (nx, ny, (ax, ay)) in enumerate(node_anchors):
            g_lbl = groups[idx_n % len(groups)]
            pulse_r = 25 + int(3 * math.sin(t_local * 5.0 + idx_n))
            draw.line([(ax, ay), (nx, ny)], fill=INK, width=6)
            node_col = (254, 240, 138) if "OH" in g_lbl.upper() else (186, 230, 253)
            draw.ellipse((nx - pulse_r, ny - pulse_r, nx + pulse_r, ny + pulse_r), fill=node_col, outline=INK, width=4)
            draw.text((nx, ny), g_lbl, font=nf, fill=INK, anchor="mm")

        # 3 Curved yellow pointer arrows + dark pill callout badges (ala 00:32 DEBU!)
        callouts = sc.get("callouts") or ["CINCIN FENOL", "GUGUS -OH", "PENGIKAT LOGAM"]
        callout_specs = [
            ((195, 315), (mcx - 140, mcy - 120), -25),
            ((525, 345), (mcx + 218, mcy - 145), 25),
            ((515, 855), (mcx + 110, mcy + 200), 25),
        ]
        cf = get_font(19, bold=True)
        for i_c, txt_c in enumerate(callouts[:3]):
            reveal = ease_out_back(clamp((t_local - i_c * 0.42) / 0.38, 0.0, 1.0))
            if reveal <= 0.1:
                continue
            (lx, ly), (tx, ty), cdx = callout_specs[i_c]
            label_s = str(txt_c).strip().upper()[:18]
            bb = draw.textbbox((0, 0), label_s, font=cf)
            lw, lh = bb[2] - bb[0], bb[3] - bb[1]
            lx = int(clamp(lx, px0 + lw / 2 + 22, px1 - lw / 2 - 22))
            draw_curved_pointer(draw, lx, ly + (18 if ly < ty else -18), tx, ty, curve_dx=cdx)
            draw.rounded_rectangle((lx - lw / 2 - 14, ly - lh / 2 - 9, lx + lw / 2 + 14, ly + lh / 2 + 9), radius=12, fill=(250, 204, 21), outline=INK, width=4)
            draw.text((lx, ly), label_s, font=cf, fill=INK, anchor="mm")

    # 4. PATHWAY_FLOW (Penampang Anatomi Bergerak 30 FPS)
    elif st == "pathway_flow":
        env = str(sc.get("pathway_type") or prodi_meta["default_pathway"]).lower()
        if "gut" in env or "digest" in env or "usus" in env or "villi" in env:
            draw.rectangle((0, 0, W, H), fill=(244, 152, 168))
            draw.rectangle((0, 300, W, 880), fill=(255, 232, 214))
            for x in range(-40, W + 80, 76):
                draw.ellipse((x, 220, x + 76, 365), fill=(244, 152, 168), outline=INK, width=6)
                draw.ellipse((x, 815, x + 76, 960), fill=(244, 152, 168), outline=INK, width=6)
            draw.rectangle((0, 0, W, 285), fill=(244, 152, 168))
            draw.rectangle((0, 895, W, H), fill=(244, 152, 168))
            for x in range(18, W, 76):
                draw.ellipse((x + 12, 255, x + 28, 271), fill=(190, 62, 92))
                draw.ellipse((x + 12, 910, x + 28, 926), fill=(190, 62, 92))
            lane_y = 590
        elif "tooth" in env or "enamel" in env or "gigi" in env:
            draw.rectangle((0, 0, W, 430), fill=(186, 230, 253))
            draw.rectangle((0, 430, W, 620), fill=(248, 250, 252), outline=INK, width=7)
            draw.rectangle((0, 620, W, 840), fill=(254, 240, 178), outline=INK, width=7)
            draw.rectangle((0, 840, W, H), fill=(251, 113, 133), outline=INK, width=7)
            for ly, lbl in [(465, "ENAMEL"), (655, "DENTIN"), (875, "PULPA SARAF")]:
                draw_outlined_text(draw, (118, ly), lbl, get_font(22, True), fill=(30, 41, 59), stroke_color=(255, 255, 255), stroke_w=4)
            lane_y = 370
        elif "nerve" in env or "synapse" in env or "brain" in env:
            draw.rectangle((0, 0, W, H), fill=(30, 27, 75))
            draw.rectangle((0, 430, W, 750), fill=(67, 56, 202), outline=INK, width=7)
            for mx in range(40, W, 160):
                draw.rounded_rectangle((mx, 395, mx + 125, 455), radius=24, fill=(165, 180, 252), outline=INK, width=6)
                draw.rounded_rectangle((mx, 725, mx + 125, 785), radius=24, fill=(165, 180, 252), outline=INK, width=6)
            lane_y = 590
        else:
            draw.rectangle((0, 0, W, H), fill=(153, 27, 27))
            draw.rectangle((0, 330, W, 860), fill=(220, 38, 38), outline=INK, width=7)
            for x in range(0, W, 120):
                draw.rounded_rectangle((x, 285, x + 116, 345), radius=18, fill=(248, 113, 113), outline=INK, width=5)
                draw.rounded_rectangle((x, 845, x + 116, 905), radius=18, fill=(248, 113, 113), outline=INK, width=5)
            lane_y = 595

        for i in range(8):
            fx = int((i * 130 + t_local * 210) % (W + 120) - 60)
            fy = lane_y - 160 + (i % 5) * 80
            draw.line([(fx, fy), (fx + 52, fy)], fill=(255, 255, 255), width=5)
        for i in range(4):
            px = int((i * 210 + t_local * 140) % (W + 140) - 70)
            py = lane_y - 115 + (i % 3) * 115
            draw.ellipse((px - 22, py - 22, px + 22, py + 22), fill=lighten(hero_color, 45), outline=INK, width=4)

        hx = int(145 + progress * (W - 290))
        hy = int(lane_y + math.sin(t_local * 7.0) * 20)
        draw_entity(draw, hx, hy, 112, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)

        loc_badge = sc.get("badge_text") or sc.get("location_label") or "JALUR TUBUH"
        draw_tilted_pill_badge(img, W // 2, 165, loc_badge, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=34)

    # 5. EQUATION_SPOTLIGHT (Persis 00:48 KOALESENSI: [A] + [B] ▶ [BOX HASIL] + Banner Kuning + Maskot Bersorak!)
    elif st == "equation_spotlight":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 13.0, c1, c2)
        ant_shape = sc.get("partner_shape") or "polyphenol"
        ant_color = hex_to_rgb(sc.get("partner_color"), (217, 119, 6))

        ey = 300
        # Left entity + plus sign + partner entity + yellow arrow + white result box
        draw_entity(draw, 115, ey, 54, shape=hero_shape, color=hero_color, emotion="happy", t_sec=t_local, with_arms=False)
        draw_outlined_text(draw, (198, ey), "+", get_font(54, True), fill=(255, 255, 255), stroke_w=7)
        draw_entity(draw, 282, ey, 54, shape=ant_shape, color=ant_color, emotion="angry", t_sec=t_local, with_arms=False)

        # Yellow triangle arrow
        tri = [(372, ey - 18), (402, ey), (372, ey + 18)]
        draw.polygon(tri, fill=(250, 204, 21), outline=INK, width=4)

        # Result white box on right
        bx0, by0, bx1, by1 = 442, ey - 84, 622, ey + 84
        draw.rounded_rectangle((bx0 + 6, by0 + 8, bx1 + 6, by1 + 8), radius=24, fill=INK)
        draw.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(255, 255, 255), outline=INK, width=7)
        draw_mini_icon(draw, (bx0 + bx1) // 2, (by0 + by1) // 2, 56, icon_name=sc.get("icon_right", "lock"), accent=hero_color)

        pop = ease_out_back(clamp(t_local / 0.40, 0.0, 1.0))
        draw_tilted_pill_badge(img, W // 2, 545, sc.get("badge_text") or "REAKSI KIMIA", bg_rgb=(250, 204, 21), angle_deg=-2.5, font_size=46, scale=pop)
        bob = math.sin(t_local * 7.5) * 12
        draw_entity(draw, W // 2, 790 + bob, 122, shape=hero_shape, color=hero_color, emotion=emo or "excited", t_sec=t_local)

    # 6. FLOWCHART_STEPS (Persis 00:36 KONDENSASI: [KOTAK 1] ▶ [KOTAK 2] ▶ [KOTAK 3] + Maskot!)
    elif st == "flowchart_steps":
        draw_sunburst(draw, W // 2, H // 2 - 40, 24, t_local * 12.0, c1, c2)
        steps = (sc.get("steps") or [
            {"label": "MASUK", "icon": "cup"},
            {"label": "REAKSI", "icon": "molecule"},
            {"label": "HASIL", "icon": "lock"},
        ])[:4]
        n = max(2, len(steps))
        box_s = 138 if n <= 3 else 124
        gap = 56 if n <= 3 else 36
        total_w = n * box_s + (n - 1) * gap
        start_x = (W - total_w) // 2
        box_y = 315

        lf = get_font(24 if n <= 3 else 20, bold=True)
        for i, stp in enumerate(steps):
            pop = ease_out_back(clamp((t_local - i * 0.30) / 0.35, 0.0, 1.0))
            if pop <= 0.05:
                continue
            bx = start_x + i * (box_s + gap) + box_s // 2
            by = box_y + box_s // 2
            hs = int((box_s / 2) * pop)
            draw.rounded_rectangle((bx - hs + 6, by - hs + 8, bx + hs + 6, by + hs + 8), radius=22, fill=INK)
            draw.rounded_rectangle((bx - hs, by - hs, bx + hs, by + hs), radius=22, fill=(255, 255, 255), outline=INK, width=7)
            draw_mini_icon(draw, bx, by, max(16, int(hs * 0.72)), icon_name=stp.get("icon", "molecule"), accent=hero_color)
            lbl = str(stp.get("label") or f"TAHAP {i+1}").strip().upper()[:13]
            draw_outlined_text(draw, (bx, box_y + box_s + 36), lbl, lf, fill=(255, 255, 255), stroke_w=5)
            if i < n - 1:
                ax = start_x + (i + 1) * box_s + i * gap + gap // 2
                draw.polygon([(ax - 12, by - 16), (ax + 14, by), (ax - 12, by + 16)], fill=(250, 204, 21), outline=INK, width=4)

        if sc.get("badge_text"):
            draw_tilted_pill_badge(img, W // 2, 570, sc["badge_text"], bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)
        bob = math.sin(t_local * 6.5) * 10
        draw_entity(draw, W // 2, 785 + bob, 118, shape=hero_shape, color=hero_color, emotion=emo or "excited", t_sec=t_local)

    # 7. INTERACTION_MECHANISM (Kelasi / Blokir Pintu Sel / Gabung / Pisah)
    elif st == "interaction_mechanism":
        mode = str(sc.get("interaction_mode") or "trap_bind").lower()
        draw_sunburst(draw, W // 2, 560, 24, t_local * 10.0, c1, c2)

        ant_shape = sc.get("partner_shape") or "polyphenol"
        ant_color = hex_to_rgb(sc.get("partner_color"), (217, 119, 6))
        ant_label = sc.get("partner_label") or "SENYAWA"

        if "barrier" in mode or "block" in mode or "wall" in mode:
            wall_y = 665
            draw.rectangle((0, wall_y, W, H), fill=(244, 152, 168), outline=INK, width=7)
            draw.rectangle((W // 2 - 48, wall_y - 4, W // 2 + 48, wall_y + 150), fill=(255, 241, 242), outline=INK, width=6)
            draw_outlined_text(draw, (W // 2, wall_y + 185), str(sc.get("barrier_label") or "PINTU SERAP SEL").upper()[:22], get_font(26, True), fill=(255, 255, 255), stroke_w=5)
            bounce = abs(math.sin(t_local * 4.5)) * 75
            cy_b = wall_y - 135 - bounce
            draw_entity(draw, W // 2 - 58, cy_b, 86, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, W // 2 + 58, cy_b, 84, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock", t_sec=t_local, with_arms=False)
            if bounce < 25:
                draw_outlined_text(draw, (W // 2, wall_y - 12), "X", get_font(78, True), fill=(239, 68, 68), stroke_w=8)
            draw_tilted_pill_badge(img, W // 2, 200, sc.get("badge_text") or "TERLALU BESAR!", bg_rgb=(250, 204, 21), angle_deg=-2.5, font_size=38)

        elif "separate" in mode or "filter" in mode:
            # Exact 00:24 of video_2.mp4: rising hero + left-behind companions with tilted labels!
            draw_sunburst(draw, W // 2, 420, 24, t_local * 8.0, c1, c2)
            draw.rectangle((0, 740, W, H), fill=darken(c1, 22), outline=INK, width=7)
            for dx in range(20, W - 20, 44):
                draw.line([(dx, 560), (dx + 24, 560)], fill=(255, 255, 255), width=6)
            hy = int(680 - ease_out_cubic(progress) * 320)
            draw_entity(draw, W // 2, hy, 102, shape=hero_shape, color=hero_color, label=hero_label, emotion="happy", t_sec=t_local)
            comps = sc.get("left_behind") or [ant_label, "RESIDU"]
            positions = [175, 545] if len(comps) <= 2 else [150, 360, 570]
            for idx_cp, (px, clbl) in enumerate(zip(positions, comps[:3])):
                draw_entity(draw, px, 745 + math.sin(t_local * 4 + idx_cp) * 6, 54, shape=ant_shape, color=ant_color, emotion="shock", t_sec=t_local, with_arms=False)
                draw_tilted_pill_badge(img, px, 645, str(clbl)[:12], bg_rgb=(250, 204, 21) if idx_cp == 0 else (255, 255, 255), angle_deg=-2.0 + idx_cp * 3.0, font_size=26)

        elif "merge" in mode or "combine" in mode:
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
            # TRAP_BIND: molecule moves in and locks onto target with glowing golden bonds!
            p_move = ease_out_cubic(clamp(progress / 0.55, 0.0, 1.0))
            sep = int(195 - p_move * 105)
            hx_l, hx_r = W // 2 - sep, W // 2 + sep
            cy_m = 585 + math.sin(t_local * 5.0) * 10
            if p_move > 0.70:
                for off_y in (-28, 0, 28):
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=(250, 204, 21), width=12)
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=INK, width=5)
            draw_entity(draw, hx_l, cy_m, 102, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, hx_r, cy_m, 94, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock" if p_move > 0.7 else "sweat", t_sec=t_local, with_arms=False)
            if p_move > 0.72:
                draw_mini_icon(draw, W // 2, cy_m - 125, 44, icon_name="lock", accent=hero_color)
            draw_tilted_pill_badge(img, W // 2, 225, sc.get("badge_text") or "IKATAN KELASI!", bg_rgb=(250, 204, 21), angle_deg=-2.2, font_size=40)

    # 8. TERM_SPOTLIGHT (Persis 00:20 EVAPORASI: Kotak Diagram Mini + Banner Kuning Miring + Maskot!)
    elif st == "term_spotlight":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 14.0, c1, c2)
        bx0, by0, bx1, by1 = 92, 165, W - 92, 465
        draw.rounded_rectangle((bx0 + 8, by0 + 10, bx1 + 8, by1 + 10), radius=24, fill=INK)
        draw.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(224, 244, 255), outline=INK, width=7)

        diag_a = sc.get("diagram_left") or hero_label or "A"
        diag_b = sc.get("diagram_right") or sc.get("partner_label") or "B"
        draw_mini_icon(draw, bx0 + 112, (by0 + by1) // 2 - 12, 54, icon_name=sc.get("icon_left", "molecule"), accent=hero_color)
        draw_outlined_text(draw, (bx0 + 112, by1 - 36), str(diag_a).upper()[:12], get_font(20, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=3)
        ax_shift = math.sin(t_local * 7.0) * 8
        draw_cartoon_arrow(draw, W // 2 - 58 + ax_shift, (by0 + by1) // 2 - 12, W // 2 + 58 + ax_shift, (by0 + by1) // 2 - 12, fill=(250, 204, 21), shaft_w=18, head_w=42, head_len=34)
        draw_mini_icon(draw, bx1 - 112, (by0 + by1) // 2 - 12, 54, icon_name=sc.get("icon_right", "lock"), accent=c1)
        draw_outlined_text(draw, (bx1 - 112, by1 - 36), str(diag_b).upper()[:12], get_font(20, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=3)

        pop = ease_out_back(clamp(t_local / 0.40, 0.0, 1.0))
        draw_tilted_pill_badge(img, W // 2, 565, sc.get("badge_text") or "MEKANISME", bg_rgb=(250, 204, 21), angle_deg=-2.6, font_size=46, scale=pop)
        bob = math.sin(t_local * 7.0) * 12
        draw_entity(draw, W // 2, 795 + bob, 118, shape=hero_shape, color=hero_color, emotion=emo or "excited", t_sec=t_local)

    # 9. GAUGE_SHIFT (Persis 00:28 MAKIN TINGGI: Termometer + Panah Kuning + Maskot!)
    elif st == "gauge_shift":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 9.0, c1, c2)
        direction = str(sc.get("direction") or "down").lower()
        going_up = direction in ("up", "naik", "increase", "high")

        gx = 152
        gy_top, gy_bot = 310, 810
        draw.rounded_rectangle((gx - 28, gy_top, gx + 28, gy_bot), radius=28, fill=(248, 250, 252), outline=INK, width=7)
        start_lvl = 0.22 if going_up else 0.86
        end_lvl = 0.88 if going_up else 0.24
        cur_lvl = start_lvl + (end_lvl - start_lvl) * ease_out_cubic(progress)
        fill_y = int(gy_bot - (gy_bot - gy_top - 40) * cur_lvl)
        fill_col = (239, 68, 68) if going_up else (99, 102, 241)
        draw.rounded_rectangle((gx - 18, fill_y, gx + 18, gy_bot - 6), radius=16, fill=fill_col)
        draw.ellipse((gx - 48, gy_bot - 42, gx + 48, gy_bot + 54), fill=fill_col, outline=INK, width=7)
        for ty in range(gy_top + 45, gy_bot - 50, 55):
            draw.line([(gx + 28, ty), (gx + 46, ty)], fill=INK, width=5)

        arr_x = W - 118
        if going_up:
            draw_cartoon_arrow(draw, arr_x, 825, arr_x, 340, fill=(250, 204, 21), shaft_w=26, head_w=64, head_len=54)
        else:
            draw_cartoon_arrow(draw, arr_x, 340, arr_x, 825, fill=(250, 204, 21), shaft_w=26, head_w=64, head_len=54)

        draw_tilted_pill_badge(img, W // 2 + 20, 205, sc.get("badge_text") or ("MAKIN TINGGI" if going_up else "TURUN DRASTIS"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=40)
        if sc.get("meter_label"):
            draw_outlined_text(draw, (W // 2 + 20, 325), str(sc["meter_label"]).upper()[:20], get_font(34, True), fill=(255, 255, 255), stroke_w=6)
        bob = math.sin(t_local * 8.0) * 10
        draw_entity(draw, W // 2 + 12, 600 + bob, 118, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo or "sweat", t_sec=t_local)

    # 10. BIG_STAT_IMPACT (Persis 00:52: ANGKA BESAR / LABEL / = / [BANNER KUNING] + Maskot!)
    elif st == "big_stat_impact":
        draw_sunburst(draw, W // 2, H // 2, 24, t_local * 14.0, c1, c2)
        stat_num = str(sc.get("stat_number") or "60%").strip().upper()[:14]
        stat_sub = str(sc.get("stat_label") or "EFEK KLINIS").strip().upper()[:22]
        stat_res = str(sc.get("badge_text") or "DAMPAK NYATA").strip().upper()[:24]

        pop = ease_out_back(clamp(t_local / 0.45, 0.0, 1.0))
        draw_outlined_text(draw, (W // 2, 185), stat_num, get_font(max(44, int(86 * pop)), bold=True), fill=(255, 255, 255), stroke_w=10)
        draw_outlined_text(draw, (W // 2, 265), stat_sub, get_font(32, bold=True), fill=(255, 255, 255), stroke_w=6)
        draw_outlined_text(draw, (W // 2, 330), "=", get_font(56, bold=True), fill=(255, 255, 255), stroke_w=8)
        draw_tilted_pill_badge(img, W // 2, 415, stat_res, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=36, scale=pop)

        draw_entity(draw, W // 2, 715, int(146 * (0.90 + 0.14 * pop)), shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)

    # 11. OUTRO_PUNCHLINE (Persis 01:04 video referensi: Close-Up Karakter Manusia Template yang SAMA + Pink Sunburst + ?!/!!)
    else:
        p_c1, p_c2 = PALETTES["pink"]
        img = Image.new("RGB", (W, H), p_c1)
        draw = ImageDraw.Draw(img)
        draw_sunburst(draw, W // 2, H // 2 - 40, 24, t_local * 16.0, p_c1, p_c2)

        # Exact SAME template human character close-up!
        draw_consistent_human(
            draw,
            cx=W // 2,
            cy=745,
            scale=1.18,
            emotion=emo if emo in ("happy", "smile", "sweat", "shock") else "sweat",
            is_doctor=bool(sc.get("is_doctor", False)),
            shirt_rgb=prodi_meta["shirt_color"],
            t_sec=t_local,
            closeup=True,
        )
        # Iconic yellow ?! / !! comic symbols top-right of head (exact 01:04!)
        draw_outlined_text(draw, (575, 420 + math.sin(t_local * 8) * 6), "?!", get_font(86, True), fill=(250, 204, 21), stroke_w=10)

        tip = sc.get("badge_text") or "INGAT INI YA!"
        draw_tilted_pill_badge(img, W // 2, 200, tip, bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=42)
        if sc.get("sub_text"):
            draw_outlined_text(draw, (W // 2, 295), str(sc["sub_text"]).upper()[:32], get_font(28, True), fill=(255, 255, 255), stroke_w=6)

    return img


# ==============================================================================
# 4. BANK API GEMINI, TTS 3-LAPIS, SUBTITLE KARAOKE & PIPE FFmpeg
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
        "User-Agent": "LentiformReelsBot/4.1",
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
    req.add_header("User-Agent", "LentiformReelsBot/4.1")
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
                print(f"   -> Storyboard vektor v4.1 berhasil dibuat memakai Key#{key_num} ({model})")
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
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TikTokSub,DejaVu Sans,42,&H00FFFFFF,&H00FFFFFF,&H00121826,&H96121826,1,0,0,0,100,100,0,0,1,6,2,2,42,42,205,1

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
            toks = [t.strip().upper() for t in sc["narration"].split() if t.strip()]
            weights = [max(2, len(t) + (5 if t.endswith((".", "!", "?")) else (2 if t.endswith(",") else 0))) for t in toks]
            total_w = sum(weights) or 1
            timed = []
            tc = cursor + 0.04
            for t, wt in zip(toks, weights):
                dt = speech_dur * (wt / total_w)
                timed.append({"w": t, "t0": tc, "t1": tc + dt})
                tc += dt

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
                    parts.append(f"{YELLOW}{w_esc}{WHITE}" if j == wi else w_esc)
                phrase = " ".join(parts)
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
        exact_dur = n_frames / float(FPS)
        sc["duration"] = exact_dur
        clip_path = work_dir / f"clip_{idx}.mp4"
        err_log = work_dir / f"ffmpeg_clip_{idx}.log"

        cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-i", str(sc["audio_path"]),
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", "apad",
            "-t", f"{exact_dur:.4f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            str(clip_path),
        ]

        with open(err_log, "w", encoding="utf-8") as ferr:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=ferr)
            assert proc.stdin is not None
            try:
                for fi in range(n_frames):
                    t_local = fi / float(FPS)
                    frame = render_scene_frame(sc, hero, prodi_meta, t_local, exact_dur, video_title)
                    if frame.mode != "RGB" or frame.size != (W, H):
                        frame = frame.convert("RGB").resize((W, H))
                    if not poster_saved and idx == 0 and fi == min(n_frames - 1, int(FPS * 1.1)):
                        frame.save(poster_jpg, format="JPEG", quality=92)
                        poster_saved = True
                    try:
                        proc.stdin.write(frame.tobytes())
                    except BrokenPipeError:
                        break
            finally:
                try:
                    proc.stdin.flush()
                except Exception:
                    pass
                try:
                    proc.stdin.close()
                except Exception:
                    pass
            ret = proc.wait()

        if ret != 0 or not clip_path.exists() or clip_path.stat().st_size < 1000:
            err_txt = err_log.read_text(encoding="utf-8", errors="ignore").strip()[-600:]
            raise RuntimeError(f"FFmpeg gagal merender adegan {idx + 1} (exit {ret}): {err_txt}")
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
        "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True)


# ==============================================================================
# 5. PROMPT STORYBOARD KETAT PER PRODI (ANTI SALAH PRODI!)
# ==============================================================================

def build_prompt(prodi_id: str, recent_titles: list):
    meta = PRODI_META[prodi_id]
    titles_txt = "\n".join(f"- {t}" for t in recent_titles[:30]) or "- (Belum ada)"
    return f"""Kamu adalah sutradara animasi sains vektor 2D bergaya TikTok viral (@ceritakedukanbukit — "Perjalanan Air Hujan") khusus untuk program studi **{meta['label']}** ({meta['audience']}) di Indonesia.

ATURAN PRODI KETAT (WAJIB DIPATUHI 100%):
- Ruang lingkup WAJIB untuk {meta['label']}: {meta['allowed_scope']}
- LARANGAN KERAS: {meta['forbidden_scope']}
- JIKA kamu melanggar ruang lingkup prodi di atas, video dianggap GAGAL!

TUJUAN CERITA:
Buat 1 video Reels SINGKAT (38-48 detik, 8 adegan cepat) yang SUPER DETAIL, ILMIAH, KOMPLEKS, namun sangat asyik diikuti dengan menjadikan 1 molekul/ion/sel/senyawa sebagai TOKOH UTAMA ("Kenalin, ini..."), lalu mengikuti perjalanannya tahap demi tahap hingga reaksi kimianya dan penutup yang praktis!

GAYA NARASI WAJIB:
- Gaya bercerita santai tapi pintar (1 kalimat padat 9-15 kata per adegan!).
- WAJIB memuat detail ilmiah nyata (nama senyawa, rumus kimia, gugus fungsi -OH/-COOH/-NH2, muatan ion, nama proses resmi seperti Kelasi, Vasokonstriksi, Demineralisasi, Glukuronidasi, dll.) yang dijelaskan dengan alur visual jelas.
- ZERO emoji. 100% akurat secara ilmiah.

Judul yang SUDAH ADA (WAJIB buat topik baru yang benar-benar berbeda):
{titles_txt}

Keluarkan HARUS berupa 1 objek JSON valid persis dengan skema berikut:
{{
  "topic": "Nama departemen/bidang singkat (maks 3 kata)",
  "title": "Judul besar singkat di layar pembuka (maks 34 karakter, contoh untuk prodi ini: {meta['example_title']})",
  "accent": "{meta['accent']}",
  "hero": {{
    "name": "Nama tokoh utama singkat (contoh: {meta['example_hero']})",
    "symbol": "Simbol pendek di lencana tokoh (maks 8 karakter, contoh: Fe2+ / O2 / Ca2+ / ATP)",
    "formula": "Rumus kimia atau identitas ilmiah tokoh",
    "shape": "PILIH SALAH SATU: ion | polyphenol | rbc | wbc | bacteria | virus | neuron | tooth | droplet | pill | heart | brain | cat | dog",
    "color": "Kode hex warna cerah tokoh (contoh: #38BDF8 atau #EF4444 atau #F59E0B)"
  }},
  "scenes": [
    {{
      "scene_type": "PILIH SALAH SATU: everyday_intro | hero_intro | pathway_flow | chemical_anatomy | interaction_mechanism | equation_spotlight | flowchart_steps | term_spotlight | gauge_shift | big_stat_impact | outro_punchline",
      "palette": "PILIH SALAH SATU: blue | teal | orange | purple | pink | green | red | navy",
      "emotion": "PILIH SALAH SATU: happy | smile | excited | shock | sweat | angry | sad | dizzy",
      "narration": "1-2 kalimat pendek padat Bahasa Indonesia lisan yang mengalir (9-15 kata saja per adegan!)",
      "badge_text": "Teks pendek untuk banner kuning miring (maks 22 karakter)",
      "sub_text": "Subteks opsional singkat (maks 26 karakter)",
      "prop_icon": "Khusus everyday_intro: cup | food | tooth | pill | blood | cat | clock",
      "is_doctor": false,
      "chemical_name": "Khusus chemical_anatomy: nama senyawa yang dibedah strukturnya (contoh: {meta['example_chem']})",
      "formula": "Khusus chemical_anatomy: rumus kimia singkatnya",
      "molecule_color": "#D97706",
      "functional_groups": ["-OH", "-OH", "-OH", "-OH", "O", "-OH"],
      "callouts": ["CINCIN FENOL", "GUGUS -OH AKTIF", "SITUS IKAT"],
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
      "partner_label": "SENYAWA B",
      "barrier_label": "PINTU SERAP SEL",
      "left_behind": ["ZAT A", "ZAT B"],
      "diagram_left": "ZAT A",
      "diagram_right": "HASIL",
      "icon_left": "molecule",
      "icon_right": "lock",
      "direction": "Khusus gauge_shift: up | down",
      "meter_label": "TURUN 60%",
      "stat_number": "60%",
      "stat_label": "DAMPAK KLINIS"
    }}
  ],
  "quiz": {{
    "question": "1 pertanyaan singkat menguji inti mekanisme ilmiah dari video ini",
    "options": ["Pilihan A", "Pilihan B", "Pilihan C"],
    "answerIndex": 1,
    "explanation": "Penjelasan 1 kalimat padat dan akurat mengapa pilihan tersebut benar"
  }}
}}

URUTAN WAJIB 8 ADEGAN (SUPER DETAIL & KOMPLEKS):
1. `everyday_intro` (kebiasaan nyata sehari-hari sesuai prodi {meta['label']} + zoom ke tokoh utama)
2. `hero_intro` ("Kenalin, ini..." perkenalan tokoh utama + rumus/perannya)
3. `pathway_flow` (perjalanan tokoh masuk ke jaringan/saluran tubuh yang tepat)
4. `chemical_anatomy` (BEDAH STRUKTUR KIMIA NYATA lengkap dengan gugus fungsi & 3 label penunjuk)
5. `interaction_mechanism` (aksi interaksi biokimia nyata antara 2 molekul/sel)
6. `equation_spotlight` ATAU `flowchart_steps` (persamaan `[A] + [B] > [HASIL]` atau alur 3-4 kotak + banner istilah ilmiah kuning miring!)
7. `gauge_shift` ATAU `big_stat_impact` (meteran bergerak naik/turun atau persamaan angka statistik besar!)
8. `outro_punchline` (penutup praktis & ngena dengan karakter manusia yang sama persis!)"""


async def produce_one_reel(db, repo, gh_token, release_id, keys, prodi_id, recent_titles):
    meta = PRODI_META[prodi_id]
    print(f"=== LENTIFORM VECTOR 2D ENGINE v4.1-FIX (0% AI RASTER) | Prodi: {meta['label']} ===")
    print(f"[STEP 1/5] Menyusun storyboard animasi vektor 8 adegan via Bank API Gemini ({meta['label']})...")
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
        print(f"   -> Selesai render animasi vektor v4.1: {mp4_mb:.2f} MB ({total_dur} detik, {FPS} FPS)")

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
            "seriesStyle": "lentiform-vector-2d-v41",
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }

        print("[STEP 5/5] Menyimpan metadata & Mini-Quiz ke Cloud Firestore (`lentiform_reels`)...")
        db.collection("lentiform_reels").document(reel_id).set(doc)
        recent_titles.insert(0, doc["title"])
        print(f"[SUKSES v4.1] [{doc['prodi']}] {doc['title']} -> {video_url}")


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
