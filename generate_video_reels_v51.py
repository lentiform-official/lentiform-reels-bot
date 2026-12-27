#!/usr/bin/env python3
"""
Lentiform Auto Reels Producer — GitHub Releases Edition v5.1 (10/Day + Monthly Auto-Reset 300/Month) (Dynamic Story Cinema Engine — "Semesta Raka")
Perubahan total dari v4.1 agar SETIAP video yang di-scroll terasa unik, hidup, detail, dan tidak pernah "plek ketiplek":
- 100% ANIMASI VEKTOR 2D 30 FPS (0% AI raster -> wajah Raka 100% konsisten, 0% kepala hilang, 0% teks acak)
- SEMESTA RAKA KONSISTEN, AKSI & LOKASI BEDA-BEDA:
  * Raka tetap 1 karakter yang sama, tetapi kostum (kasual, jas dokter, scrub dokter gigi, scrub dokter hewan, olahraga, piyama),
    pose (berdiri, duduk makan/minum, gendong kucing/anjing, sikat gigi, lari, rebahan, memeriksa pasien, menunjuk papan, kaget),
    dan lokasi syutingnya berubah-ubah sesuai cerita (11 latar lokasi penuh: Kafe, Ruang Tamu, Kamar Malam, Taman Kota,
    Klinik/IGD, Klinik Gigi, Klinik Hewan, Kamar Mandi, Dapur, Trek Lari, Lab Biokimia)!
- 5 FORMAT ALUR VIDEO BERBEDA (dipilih bervariasi per video — tidak pernah urutan kaku yang sama terus!):
  1) story_adventure : Kejadian Raka -> Masuk Organ -> Bedah Kimia -> Aksi Molekul -> Dampak -> Penutup Raka
  2) myth_vs_fact    : Split-Screen Mitos vs Fakta -> Mekanisme Nyata -> Bedah Kimia -> Perbandingan -> Tips Raka
  3) medical_detective: Kasus Pasien/Hewan -> Investigasi Organ -> Bukti Molekul -> Aksi Biokimia -> Solusi Raka
  4) minute_timeline : Kejadian Awal -> Timeline Menit demi Menit -> Reaksi Kimia -> Grafik/Meteran -> Penutup
  5) bio_duel        : Duel 2 Kubu (VS) -> Kenalan Tokoh -> Arena Pertarungan Sel/Reseptor -> Hasil Statistik -> Tips Raka
- 5 STRUKTUR KIMIA AKURAT (tidak lagi 4 segi enam merah terus!):
  * linear_chain (Asam Laktat, Etanol, Glukosa, Asam Lemak)
  * single_benzene (Parasetamol, Aspirin, Dopamin, Adrenalin)
  * purine_bicyclic (Kafein, Teobromin, Adenosin, Serotonin)
  * polyphenol_multi (Tanin, Flavonoid, Kurkumin)
  * ionic_crystal (Hidroksiapatit Ca10, Fluorapatit, Ion Fe2+/Mg2+)
- 6 GAYA LATAR BELAKANG VARIATIF: sunburst, grid_lab, polka_comic, dark_blueprint, split_duel, gradient_soft
- AUTO-FIT TEXT ENGINE: ukuran font otomatis mengecil jika istilah medis panjang (mustahil teks terpotong di tepi layar!)
- ANTI-DUPLIKAT LINTAS PRODI + BATASAN PRODI KETAT (Kedokteran Umum vs Kedokteran Gigi vs Kedokteran Hewan)
- TRANSISI SLIDE/ZOOM MULUS + SUBTITLE KARAOKE TUNGGAL DI BAWAH (PUTIH + KUNING EMAS)
- FFmpeg `apad` + durasi presisi (anti BrokenPipeError!)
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
# 1. KONSTANTA, PALET WARNA, FORMAT VIDEO & KONFIGURASI PRODI
# ==============================================================================

W, H = 720, 1280
FPS = 30
INK = (20, 26, 40)

PALETTES = {
    "blue":   ((34, 144, 224), (62, 174, 246)),
    "teal":   ((18, 152, 134), (42, 184, 164)),
    "orange": ((242, 124, 28), (255, 156, 66)),
    "purple": ((102, 78, 212), (130, 108, 238)),
    "pink":   ((236, 98, 148), (250, 132, 174)),
    "green":  ((40, 172, 98),  (66, 198, 124)),
    "red":    ((214, 58, 72),  (238, 88, 102)),
    "amber":  ((217, 119, 6),  (245, 158, 11)),
    "navy":   ((22, 40, 78),   (36, 62, 114)),
    "mint":   ((20, 184, 166), (94, 234, 212)),
    "coral":  ((244, 96, 86),  (252, 134, 122)),
    "indigo": ((55, 48, 163),  (79, 70, 229)),
}

STORY_FORMATS = [
    {
        "id": "story_adventure",
        "name": "Cerita Keseharian Raka",
        "opening_guide": "Mulai dengan adegan `story_scene` Raka mengalami kejadian nyata sehari-hari (di kafe, ruang tamu, taman, kamar malam, dapur, atau trek lari) — JANGAN di depan tembok kosong!",
        "sequence_hint": [
            "story_scene (Raka mengalami kejadian/kebiasaan nyata di lokasi spesifik)",
            "organ_zoom (Kamera masuk ke organ target yang terdampak di tubuh)",
            "chemical_blueprint (Bedah struktur kimia akurat sesuai tipe molekulnya)",
            "battle_arena (Aksi interaksi biokimia nyata antar molekul/sel/reseptor)",
            "pathway_journey ATAU flowchart_steps (Alur perjalanan atau tahapan reaksi)",
            "gauge_meter ATAU big_stat_card (Dampak terukur atau angka klinis)",
            "story_scene (Raka di lokasi berbeda/lanjutannya dengan reaksi & tips praktis!)"
        ],
    },
    {
        "id": "myth_vs_fact",
        "name": "Duel Mitos vs Fakta",
        "opening_guide": "Mulai LANGSUNG dengan `split_compare` (layar terbelah 2: anggapan yang sering salah vs kenyataan ilmiahnya) sebagai hook visual yang beda dari biasanya!",
        "sequence_hint": [
            "split_compare (Hook langsung: Mitos/Kebiasaan Salah vs Fakta Klinis!)",
            "story_scene (Raka mencoba/menemui situasi nyatanya di lokasi yang cocok)",
            "pathway_journey (Masuk ke jaringan/saluran biologis tempat kejadian)",
            "chemical_blueprint (Bedah molekul kunci dengan layout kimia yang akurat)",
            "battle_arena (Mekanisme interaksi nyata: kunci reseptor / ikatan / blokade)",
            "big_stat_card ATAU gauge_meter (Bukti angka/perubahan fisiologis)",
            "story_scene (Penutup Raka memberi cara yang benar di kehidupan sehari-hari)"
        ],
    },
    {
        "id": "medical_detective",
        "name": "Detektif Kasus Klinik Raka",
        "opening_guide": "Mulai dengan `story_scene` Raka sedang menghadapi kasus unik di klinik/IGD/klinik gigi/klinik hewan atau bertemu pasien/kucing/anjing dengan gejala mengejutkan!",
        "sequence_hint": [
            "story_scene (Kasus pembuka Raka bersama pasien/hewan/gejala unik)",
            "organ_zoom (Investigasi organ mana yang jadi TKP utama)",
            "timeline_stage (Kronologi bertahap apa yang terjadi dari awal sampai parah)",
            "chemical_blueprint (Identifikasi 'tersangka' senyawa/molekul aslinya)",
            "battle_arena (Rekonstruksi interaksi biokimia di tingkat sel)",
            "flowchart_steps (Rantai sebab-akibat dari pemicu ke gejala klinis)",
            "story_scene (Raka menutup kasus dengan penanganan/pencegahan klinis)"
        ],
    },
    {
        "id": "minute_timeline",
        "name": "Timeline Menit demi Menit",
        "opening_guide": "Mulai dengan `story_scene` Raka mengonsumsi/melakukan pemicu (minum kopi, makan manis, olahraga, begadang, dll.), lalu langsung masuk ke hitungan waktu!",
        "sequence_hint": [
            "story_scene (Detik 0: Raka melakukan pemicu di lokasi nyata)",
            "timeline_stage (Perjalanan waktu: Menit ke-5 -> Menit ke-20 -> Jam ke-1)",
            "pathway_journey (Aliran zat/sinyal melewati pembuluh darah / usus / saraf / enamel)",
            "chemical_blueprint (Struktur kimia akurat senyawa penggeraknya)",
            "gauge_meter (Lonjakan atau penurunan kadar/pH/tekanan secara real-time)",
            "split_compare (Perbandingan kondisi normal vs setelah reaksi terjadi)",
            "story_scene (Raka menunjukkan timing terbaik / jeda aman di akhir)"
        ],
    },
    {
        "id": "bio_duel",
        "name": "Duel Biokimia (A vs B)",
        "opening_guide": "Mulai dengan `battle_arena` atau `split_compare` yang mempertemukan 2 kubu biokimia secara dramatis, lalu baru perlihatkan dampaknya pada Raka!",
        "sequence_hint": [
            "split_compare (Perkenalan 2 kubu berlawanan: Pelindung vs Perusak / Zat A vs Zat B)",
            "story_scene (Bagaimana Raka tanpa sadar memicu duel ini di dunia nyata)",
            "chemical_blueprint (Senjata rahasia molekulnya: gugus fungsi & struktur akurat)",
            "battle_arena (Pertarungan langsung di reseptor / membran / permukaan jaringan)",
            "organ_zoom (Efek duel ini pada organ utama)",
            "big_stat_card (Skor / persentase dampak nyatanya)",
            "story_scene (Raka menutup dengan strategi memenangkan duel ini)"
        ],
    },
]

PRODI_META = {
    "kedokteran": {
        "label": "Kedokteran",
        "audience": "mahasiswa Kedokteran dan audiens muda yang menyukai mekanisme medis klinis detail",
        "accent": "#38BDF8",
        "default_palette": "blue",
        "gemini_voices": ["Kore", "Puck", "Aoede", "Charon", "Zephyr"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "default_outfit": "doctor_coat",
        "allowed_scope": (
            "MURNI KEDOKTERAN UMUM MANUSIA — pilih topik beragam dari: "
            "kafein memblokir reseptor adenosin di otak, tanin teh mengikat zat besi Fe2+ di usus, "
            "asam lambung HCl & refluks GERD, mekanisme menggigil & prostaglandin saat demam, "
            "lonjakan insulin-glukosa bikin ngantuk habis makan nasi (food coma), "
            "alkohol menghambat hormon ADH bikin sering buang air kecil, "
            "kram otot & metabolisme anaerob saat lari, vasokonstriksi saat mimisan/kompres dingin, "
            "histamin & sel mast pada reaksi alergi bersin-bersin, dopamin & kortisol saat begadang, "
            "penggumpalan darah trombosit & fibrin, tekanan darah tinggi pada stroke iskemik."
        ),
        "forbidden_scope": (
            "DILARANG KERAS membahas kesehatan gigi/mulut (enamel, karies, sikat gigi, fluorida, gusi) "
            "dan DILARANG membahas kesehatan hewan/kucing/anjing!"
        ),
        "preferred_locations": ["cafe_table", "bedroom_night", "gym_jogging", "hospital_er", "kitchen_dining", "park_outdoor", "lab_microscope"],
    },
    "kedokteran-gigi": {
        "label": "Kedokteran Gigi",
        "audience": "mahasiswa Kedokteran Gigi dan audiens muda yang menyukai sains kesehatan gigi dan mulut",
        "accent": "#2DD4BF",
        "default_palette": "teal",
        "gemini_voices": ["Aoede", "Kore", "Zephyr", "Puck"],
        "edge_voices": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
        "default_outfit": "dentist_scrubs",
        "allowed_scope": (
            "MURNI KEDOKTERAN GIGI & MULUT — pilih topik beragam dari: "
            "ion fluorida mengubah hidroksiapatit menjadi fluorapatit tahan asam, "
            "kenapa jangan langsung sikat gigi habis minum kopi/jus jeruk (erosi enamel lunak), "
            "teori hidrodinamik cairan tubulus dentin penyebab gigi ngilu saat minum es, "
            "peran buffer bikarbonat & lisozim air liur (saliva) menetralkan pH mulut, "
            "biofilm plak bakteri yang mengeras bersama kalsium saliva jadi karang gigi (kalkulus), "
            "bakteri anaerob penghasil senyawa sulfur volatil (H2S) penyebab bau mulut bangun tidur, "
            "radang gusi berdarah (gingivitis) akibat toksin plak di sulkus gingiva, "
            "pulpitis saraf gigi berdenyut karena tekanan di ruang pulpa tertutup."
        ),
        "forbidden_scope": "DILARANG membahas penyakit hewan atau organ dalam di luar rongga mulut/gigi!",
        "preferred_locations": ["bathroom_mirror", "dental_clinic", "cafe_table", "kitchen_dining", "bedroom_night", "lab_microscope"],
    },
    "kedokteran-hewan": {
        "label": "Kedokteran Hewan",
        "audience": "mahasiswa Kedokteran Hewan dan pecinta satwa yang menyukai biologi & klinis hewan",
        "accent": "#34D399",
        "default_palette": "green",
        "gemini_voices": ["Puck", "Charon", "Kore", "Aoede"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "default_outfit": "vet_scrubs",
        "allowed_scope": (
            "MURNI KEDOKTERAN HEWAN & BIOLOGI SATWA — pilih topik beragam dari: "
            "keracunan teobromin cokelat pada anjing karena metabolisme hati yang lambat, "
            "mata kucing menyala dalam gelap berkat lapisan pantul tapetum lucidum, "
            "anjing terengah-engah (panting) untuk evaporasi panas karena kelenjar keringat hanya di bantalan kaki, "
            "bahaya bawang merah/putih (senyawa tiosulfat) yang memecah sel darah merah anjing & kucing (anemia Heinz body), "
            "kenapa kucing dewasa sering diare kalau minum susu sapi (defisiensi enzim laktase), "
            "dengkuran kucing (purring 25-50 Hz) membantu relaksasi & regenerasi tulang, "
            "fermentasi mikroba di rumen 4 lambung sapi untuk mencerna selulosa rumput, "
            "kenapa anggur/kismis (asam tartarat) merusak tubulus ginjal anjing, "
            "bahaya bunga lily bagi ginjal kucing."
        ),
        "forbidden_scope": "DILARANG membahas topik kedokteran manusia biasa atau sikat gigi manusia!",
        "preferred_locations": ["home_living", "vet_clinic", "park_outdoor", "kitchen_dining", "bedroom_night", "lab_microscope"],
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
    size = max(12, int(size))
    key = (size, bool(bold))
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
                font = ImageFont.truetype(fp, size)
                break
            except Exception:
                pass
    _FONT_CACHE[key] = font
    return font


def fit_font(draw, text: str, max_width: int, start_size: int, min_size: int = 16, bold: bool = True):
    """Auto-shrink font agar teks medis sepanjang apa pun TIDAK PERNAH terpotong keluar layar."""
    txt = str(text or "")
    for sz in range(int(start_size), int(min_size) - 1, -2):
        f = get_font(sz, bold=bold)
        bb = draw.textbbox((0, 0), txt, font=f)
        if (bb[2] - bb[0]) <= max_width:
            return f
    return get_font(min_size, bold=bold)


def sanitize_badge(raw_text: str, fallback: str = "FAKTA KLINIS", max_len: int = 28) -> str:
    txt = re.sub(r"\s+", " ", str(raw_text or "")).strip()
    bad = {"", "equation", "badge", "title", "headline", "none", "null", "n/a", "placeholder", "label"}
    if txt.lower() in bad:
        txt = fallback
    return txt.upper()[:max_len]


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


def draw_outlined_text(draw, pos, text, font, fill=(255, 255, 255), stroke_color=INK, stroke_w=5, anchor="mm", align="center"):
    draw.text(pos, text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_color, anchor=anchor, align=align)


# ==============================================================================
# 2. ENGINE LATAR BELAKANG VARIATIF (6 GAYA GRAFIS + 11 LOKASI SYUTING RAKA)
# ==============================================================================

def draw_styled_bg(draw, bg_style: str, c1, c2, t_sec: float, cx=W // 2, cy=H // 2 - 40):
    st = str(bg_style or "sunburst").lower()
    if st == "grid_lab":
        draw.rectangle((0, 0, W, H), fill=c1)
        off = int((t_sec * 16) % 44)
        for x in range(-44 + off, W + 44, 44):
            draw.line([(x, 0), (x, H)], fill=c2, width=2)
        for y in range(-44 + off, H + 44, 44):
            draw.line([(0, y), (W, y)], fill=c2, width=2)
    elif st == "polka_comic":
        draw.rectangle((0, 0, W, H), fill=c1)
        off = int((t_sec * 20) % 72)
        for row, y in enumerate(range(-72 + off, H + 72, 72)):
            shift = 36 if row % 2 else 0
            for x in range(-72 + shift, W + 72, 72):
                draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=c2)
    elif st == "dark_blueprint":
        base = (16, 30, 62)
        line = (30, 54, 102)
        draw.rectangle((0, 0, W, H), fill=base)
        for x in range(0, W, 36):
            draw.line([(x, 0), (x, H)], fill=line, width=2 if x % 144 else 3)
        for y in range(0, H, 36):
            draw.line([(0, y), (W, y)], fill=line, width=2 if y % 144 else 3)
    elif st == "striped_comic":
        draw.rectangle((0, 0, W, H), fill=c1)
        off = int((t_sec * 28) % 96)
        for x in range(-H, W + H, 96):
            draw.polygon([(x + off, 0), (x + 48 + off, 0), (x - 240 + off, H), (x - 288 + off, H)], fill=c2)
    elif st == "gradient_soft":
        for y in range(0, H, 16):
            r = y / float(H)
            col = tuple(int(c1[k] * (1 - r) + c2[k] * r) for k in range(3))
            draw.rectangle((0, y, W, y + 16), fill=col)
        # Soft floating bokeh bubbles
        for i in range(7):
            bx = (i * 123 + int(t_sec * (12 + i * 3))) % (W + 100) - 50
            by = (i * 197 + 120) % (H - 200)
            br = 28 + (i % 3) * 18
            draw.ellipse((bx - br, by - br, bx + br, by + br), outline=lighten(c2, 35), width=4)
    else:
        # Sunburst klasik
        draw.rectangle((0, 0, W, H), fill=c1)
        r = 1650
        n_rays = 24
        step = 360.0 / n_rays
        ang0 = t_sec * 11.0
        for i in range(0, n_rays, 2):
            a1 = math.radians(ang0 + i * step)
            a2 = math.radians(ang0 + (i + 1) * step)
            draw.polygon([(cx, cy), (cx + r * math.cos(a1), cy + r * math.sin(a1)), (cx + r * math.cos(a2), cy + r * math.sin(a2))], fill=c2)


def draw_sky_clouds(draw, t_sec, c_top=(104, 196, 248), c_bot=(194, 236, 255), night=False, show_sun=True):
    for y in range(0, 660, 16):
        r = y / 660.0
        col = tuple(int(c_top[k] * (1 - r) + c_bot[k] * r) for k in range(3))
        draw.rectangle((0, y, W, y + 16), fill=col)
    if night:
        # Twinkling stars + crescent moon
        for i in range(18):
            sx = (i * 97 + 35) % (W - 40) + 20
            sy = (i * 61 + 40) % 420 + 25
            sr = 4 if int(t_sec * 3 + i) % 3 else 6
            draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(254, 249, 195))
        mx, my = W - 120, 160
        draw.ellipse((mx - 48, my - 48, mx + 48, my + 48), fill=(254, 240, 138), outline=INK, width=5)
        draw.ellipse((mx - 22, my - 56, mx + 64, my + 34), fill=c_top)
        return

    for cx0, cy0, sc, spd in [(140, 210, 0.95, 14), (530, 300, 0.78, 9)]:
        cx = (cx0 + t_sec * spd) % (W + 240) - 120
        r1, r2, r3 = int(38 * sc), int(50 * sc), int(34 * sc)
        for ox, oy, rr in [(-38 * sc, 8 * sc, r1), (0, -8 * sc, r2), (40 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr - 4, cy0 + oy - rr - 4, cx + ox + rr + 4, cy0 + oy + rr + 4), fill=INK)
        draw.rectangle((cx - 38 * sc, cy0 + 8 * sc, cx + 40 * sc, cy0 + 42 * sc + 4), fill=INK)
        for ox, oy, rr in [(-38 * sc, 8 * sc, r1), (0, -8 * sc, r2), (40 * sc, 10 * sc, r3)]:
            draw.ellipse((cx + ox - rr, cy0 + oy - rr, cx + ox + rr, cy0 + oy + rr), fill=(255, 255, 255))
        draw.rectangle((cx - 38 * sc, cy0 + 6 * sc, cx + 40 * sc, cy0 + 40 * sc), fill=(255, 255, 255))
    if show_sun:
        sx, sy, sr = W - 108, 152, 48
        for i in range(10):
            a = math.radians(t_sec * 18 + i * 36)
            p1 = (sx + (sr + 8) * math.cos(a), sy + (sr + 8) * math.sin(a))
            p2 = (sx + (sr + 30) * math.cos(a), sy + (sr + 30) * math.sin(a))
            draw.line([p1, p2], fill=INK, width=9)
            draw.line([p1, p2], fill=(250, 204, 21), width=4)
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(250, 204, 21), outline=INK, width=6)


def draw_location_bg(draw, location: str, t_sec: float):
    """11 LOKASI SYUTING BERBEDA TOTAL untuk petualangan Raka!"""
    loc = str(location or "cafe_table").lower()

    if loc == "cafe_table":
        # Warm aesthetic coffee shop / cafe with hanging pendant lamps, menu board, city window, wooden counter
        draw.rectangle((0, 0, W, 900), fill=(254, 243, 219))
        # Wainscoting wood wall bottom
        draw.rectangle((0, 620, W, 900), fill=(196, 138, 86), outline=INK, width=6)
        for wx in range(60, W, 80):
            draw.line([(wx, 620), (wx, 900)], fill=(154, 100, 58), width=4)
        # Hanging pendant lamps
        for lx in (170, 550):
            draw.line([(lx, 0), (lx, 175)], fill=INK, width=6)
            draw.pieslice((lx - 52, 165, lx + 52, 245), 180, 360, fill=(51, 65, 85), outline=INK, width=6)
            draw.ellipse((lx - 18, 198, lx + 18, 224), fill=(254, 240, 138), outline=INK, width=4)
        # Cozy cafe window showing sky & trees
        draw.rounded_rectangle((430, 330, 675, 585), radius=16, fill=(186, 230, 253), outline=INK, width=7)
        draw.ellipse((470, 495, 570, 595), fill=(74, 222, 128), outline=INK, width=5)
        draw.ellipse((555, 470, 655, 595), fill=(34, 197, 94), outline=INK, width=5)
        draw.line([(552, 330), (552, 585)], fill=INK, width=6)
        draw.line([(430, 458), (675, 458)], fill=INK, width=6)
        # Chalkboard menu on left
        draw.rounded_rectangle((42, 335, 250, 520), radius=14, fill=(30, 41, 59), outline=(146, 86, 46), width=8)
        for ly in (385, 425, 465):
            draw.line([(72, ly), (212, ly)], fill=(226, 232, 240), width=5)
        # Wooden foreground table
        draw.rectangle((0, 885, W, 965), fill=(154, 96, 52), outline=INK, width=7)
        draw.rectangle((0, 965, W, H), fill=(116, 68, 36), outline=INK, width=7)

    elif loc == "bedroom_night":
        # Cozy dark-indigo night bedroom with starry window, bedside lamp, headboard & blanket
        draw.rectangle((0, 0, W, 920), fill=(49, 46, 129))
        draw.rectangle((0, 920, W, H), fill=(30, 27, 75), outline=INK, width=6)
        # Starry window
        draw.rounded_rectangle((425, 290, 668, 560), radius=16, fill=(15, 23, 62), outline=(199, 210, 254), width=7)
        for sx, sy in [(465, 335), (520, 375), (615, 345), (585, 445), (480, 475)]:
            sr = 5 if int(t_sec * 3 + sx) % 2 else 3
            draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(254, 249, 195))
        draw.ellipse((575, 325, 635, 385), fill=(254, 240, 138))
        draw.ellipse((594, 318, 646, 372), fill=(15, 23, 62))
        draw.line([(546, 290), (546, 560)], fill=(199, 210, 254), width=6)
        # Warm glowing bedside lamp on left
        draw.rectangle((60, 725, 210, 920), fill=(120, 74, 44), outline=INK, width=6)
        draw.polygon([(95, 650), (175, 650), (195, 705), (75, 705)], fill=(250, 204, 21), outline=INK, width=6)
        draw.line([(135, 705), (135, 725)], fill=INK, width=7)
        # Bed + pillow
        draw.rounded_rectangle((190, 780, W + 40, 960), radius=24, fill=(99, 102, 241), outline=INK, width=7)
        draw.rounded_rectangle((220, 735, 385, 815), radius=26, fill=(241, 245, 249), outline=INK, width=6)

    elif loc == "park_outdoor":
        # Sunny green city park with rolling hills, puffy trees, winding path & wooden bench
        draw_sky_clouds(draw, t_sec, c_top=(74, 184, 246), c_bot=(196, 238, 255), show_sun=True)
        # Distant green hills
        draw.ellipse((-160, 560, 460, 980), fill=(74, 222, 128), outline=INK, width=6)
        draw.ellipse((260, 520, W + 220, 980), fill=(34, 197, 94), outline=INK, width=6)
        # Flat grass + park footpath
        draw.rectangle((0, 740, W, 940), fill=(52, 211, 114), outline=INK, width=6)
        draw.rectangle((0, 900, W, H), fill=(226, 214, 186), outline=INK, width=6)
        # Two cartoon trees
        for tx, ty, sc in [(115, 580, 1.0), (610, 550, 1.15)]:
            draw.rectangle((tx - 18 * sc, ty, tx + 18 * sc, ty + 180 * sc), fill=(146, 92, 52), outline=INK, width=6)
            for ox, oy, rr in [(-38 * sc, -12 * sc, 52 * sc), (38 * sc, -12 * sc, 52 * sc), (0, -56 * sc, 58 * sc)]:
                draw.ellipse((tx + ox - rr, ty + oy - rr, tx + ox + rr, ty + oy + rr), fill=(22, 163, 74), outline=INK, width=6)
        # Park wooden bench
        draw.rounded_rectangle((360, 775, 650, 820), radius=10, fill=(180, 118, 66), outline=INK, width=6)
        draw.rounded_rectangle((360, 832, 650, 868), radius=10, fill=(160, 100, 54), outline=INK, width=6)
        draw.rectangle((390, 868, 410, 922), fill=INK)
        draw.rectangle((600, 868, 620, 922), fill=INK)

    elif loc == "hospital_er":
        # Clean bright modern medical clinic / ER room with medical cross, privacy curtain, exam bed
        draw.rectangle((0, 0, W, 910), fill=(232, 245, 253))
        draw.rectangle((0, 640, W, 910), fill=(186, 230, 253), outline=INK, width=6)
        draw.rectangle((0, 910, W, H), fill=(203, 213, 225), outline=INK, width=6)
        # Medical cross wall sign
        draw.rounded_rectangle((520, 310, 650, 440), radius=22, fill=(255, 255, 255), outline=INK, width=6)
        draw.rectangle((568, 336, 602, 414), fill=(239, 68, 68))
        draw.rectangle((546, 358, 624, 392), fill=(239, 68, 68))
        # Light blue curtain on left
        draw.rectangle((0, 260, 130, 890), fill=(125, 211, 252), outline=INK, width=6)
        for cx in (42, 86):
            draw.line([(cx, 260), (cx, 890)], fill=(56, 189, 248), width=5)
        # Clean hospital bed / table on right
        draw.rounded_rectangle((380, 770, W - 20, 855), radius=18, fill=(255, 255, 255), outline=INK, width=6)
        draw.rectangle((415, 855, 435, 920), fill=(71, 85, 105), outline=INK, width=4)
        draw.rectangle((640, 855, 660, 920), fill=(71, 85, 105), outline=INK, width=4)
        # IV stand
        draw.line([(655, 490), (655, 910)], fill=(71, 85, 105), width=8)
        draw.rounded_rectangle((628, 515, 682, 595), radius=12, fill=(224, 242, 254), outline=INK, width=5)

    elif loc == "dental_clinic":
        # Bright mint-aqua dental studio with round overhead lamp, dental chair & poster
        draw.rectangle((0, 0, W, 910), fill=(236, 253, 245))
        draw.rectangle((0, 640, W, 910), fill=(167, 243, 208), outline=INK, width=6)
        draw.rectangle((0, 910, W, H), fill=(209, 250, 229), outline=INK, width=6)
        # Articulated overhead dental lamp
        draw.line([(530, 0), (530, 260), (435, 360)], fill=(71, 85, 105), width=12)
        draw.ellipse((380, 330, 485, 405), fill=(254, 249, 195), outline=INK, width=6)
        # Tooth poster frame on wall
        draw.rounded_rectangle((50, 320, 225, 515), radius=16, fill=(255, 255, 255), outline=INK, width=6)
        draw_mini_icon(draw, 137, 418, 62, icon_name="tooth", accent=(45, 212, 191))
        # Dental reclined chair
        draw.rounded_rectangle((390, 740, 665, 845), radius=24, fill=(45, 212, 191), outline=INK, width=7)
        draw.rounded_rectangle((565, 640, 650, 780), radius=22, fill=(20, 184, 166), outline=INK, width=7)
        draw.rectangle((485, 845, 565, 920), fill=(100, 116, 139), outline=INK, width=6)

    elif loc == "vet_clinic":
        # Warm emerald-wood veterinary clinic with paw print wall art & stainless exam table
        draw.rectangle((0, 0, W, 910), fill=(240, 253, 244))
        draw.rectangle((0, 635, W, 910), fill=(187, 247, 208), outline=INK, width=6)
        draw.rectangle((0, 910, W, H), fill=(217, 190, 152), outline=INK, width=6)
        # Cute paw print wall emblem
        draw.rounded_rectangle((500, 305, 660, 465), radius=26, fill=(255, 255, 255), outline=INK, width=6)
        draw.ellipse((552, 385, 608, 435), fill=(34, 197, 94), outline=INK, width=4)
        for px, py in [(540, 362), (566, 344), (594, 344), (620, 362)]:
            draw.ellipse((px - 12, py - 14, px + 12, py + 14), fill=(34, 197, 94), outline=INK, width=4)
        # Vet exam table on right
        draw.rounded_rectangle((375, 765, 685, 815), radius=12, fill=(226, 232, 240), outline=INK, width=7)
        draw.rectangle((420, 815, 640, 920), fill=(148, 163, 184), outline=INK, width=6)

    elif loc == "bathroom_mirror":
        # Fresh tiled bathroom with big mirror, sink, toothbrush cup
        draw.rectangle((0, 0, W, 920), fill=(224, 242, 254))
        for tx in range(0, W, 72):
            draw.line([(tx, 0), (tx, 920)], fill=(186, 230, 253), width=3)
        for ty in range(0, 920, 72):
            draw.line([(0, ty), (W, ty)], fill=(186, 230, 253), width=3)
        # Big mirror frame
        draw.rounded_rectangle((115, 275, 605, 645), radius=24, fill=(240, 249, 255), outline=(51, 65, 85), width=9)
        draw.line([(165, 315), (275, 425)], fill=(255, 255, 255), width=12)
        draw.line([(215, 315), (285, 385)], fill=(255, 255, 255), width=6)
        # Sink counter
        draw.rectangle((0, 835, W, 935), fill=(248, 250, 252), outline=INK, width=7)
        draw.rectangle((0, 935, W, H), fill=(148, 163, 184), outline=INK, width=7)

    elif loc == "kitchen_dining":
        # Sunny yellow-cream kitchen with cabinets, shelf, dining table
        draw.rectangle((0, 0, W, 900), fill=(254, 249, 195))
        draw.rounded_rectangle((40, 310, 280, 480), radius=12, fill=(253, 224, 71), outline=INK, width=6)
        draw.line([(160, 310), (160, 480)], fill=INK, width=5)
        draw.rounded_rectangle((465, 310, 680, 560), radius=14, fill=(241, 245, 249), outline=INK, width=7)
        draw.line([(465, 445), (680, 445)], fill=INK, width=6)
        # Dining table
        draw.rectangle((0, 845, W, 935), fill=(217, 152, 88), outline=INK, width=7)
        draw.rectangle((0, 935, W, H), fill=(166, 110, 62), outline=INK, width=7)

    elif loc == "gym_jogging":
        # Outdoor stadium running track with bright sky, stadium stands & red lane lines
        draw_sky_clouds(draw, t_sec, c_top=(56, 178, 248), c_bot=(186, 232, 255), show_sun=True)
        # Green stadium field
        draw.rectangle((0, 610, W, 790), fill=(34, 197, 94), outline=INK, width=6)
        # Red running track with lane stripes
        draw.rectangle((0, 790, W, H), fill=(220, 72, 62), outline=INK, width=7)
        for ly in (855, 925, 995):
            draw.line([(0, ly), (W, ly)], fill=(255, 255, 255), width=6)
        # Animated speed dashes moving past
        for i in range(6):
            sx = int((i * 150 - t_sec * 180) % (W + 100) - 50)
            draw.line([(sx, 690 + (i % 2) * 35), (sx + 48, 690 + (i % 2) * 35)], fill=(187, 247, 208), width=5)

    elif loc == "lab_microscope":
        # Dark-teal modern biochemistry lab with bubbling flasks & shelves
        draw.rectangle((0, 0, W, 880), fill=(24, 58, 78))
        for gx in range(0, W, 56):
            draw.line([(gx, 0), (gx, 880)], fill=(32, 74, 98), width=2)
        for gy in range(0, 880, 56):
            draw.line([(0, gy), (W, gy)], fill=(32, 74, 98), width=2)
        # Lab shelf + flasks on right
        draw.rectangle((420, 490, 685, 514), fill=(148, 163, 184), outline=INK, width=5)
        for fx, fcol in [(475, (56, 189, 248)), (560, (52, 211, 153)), (640, (250, 204, 21))]:
            draw.polygon([(fx - 26, 488), (fx + 26, 488), (fx + 10, 420), (fx - 10, 420)], fill=fcol, outline=INK, width=5)
            draw.rectangle((fx - 10, 395, fx + 10, 422), fill=(226, 232, 240), outline=INK, width=4)
            # Rising bubble
            by = int(470 - ((t_sec * 45 + fx) % 55))
            draw.ellipse((fx - 5, by - 5, fx + 5, by + 5), fill=(255, 255, 255))
        # Lab bench
        draw.rectangle((0, 875, W, 955), fill=(226, 232, 240), outline=INK, width=7)
        draw.rectangle((0, 955, W, H), fill=(51, 65, 85), outline=INK, width=7)

    else:
        # home_living: Cozy warm living room with sofa, bookshelf, potted plant & rug
        draw.rectangle((0, 0, W, 895), fill=(254, 242, 230))
        draw.rectangle((0, 895, W, H), fill=(210, 168, 120), outline=INK, width=7)
        # Framed wall art
        draw.rounded_rectangle((70, 325, 235, 465), radius=12, fill=(186, 230, 253), outline=INK, width=6)
        draw.ellipse((115, 360, 190, 435), fill=(250, 204, 21), outline=INK, width=4)
        # Cozy teal sofa
        draw.rounded_rectangle((320, 690, 680, 895), radius=26, fill=(20, 184, 166), outline=INK, width=7)
        draw.rounded_rectangle((355, 765, 645, 875), radius=18, fill=(45, 212, 191), outline=INK, width=6)
        # Potted plant on far left
        draw.polygon([(45, 810), (115, 810), (102, 895), (58, 895)], fill=(194, 108, 66), outline=INK, width=5)
        draw.ellipse((35, 725, 125, 825), fill=(34, 197, 94), outline=INK, width=5)


# ==============================================================================
# 3. PRIMITIF VEKTOR: BANNER, PANAH, WAJAH, RAKA MULTI-POSE, HEWAN & MOLEKUL
# ==============================================================================

def draw_tilted_pill_badge(img, cx, cy, text, bg_rgb=(250, 204, 21), text_rgb=INK, angle_deg=-2.0, font_size=38, scale=1.0, max_w=640):
    if scale <= 0.05:
        return
    txt = str(text or "").strip().upper()[:32]
    if not txt:
        return
    tmp_d = ImageDraw.Draw(img)
    font = fit_font(tmp_d, txt, int(max_w * scale) - 64, int(font_size * scale), min_size=18, bold=True)
    bb = tmp_d.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(28 * scale), int(16 * scale)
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
    img.paste(rotated, (int(cx - rotated.width / 2), int(cy - rotated.height / 2)), rotated)


def draw_cartoon_arrow(draw, x1, y1, x2, y2, fill=(250, 204, 21), shaft_w=22, head_w=52, head_len=44):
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
    draw.polygon([(x + 5, y + 6) for x, y in pts], fill=INK)
    draw.polygon(pts, fill=fill, outline=INK, width=6)


def draw_curved_pointer(draw, x0, y0, x1, y1, curve_dx=30, fill=(250, 204, 21)):
    mx, my = (x0 + x1) / 2 + curve_dx, (y0 + y1) / 2
    pts = [
        (((1 - t) ** 2) * x0 + 2 * (1 - t) * t * mx + (t ** 2) * x1,
         ((1 - t) ** 2) * y0 + 2 * (1 - t) * t * my + (t ** 2) * y1)
        for t in [k / 12.0 for k in range(13)]
    ]
    draw.line(pts, fill=INK, width=15, joint="curve")
    draw.line(pts, fill=fill, width=7, joint="curve")
    dx, dy = x1 - pts[-3][0], y1 - pts[-3][1]
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d
    px, py = -uy, ux
    draw.polygon([
        (x1 + ux * 10, y1 + uy * 10),
        (x1 - ux * 18 + px * 15, y1 - uy * 18 + py * 15),
        (x1 - ux * 18 - px * 15, y1 - uy * 18 - py * 15),
    ], fill=fill, outline=INK, width=4)


def draw_face(draw, cx, cy, r, emotion="happy", t_sec=0.0, look_dx=0.0, look_dy=0.0):
    """TEMPLATE WAJAH KONSISTEN LENTIFORM — identik di setiap adegan & setiap video."""
    eye_dx = r * 0.30
    eye_y = cy - r * 0.04
    eye_r = max(7, r * 0.17)
    is_blink = ((t_sec + 0.7) % 2.6) > 2.46

    cheek_r = max(4, r * 0.12)
    draw.ellipse((cx - eye_dx - cheek_r * 1.4, eye_y + eye_r * 0.85, cx - eye_dx + cheek_r * 0.6, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))
    draw.ellipse((cx + eye_dx - cheek_r * 0.6, eye_y + eye_r * 0.85, cx + eye_dx + cheek_r * 1.4, eye_y + eye_r * 0.85 + cheek_r * 1.3), fill=(251, 146, 172))

    emo = str(emotion or "happy").lower()
    if emo in ("excited", "cheer") or (emo == "happy" and is_blink):
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw.arc((ex - eye_r, eye_y - eye_r * 0.8, ex + eye_r, eye_y + eye_r * 0.9), 200, 340, fill=INK, width=max(4, int(r * 0.07)))
    elif is_blink or emo == "sleepy":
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
        swr = max(6, r * 0.11)
        draw.polygon([(swx, swy - swr * 1.5), (swx - swr, swy + swr * 0.4), (swx + swr, swy + swr * 0.4)], fill=(125, 211, 252), outline=INK)
        draw.ellipse((swx - swr, swy - swr * 0.2, swx + swr, swy + swr * 1.2), fill=(125, 211, 252), outline=INK, width=3)

    my, mw = cy + r * 0.30, r * 0.28
    if emo in ("happy", "excited", "cheer"):
        draw.pieslice((cx - mw, my - mw * 0.65, cx + mw, my + mw * 0.95), 0, 180, fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
        draw.chord((cx - mw * 0.6, my + mw * 0.12, cx + mw * 0.6, my + mw * 0.90), 0, 180, fill=(244, 114, 182))
    elif emo in ("shock", "sleepy"):
        mr = max(6, r * 0.14)
        draw.ellipse((cx - mr, my - mr * 0.9, cx + mr, my + mr * 1.1), fill=(159, 18, 57), outline=INK, width=max(3, int(r * 0.05)))
    elif emo in ("sweat", "angry"):
        draw.line([(cx - mw, my + 4), (cx - mw * 0.5, my - 5), (cx, my + 4), (cx + mw * 0.5, my - 5), (cx + mw, my + 4)], fill=INK, width=max(4, int(r * 0.065)), joint="curve")
    elif emo == "sad":
        draw.arc((cx - mw * 0.85, my - 4, cx + mw * 0.85, my + mw * 1.0), 200, 340, fill=INK, width=max(4, int(r * 0.065)))
    else:
        draw.arc((cx - mw * 0.8, my - mw * 0.5, cx + mw * 0.8, my + mw * 0.65), 15, 165, fill=INK, width=max(4, int(r * 0.065)))


def draw_raka(draw, cx, cy, scale=1.0, emotion="happy", outfit="casual", pose="standing", t_sec=0.0):
    """
    RAKA — Karakter Utama Lentiform yang 100% KONSISTEN wajah & rambutnya,
    tapi bisa ganti KOSTUM (casual, doctor_coat, dentist_scrubs, vet_scrubs, sport, pajamas)
    dan POSE (standing, pointing, thinking, running, waving, closeup)!
    """
    s = float(scale)
    ow = max(5, int(7 * s))
    skin = (194, 140, 98)
    hair = (28, 24, 24)

    out = str(outfit or "casual").lower()
    if out == "doctor_coat":
        shirt, coat = (56, 189, 248), True
    elif out == "dentist_scrubs":
        shirt, coat = (20, 184, 166), True
    elif out == "vet_scrubs":
        shirt, coat = (34, 197, 94), False
    elif out == "sport":
        shirt, coat = (239, 68, 68), False
    elif out == "pajamas":
        shirt, coat = (129, 140, 248), False
    else:
        shirt, coat = (46, 196, 110), False

    ps = str(pose or "standing").lower()

    if ps == "closeup":
        draw.rounded_rectangle((cx - 210 * s, cy + 95 * s, cx + 210 * s, cy + 360 * s), radius=int(130 * s), fill=shirt, outline=INK, width=ow)
        if coat:
            draw.rounded_rectangle((cx - 210 * s, cy + 95 * s, cx - 55 * s, cy + 360 * s), radius=int(60 * s), fill=(248, 250, 252), outline=INK, width=ow)
            draw.rounded_rectangle((cx + 55 * s, cy + 95 * s, cx + 210 * s, cy + 360 * s), radius=int(60 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.rounded_rectangle((cx - 38 * s, cy + 55 * s, cx + 38 * s, cy + 135 * s), radius=int(16 * s), fill=skin, outline=INK, width=ow)
        hr, hy = 144 * s, cy - 45 * s
        draw.ellipse((cx - hr - 20 * s, hy - 20 * s, cx - hr + 26 * s, hy + 40 * s), fill=skin, outline=INK, width=ow)
        draw.ellipse((cx + hr - 26 * s, hy - 20 * s, cx + hr + 20 * s, hy + 40 * s), fill=skin, outline=INK, width=ow)
        draw.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=skin, outline=INK, width=ow)
        draw.chord((cx - hr - 3, hy - hr - 5, cx + hr + 3, hy + hr * 0.25), 185, 355, fill=hair, outline=INK, width=ow)
        draw_face(draw, cx, hy + 16 * s, hr * 0.78, emotion=emotion, t_sec=t_sec)
        return

    # Subtle breathing / running bob
    bob = abs(math.sin(t_sec * 10.0)) * (-14 * s) if ps == "running" else math.sin(t_sec * 3.5) * (4 * s)
    cy = cy + bob

    # Legs
    leg_sw = math.sin(t_sec * 10.0) * 26 * s if ps == "running" else 0
    draw.rounded_rectangle((cx - 40 * s - leg_sw * 0.4, cy + 125 * s, cx - 4 * s - leg_sw * 0.4, cy + 225 * s), radius=int(14 * s), fill=(51, 65, 85), outline=INK, width=ow)
    draw.rounded_rectangle((cx + 4 * s + leg_sw * 0.4, cy + 125 * s, cx + 40 * s + leg_sw * 0.4, cy + 225 * s), radius=int(14 * s), fill=(51, 65, 85), outline=INK, width=ow)

    # Torso
    draw.rounded_rectangle((cx - 58 * s, cy + 22 * s, cx + 58 * s, cy + 148 * s), radius=int(26 * s), fill=shirt, outline=INK, width=ow)
    if coat:
        draw.rounded_rectangle((cx - 60 * s, cy + 22 * s, cx - 14 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
        draw.rounded_rectangle((cx + 14 * s, cy + 22 * s, cx + 60 * s, cy + 154 * s), radius=int(16 * s), fill=(248, 250, 252), outline=INK, width=ow)
    if out in ("doctor_coat", "vet_scrubs"):
        draw.arc((cx - 32 * s, cy + 18 * s, cx + 32 * s, cy + 86 * s), 0, 180, fill=(30, 41, 59), width=max(4, int(6 * s)))
        draw.ellipse((cx + 22 * s, cy + 74 * s, cx + 40 * s, cy + 92 * s), fill=(148, 163, 184), outline=INK, width=3)

    # Pose-reactive arms
    arm_fill = (248, 250, 252) if coat else shirt
    wave = math.sin(t_sec * 6.0) * 10 * s
    if ps == "pointing":
        # Left arm relaxed, right arm pointing outward to prop/subject!
        draw.rounded_rectangle((cx - 82 * s, cy + 36 * s, cx - 50 * s, cy + 122 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
        draw.rounded_rectangle((cx + 46 * s, cy + 40 * s, cx + 132 * s, cy + 74 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
        draw.ellipse((cx + 118 * s, cy + 42 * s, cx + 146 * s, cy + 70 * s), fill=skin, outline=INK, width=max(4, ow - 2))
    elif ps == "waving":
        draw.rounded_rectangle((cx - 82 * s, cy + 36 * s, cx - 50 * s, cy + 122 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
        draw.line([(cx + 56 * s, cy + 48 * s), (cx + 112 * s, cy - 18 * s + wave)], fill=INK, width=int(32 * s))
        draw.line([(cx + 56 * s, cy + 48 * s), (cx + 112 * s, cy - 18 * s + wave)], fill=arm_fill, width=int(20 * s))
        draw.ellipse((cx + 98 * s, cy - 34 * s + wave, cx + 130 * s, cy - 2 * s + wave), fill=skin, outline=INK, width=max(4, ow - 2))
    elif ps == "thinking":
        draw.rounded_rectangle((cx - 82 * s, cy + 36 * s, cx - 50 * s, cy + 122 * s), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
        draw.line([(cx + 58 * s, cy + 76 * s), (cx + 38 * s, cy + 18 * s)], fill=INK, width=int(30 * s))
        draw.line([(cx + 58 * s, cy + 76 * s), (cx + 38 * s, cy + 18 * s)], fill=arm_fill, width=int(18 * s))
        draw.ellipse((cx + 22 * s, cy + 6 * s, cx + 52 * s, cy + 36 * s), fill=skin, outline=INK, width=max(4, ow - 2))
    else:
        draw.rounded_rectangle((cx - 82 * s, cy + 34 * s - leg_sw * 0.3, cx - 50 * s, cy + 122 * s - leg_sw * 0.3), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)
        draw.rounded_rectangle((cx + 50 * s, cy + 28 * s + wave * 0.6, cx + 82 * s, cy + 116 * s + wave * 0.6), radius=int(14 * s), fill=arm_fill, outline=INK, width=ow)

    # Consistent Head & Hair of Raka (ALWAYS attached & identical!)
    hr, hy = 68 * s, cy - 44 * s
    draw.ellipse((cx - hr - 10 * s, hy - 8 * s, cx - hr + 12 * s, hy + 18 * s), fill=skin, outline=INK, width=ow)
    draw.ellipse((cx + hr - 12 * s, hy - 8 * s, cx + hr + 10 * s, hy + 18 * s), fill=skin, outline=INK, width=ow)
    draw.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=skin, outline=INK, width=ow)
    draw.chord((cx - hr - 2, hy - hr - 4, cx + hr + 2, hy + hr * 0.30), 185, 355, fill=hair, outline=INK, width=ow)
    draw_face(draw, cx, hy + 10 * s, hr * 0.78, emotion=emotion, t_sec=t_sec)


def draw_hexagon(draw, cx, cy, r, fill, outline=INK, width=6, double_bonds=False, rot_deg=0.0):
    pts = [(cx + r * math.cos(math.radians(rot_deg + i * 60 - 30)), cy + r * math.sin(math.radians(rot_deg + i * 60 - 30))) for i in range(6)]
    draw.polygon(pts, fill=fill, outline=outline, width=width)
    if double_bonds:
        ir = r * 0.72
        for i in (0, 2, 4):
            a1 = math.radians(rot_deg + i * 60 - 22)
            a2 = math.radians(rot_deg + (i + 1) * 60 - 38)
            draw.line([(cx + ir * math.cos(a1), cy + ir * math.sin(a1)), (cx + ir * math.cos(a2), cy + ir * math.sin(a2))], fill=outline, width=max(3, width - 2))


def draw_entity(draw, cx, cy, size, shape="droplet", color=(56, 189, 248), label="", emotion="happy", t_sec=0.0, with_arms=True):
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
                draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.22))
                draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.13))
                hr = r * 0.12
                draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))
        else:
            ax0, ay0 = cx + r * 0.78, cy + r * 0.08
            ax1, ay1 = cx + r * 1.20, cy - r * 0.20 + arm_wave * 0.5
            draw.line([(ax0, ay0), (ax1, ay1)], fill=INK, width=int(r * 0.20))
            draw.line([(ax0, ay0), (ax1, ay1)], fill=arm_col, width=int(r * 0.12))
            hr = r * 0.11
            draw.ellipse((ax1 - hr, ay1 - hr, ax1 + hr, ay1 + hr), fill=arm_col, outline=INK, width=max(4, ow - 2))

    if sh in ("polyphenol", "tannin", "organic_ring"):
        sub_r = r * 0.54
        rot = math.sin(t_sec * 1.5) * 3.0
        lcx, lcy = cx - r * 0.84, cy - r * 0.32
        rcx, rcy = cx + r * 0.84, cy - r * 0.32
        draw.line([(lcx, lcy), (cx, cy)], fill=INK, width=ow + 3)
        draw.line([(rcx, rcy), (cx, cy)], fill=INK, width=ow + 3)
        draw_hexagon(draw, lcx, lcy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=rot)
        draw_hexagon(draw, rcx, rcy, sub_r, darken(color, 18), INK, max(4, ow - 1), double_bonds=True, rot_deg=-rot)
        draw_hexagon(draw, cx, cy, r * 0.82, color, INK, ow, double_bonds=False, rot_deg=rot * 0.5)
        draw_face(draw, cx, cy + r * 0.03, r * 0.70, emotion=emotion, t_sec=t_sec)
    elif sh in ("ion", "molecule", "atom"):
        orb_r = r * 1.16
        draw.arc((cx - orb_r, cy - orb_r * 0.44, cx + orb_r, cy + orb_r * 0.44), 0, 360, fill=(255, 255, 255), width=4)
        ea = t_sec * 3.8
        ex, ey = cx + orb_r * math.cos(ea), cy + orb_r * 0.44 * math.sin(ea)
        draw.ellipse((ex - 8, ey - 8, ex + 8, ey + 8), fill=(250, 204, 21), outline=INK, width=3)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color, outline=INK, width=ow)
        draw.arc((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), 205, 255, fill=lighten(color, 70), width=max(5, int(r * 0.10)))
        draw_face(draw, cx, cy + r * 0.06, r * 0.82, emotion=emotion, t_sec=t_sec)
    elif sh == "rbc":
        draw.ellipse((cx - r * 1.04, cy - r * 0.90, cx + r * 1.04, cy + r * 0.90), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.62, cy - r * 0.52, cx + r * 0.62, cy + r * 0.52), fill=darken(color, 28))
        draw_face(draw, cx, cy, r * 0.76, emotion=emotion, t_sec=t_sec)
    elif sh in ("wbc", "immune", "cell"):
        for i in range(12):
            a = math.radians(i * 30 + t_sec * 18)
            lx, ly, lr = cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a), r * 0.36
            draw.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.84, cy - r * 0.84, cx + r * 0.84, cy + r * 0.84), fill=color)
        draw_face(draw, cx, cy, r * 0.76, emotion=emotion, t_sec=t_sec)
    elif sh == "bacteria":
        for off in (-r * 0.30, 0, r * 0.30):
            pts = [(cx - r * 0.95 - k * (r * 0.17), cy + off + math.sin(t_sec * 10 + k * 1.2 + off) * (r * 0.09)) for k in range(6)]
            draw.line(pts, fill=INK, width=max(4, ow - 2))
        draw.rounded_rectangle((cx - r * 1.04, cy - r * 0.66, cx + r * 1.04, cy + r * 0.66), radius=int(r * 0.62), fill=color, outline=INK, width=ow)
        draw_face(draw, cx + r * 0.04, cy, r * 0.70, emotion=emotion, t_sec=t_sec)
    elif sh == "virus":
        for i in range(10):
            a = math.radians(i * 36 + t_sec * 16)
            p1 = (cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a))
            p2 = (cx + r * 1.14 * math.cos(a), cy + r * 1.14 * math.sin(a))
            draw.line([p1, p2], fill=INK, width=max(5, ow))
            kr = r * 0.14
            draw.ellipse((p2[0] - kr, p2[1] - kr, p2[0] + kr, p2[1] + kr), fill=lighten(color, 30), outline=INK, width=max(3, ow - 2))
        draw.ellipse((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.74, emotion=emotion, t_sec=t_sec)
    elif sh == "tooth":
        wt, ht = r * 0.92, r * 1.02
        pts = [
            (cx - wt * 0.92, cy - ht * 0.30), (cx - wt * 0.82, cy - ht * 0.88), (cx - wt * 0.30, cy - ht * 0.98),
            (cx, cy - ht * 0.76), (cx + wt * 0.30, cy - ht * 0.98), (cx + wt * 0.82, cy - ht * 0.88),
            (cx + wt * 0.92, cy - ht * 0.30), (cx + wt * 0.74, cy + ht * 0.88), (cx + wt * 0.38, cy + ht * 0.98),
            (cx + wt * 0.12, cy + ht * 0.42), (cx - wt * 0.12, cy + ht * 0.42), (cx - wt * 0.38, cy + ht * 0.98),
            (cx - wt * 0.74, cy + ht * 0.88),
        ]
        draw.polygon(pts, fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy - ht * 0.10, r * 0.70, emotion=emotion, t_sec=t_sec)
    elif sh == "pill":
        wp, hp = r * 1.05, r * 0.60
        draw.rounded_rectangle((cx - wp, cy - hp, cx + wp, cy + hp), radius=int(hp), fill=(248, 250, 252), outline=INK, width=ow)
        draw.pieslice((cx - wp, cy - hp, cx - wp + hp * 2, cy + hp), 90, 270, fill=color, outline=INK, width=ow)
        draw.rectangle((cx - wp + hp, cy - hp + ow // 2, cx, cy + hp - ow // 2), fill=color)
        draw.line([(cx, cy - hp), (cx, cy + hp)], fill=INK, width=ow)
        draw.rounded_rectangle((cx - wp, cy - hp, cx + wp, cy + hp), radius=int(hp), outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.60, emotion=emotion, t_sec=t_sec)
    elif sh == "heart":
        hr = r * (1.0 + 0.05 * math.sin(t_sec * 8.0))
        draw.ellipse((cx - hr * 0.92, cy - hr * 0.82, cx + hr * 0.08, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - hr * 0.08, cy - hr * 0.82, cx + hr * 0.92, cy + hr * 0.18), fill=color, outline=INK, width=ow)
        draw.polygon([(cx - hr * 0.88, cy - hr * 0.15), (cx + hr * 0.88, cy - hr * 0.15), (cx, cy + hr * 0.98)], fill=color, outline=INK, width=ow)
        draw.ellipse((cx - hr * 0.86, cy - hr * 0.76, cx + hr * 0.02, cy + hr * 0.12), fill=color)
        draw.ellipse((cx - hr * 0.02, cy - hr * 0.76, cx + hr * 0.86, cy + hr * 0.12), fill=color)
        draw.polygon([(cx - hr * 0.80, cy - hr * 0.16), (cx + hr * 0.80, cy - hr * 0.16), (cx, cy + hr * 0.86)], fill=color)
        draw_face(draw, cx, cy - hr * 0.08, hr * 0.64, emotion=emotion, t_sec=t_sec)
    elif sh == "brain":
        for ox, oy, br in [(-0.46, -0.24, 0.50), (0.46, -0.24, 0.50), (-0.52, 0.24, 0.44), (0.52, 0.24, 0.44), (0, -0.36, 0.52), (0, 0.22, 0.50)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color, outline=INK, width=ow)
        for ox, oy, br in [(-0.44, -0.22, 0.44), (0.44, -0.22, 0.44), (-0.48, 0.22, 0.38), (0.48, 0.22, 0.38), (0, -0.34, 0.46), (0, 0.20, 0.44)]:
            draw.ellipse((cx + ox * r - br * r, cy + oy * r - br * r, cx + ox * r + br * r, cy + oy * r + br * r), fill=color)
        draw_face(draw, cx, cy + r * 0.04, r * 0.72, emotion=emotion, t_sec=t_sec)
    elif sh == "neuron":
        for i in range(7):
            a = math.radians(i * (360 / 7) + 12)
            p1, p2 = (cx + r * 0.65 * math.cos(a), cy + r * 0.65 * math.sin(a)), (cx + r * 1.26 * math.cos(a), cy + r * 1.26 * math.sin(a))
            draw.line([p1, p2], fill=INK, width=max(5, ow))
            draw.line([p1, p2], fill=color, width=max(3, ow - 4))
        draw.ellipse((cx - r * 0.80, cy - r * 0.80, cx + r * 0.80, cy + r * 0.80), fill=color, outline=INK, width=ow)
        draw_face(draw, cx, cy, r * 0.72, emotion=emotion, t_sec=t_sec)
    elif sh in ("cat", "dog"):
        # Full cute sitting cat or dog companion!
        draw.ellipse((cx - r * 0.72, cy + r * 0.25, cx + r * 0.72, cy + r * 1.35), fill=color, outline=INK, width=ow)
        # Wagging tail
        tw = math.sin(t_sec * 7.0) * r * 0.22
        draw.line([(cx + r * 0.60, cy + r * 1.05), (cx + r * 1.15, cy + r * 0.55 + tw)], fill=INK, width=int(r * 0.26))
        draw.line([(cx + r * 0.60, cy + r * 1.05), (cx + r * 1.15, cy + r * 0.55 + tw)], fill=color, width=int(r * 0.14))
        if sh == "cat":
            for side in (-1, 1):
                draw.polygon([(cx + side * r * 0.76, cy - r * 0.24), (cx + side * r * 0.82, cy - r * 1.10), (cx + side * r * 0.20, cy - r * 0.74)], fill=color, outline=INK, width=ow)
        else:
            for side in (-1, 1):
                draw.ellipse((cx + side * r * 0.90 - r * 0.34, cy - r * 0.42, cx + side * r * 0.90 + r * 0.34, cy + r * 0.52), fill=darken(color, 34), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.88, cy - r * 0.78, cx + r * 0.88, cy + r * 0.78), fill=color, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.12, cy + r * 0.06, cx + r * 0.12, cy + r * 0.20), fill=(244, 114, 182), outline=INK, width=3)
        if sh == "cat":
            for side in (-1, 1):
                for dy in (-6, 8):
                    draw.line([(cx + side * r * 0.52, cy + r * 0.16 + dy), (cx + side * r * 1.04, cy + r * 0.12 + dy * 1.4)], fill=INK, width=4)
        draw_face(draw, cx, cy - r * 0.04, r * 0.70, emotion=emotion, t_sec=t_sec)
    else:
        pts = [(cx, cy - r * 1.16)] + [(cx + r * 0.88 * math.cos(math.radians(d)), cy + r * 0.18 + r * 0.82 * math.sin(math.radians(d))) for d in range(-20, 201, 12)]
        draw.polygon(pts, fill=color, outline=INK, width=ow)
        draw.arc((cx - r * 0.66, cy - r * 0.36, cx + r * 0.38, cy + r * 0.76), 155, 215, fill=(255, 255, 255), width=max(5, int(r * 0.09)))
        draw_face(draw, cx, cy + r * 0.18, r * 0.76, emotion=emotion, t_sec=t_sec)

    if label:
        lb = str(label).strip().upper()[:14]
        lf = fit_font(draw, lb, max(120, int(r * 2.1)), max(18, int(r * 0.24)), min_size=14, bold=True)
        bb = draw.textbbox((0, 0), lb, font=lf)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        by = cy + r * (1.52 if sh in ("cat", "dog") else 1.18)
        draw.rounded_rectangle((cx - lw / 2 - 14, by - lh / 2 - 7, cx + lw / 2 + 14, by + lh / 2 + 7), radius=12, fill=(255, 255, 255), outline=INK, width=4)
        draw.text((cx, by), lb, font=lf, fill=INK, anchor="mm")


def draw_mini_icon(draw, cx, cy, r, icon_name="molecule", accent=(56, 189, 248)):
    ic = str(icon_name or "molecule").lower()
    ow = max(3, int(r * 0.11))
    if ic in ("food", "cup", "tea", "coffee", "drink"):
        draw.rounded_rectangle((cx - r * 0.55, cy - r * 0.25, cx + r * 0.45, cy + r * 0.65), radius=8, fill=(217, 119, 6), outline=INK, width=ow)
        draw.arc((cx + r * 0.25, cy - r * 0.10, cx + r * 0.78, cy + r * 0.45), 270, 90, fill=INK, width=ow + 1)
        for ox in (-r * 0.2, r * 0.1):
            draw.line([(cx + ox, cy - r * 0.42), (cx + ox, cy - r * 0.75)], fill=(148, 163, 184), width=4)
    elif ic in ("chocolate", "candy", "sweet"):
        draw.rounded_rectangle((cx - r * 0.58, cy - r * 0.68, cx + r * 0.58, cy + r * 0.68), radius=10, fill=(104, 54, 28), outline=INK, width=ow)
        draw.line([(cx, cy - r * 0.68), (cx, cy + r * 0.68)], fill=INK, width=ow)
        draw.line([(cx - r * 0.58, cy), (cx + r * 0.58, cy)], fill=INK, width=ow)
        draw.rectangle((cx - r * 0.60, cy + r * 0.18, cx + r * 0.60, cy + r * 0.70), fill=(239, 68, 68), outline=INK, width=ow)
    elif ic in ("stomach", "gut", "villi"):
        pts = [(cx - r * 0.75, cy + r * 0.62)] + [(cx - r * 0.75 + i * (r * 0.25), cy - r * 0.42 if i % 2 else cy + r * 0.12) for i in range(7)] + [(cx + r * 0.75, cy + r * 0.62)]
        draw.polygon(pts, fill=(251, 146, 160), outline=INK, width=ow)
    elif ic in ("blood", "vessel", "heart"):
        draw.polygon([(cx, cy - r * 0.72), (cx + r * 0.58, cy + r * 0.18), (cx, cy + r * 0.72), (cx - r * 0.58, cy + r * 0.18)], fill=(239, 68, 68), outline=INK, width=ow)
    elif ic in ("molecule", "chemical", "tannin", "ring", "bond"):
        draw_hexagon(draw, cx - r * 0.25, cy, r * 0.46, (245, 158, 11), INK, ow, double_bonds=True)
        draw.line([(cx + r * 0.20, cy), (cx + r * 0.62, cy)], fill=INK, width=ow)
        draw.ellipse((cx + r * 0.44, cy - r * 0.26, cx + r * 0.88, cy + r * 0.26), fill=accent, outline=INK, width=ow)
    elif ic in ("lock", "trap", "block", "shield"):
        draw.arc((cx - r * 0.36, cy - r * 0.76, cx + r * 0.36, cy - r * 0.02), 180, 360, fill=INK, width=ow + 2)
        draw.rounded_rectangle((cx - r * 0.56, cy - r * 0.28, cx + r * 0.56, cy + r * 0.66), radius=10, fill=(250, 204, 21), outline=INK, width=ow)
        draw.ellipse((cx - r * 0.14, cy + r * 0.04, cx + r * 0.14, cy + r * 0.32), fill=INK)
    elif ic in ("tooth", "enamel", "dental", "toothbrush"):
        draw_entity(draw, cx, cy, r * 0.68, shape="tooth", color=(241, 245, 249), emotion="smile", with_arms=False)
    elif ic in ("bacteria", "germ", "virus"):
        draw_entity(draw, cx, cy, r * 0.64, shape="virus", color=(168, 85, 247), emotion="angry", with_arms=False)
    elif ic in ("brain", "neuron", "nerve"):
        draw_entity(draw, cx, cy, r * 0.66, shape="brain", color=(244, 114, 182), emotion="happy", with_arms=False)
    elif ic in ("clock", "time", "wait"):
        draw.ellipse((cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.68), fill=(254, 249, 195), outline=INK, width=ow)
        draw.line([(cx, cy), (cx, cy - r * 0.42)], fill=INK, width=ow)
        draw.line([(cx, cy), (cx + r * 0.34, cy + r * 0.12)], fill=(220, 38, 38), width=ow)
    elif ic in ("cat", "dog", "animal", "pet"):
        draw_entity(draw, cx, cy - r * 0.15, r * 0.52, shape="dog" if ic == "dog" else "cat", color=(251, 191, 36), emotion="happy", with_arms=False)
    elif ic in ("pill", "medicine", "drug"):
        draw_entity(draw, cx, cy, r * 0.66, shape="pill", color=(239, 68, 68), emotion="happy", with_arms=False)
    elif ic in ("water", "drop", "saliva", "waste"):
        draw_entity(draw, cx, cy, r * 0.62, shape="droplet", color=(56, 189, 248), emotion="happy", with_arms=False)
    elif ic in ("check", "safe", "ok"):
        draw.ellipse((cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.68), fill=(34, 197, 94), outline=INK, width=ow)
        draw.line([(cx - r * 0.32, cy), (cx - r * 0.06, cy + r * 0.28), (cx + r * 0.36, cy - r * 0.24)], fill=(255, 255, 255), width=max(5, ow + 2))
    elif ic in ("warning", "danger", "cross"):
        draw.polygon([(cx, cy - r * 0.70), (cx + r * 0.72, cy + r * 0.60), (cx - r * 0.72, cy + r * 0.60)], fill=(239, 68, 68), outline=INK, width=ow)
        draw_outlined_text(draw, (cx, cy + r * 0.14), "!", get_font(max(18, int(r * 0.9)), True), fill=(255, 255, 255), stroke_w=3)
    else:
        draw.ellipse((cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), fill=accent, outline=INK, width=ow)
        draw.ellipse((cx - r * 0.24, cy - r * 0.24, cx + r * 0.24, cy + r * 0.24), fill=(255, 255, 255))


# ==============================================================================
# 4. RENDERER STRUKTUR KIMIA NYATA (5 LAYOUT AKURAT — TIDAK LAGI 4 HEXAGON TERUS!)
# ==============================================================================

def draw_accurate_chemical(draw, mcx, mcy, chem_layout: str, mol_col, groups: list, emo: str, t_sec: float):
    lay = str(chem_layout or "single_benzene").lower()
    groups = [str(g).strip()[:7] for g in (groups or ["-OH", "-COOH", "-NH2"]) if str(g).strip()]
    while len(groups) < 4:
        groups.append("-OH")
    nf = get_font(19, bold=True)
    cf = get_font(22, bold=True)
    bob = math.sin(t_sec * 3.0) * 6
    mcy = mcy + bob

    if lay == "linear_chain":
        # Authentic zig-zag carbon chain (e.g. Lactic Acid C3H6O3, Ethanol, Fatty Acid, Acetylcholine!)
        pts = [(mcx - 165, mcy + 25), (mcx - 55, mcy - 45), (mcx + 55, mcy + 25), (mcx + 165, mcy - 45)]
        # Single bonds
        for i in range(len(pts) - 1):
            draw.line([pts[i], pts[i + 1]], fill=INK, width=10)
        # Double-bond =O on carbon 3
        c3x, c3y = pts[2]
        draw.line([(c3x - 7, c3y), (c3x - 7, c3y + 108)], fill=INK, width=6)
        draw.line([(c3x + 7, c3y), (c3x + 7, c3y + 108)], fill=INK, width=6)
        draw.ellipse((c3x - 28, c3y + 82, c3x + 28, c3y + 138), fill=(248, 113, 113), outline=INK, width=5)
        draw.text((c3x, c3y + 110), "O", font=cf, fill=(255, 255, 255), anchor="mm")

        # Side functional group on carbon 2 (top)
        c2x, c2y = pts[1]
        draw.line([(c2x, c2y), (c2x, c2y - 102)], fill=INK, width=8)
        draw.ellipse((c2x - 32, c2y - 134, c2x + 32, c2y - 70), fill=(254, 240, 138), outline=INK, width=5)
        draw.text((c2x, c2y - 102), groups[0][:5], font=nf, fill=INK, anchor="mm")

        # Draw carbon backbone spheres + end functional groups
        end_labels = [groups[2][:5], "C", "C", groups[1][:5]]
        for idx_p, (px, py) in enumerate(pts):
            rr = 42 if idx_p in (1, 2) else 34
            col = mol_col if idx_p in (1, 2) else (186, 230, 253)
            draw.ellipse((px - rr, py - rr, px + rr, py + rr), fill=col, outline=INK, width=6)
            if idx_p == 1:
                draw_face(draw, px, py, 32, emotion=emo, t_sec=t_sec)
            else:
                draw.text((px, py), end_labels[idx_p], font=cf if rr > 36 else nf, fill=INK, anchor="mm")
        return [(pts[1][0], pts[1][1] - 102), (pts[3][0], pts[3][1]), (c3x, c3y + 110)]

    elif lay == "purine_bicyclic":
        # Authentic bicyclic 6+5 ring (Caffeine, Theobromine, Adenosine, Serotonin!)
        r6, r5 = 84, 68
        c6x, c6y = mcx - 56, mcy
        c5x, c5y = mcx + 76, mcy
        # 6-membered ring
        draw_hexagon(draw, c6x, c6y, r6, mol_col, INK, 7, double_bonds=True, rot_deg=0)
        # 5-membered fused ring on right
        pent = [(c5x + r5 * math.cos(math.radians(i * 72 - 18)), c5y + r5 * math.sin(math.radians(i * 72 - 18))) for i in range(5)]
        draw.polygon(pent, fill=lighten(mol_col, 26), outline=INK, width=7)
        draw_face(draw, c6x, c6y, 50, emotion=emo, t_sec=t_sec)
        # Substituent arms (e.g. CH3, =O, N)
        subs = [
            (c6x - 130, c6y - 75, (c6x - 70, c6y - 40), groups[0]),
            (c6x - 130, c6y + 75, (c6x - 70, c6y + 40), groups[1]),
            (c5x + 115, c5y - 68, (c5x + 52, c5y - 38), groups[2]),
            (c5x + 110, c5y + 82, (c5x + 48, c5y + 42), groups[3]),
        ]
        for nx, ny, (ax, ay), gl in subs:
            draw.line([(ax, ay), (nx, ny)], fill=INK, width=7)
            draw.ellipse((nx - 30, ny - 30, nx + 30, ny + 30), fill=(254, 240, 138), outline=INK, width=4)
            draw.text((nx, ny), gl[:5], font=nf, fill=INK, anchor="mm")
        return [(subs[0][0], subs[0][1]), (subs[2][0], subs[2][1]), (subs[3][0], subs[3][1])]

    elif lay == "ionic_crystal":
        # Authentic crystalline / mineral lattice (Hydroxyapatite Ca10(PO4)6(OH)2, Fluorapatite, Ion Lattice!)
        coords = []
        colors_lat = [mol_col, (250, 204, 21), (56, 189, 248)]
        labels_lat = [groups[0][:5], groups[1][:5], groups[2][:5]]
        grid_pts = []
        for row in range(3):
            for col_i in range(3):
                gx = mcx + (col_i - 1) * 135
                gy = mcy + (row - 1) * 115
                grid_pts.append((gx, gy, row, col_i))
        # Lattice bonds
        for i, (x1, y1, r1, c1i) in enumerate(grid_pts):
            for x2, y2, r2, c2i in grid_pts[i + 1:]:
                if abs(r1 - r2) + abs(c1i - c2i) == 1:
                    draw.line([(x1, y1), (x2, y2)], fill=INK, width=6)
        # Ions
        for idx_g, (gx, gy, r1, c1i) in enumerate(grid_pts):
            is_center = (r1 == 1 and c1i == 1)
            rr = 48 if is_center else 32
            col_n = colors_lat[(r1 + c1i) % 3]
            draw.ellipse((gx - rr, gy - rr, gx + rr, gy + rr), fill=col_n, outline=INK, width=5)
            if is_center:
                draw_face(draw, gx, gy, 36, emotion=emo, t_sec=t_sec)
            else:
                draw.text((gx, gy), labels_lat[(r1 + c1i) % 3], font=nf, fill=INK, anchor="mm")
            coords.append((gx, gy))
        return [coords[0], coords[2], coords[8]]

    elif lay == "polyphenol_multi":
        # Multi-ring polyphenol (Tannin, Flavonoid)
        rc = [(mcx, mcy), (mcx - 135, mcy - 70), (mcx + 135, mcy - 70), (mcx, mcy + 140)]
        for rx, ry in rc[1:]:
            draw.line([(mcx, mcy), (rx, ry)], fill=INK, width=8)
            bx, by = (mcx + rx) / 2, (mcy + ry) / 2
            draw.ellipse((bx - 18, by - 18, bx + 18, by + 18), fill=(254, 202, 202), outline=INK, width=4)
            draw.text((bx, by), "O", font=nf, fill=INK, anchor="mm")
        for idx_r, (rx, ry) in enumerate(rc):
            draw_hexagon(draw, rx, ry, 68 if idx_r == 0 else 58, mol_col if idx_r == 0 else lighten(mol_col, 24), INK, 7, double_bonds=(idx_r > 0))
        draw_face(draw, mcx, mcy, 48, emotion=emo, t_sec=t_sec)
        nodes = [(mcx - 215, mcy - 110, rc[1]), (mcx + 215, mcy - 110, rc[2]), (mcx + 88, mcy + 184, rc[3])]
        for i_n, (nx, ny, (ax, ay)) in enumerate(nodes):
            draw.line([(ax, ay), (nx, ny)], fill=INK, width=6)
            draw.ellipse((nx - 24, ny - 24, nx + 24, ny + 24), fill=(254, 240, 138), outline=INK, width=4)
            draw.text((nx, ny), groups[i_n % len(groups)][:5], font=nf, fill=INK, anchor="mm")
        return [(nodes[0][0], nodes[0][1]), (nodes[1][0], nodes[1][1]), (nodes[2][0], nodes[2][1])]

    else:
        # single_benzene: Authentic single aromatic ring + side chain (Paracetamol, Aspirin, Dopamine, Histamine!)
        draw_hexagon(draw, mcx - 48, mcy, 92, mol_col, INK, 8, double_bonds=True, rot_deg=math.sin(t_sec * 1.4) * 2.5)
        draw_face(draw, mcx - 48, mcy, 54, emotion=emo, t_sec=t_sec)
        # Left substituent (e.g. -OH)
        lx, ly = mcx - 208, mcy
        draw.line([(mcx - 135, mcy), (lx, ly)], fill=INK, width=8)
        draw.ellipse((lx - 32, ly - 32, lx + 32, ly + 32), fill=(254, 240, 138), outline=INK, width=5)
        draw.text((lx, ly), groups[0][:5], font=nf, fill=INK, anchor="mm")
        # Right branched side chain (e.g. -NH-CO-CH3 or -CH2-CH2-NH2)
        p1 = (mcx + 106, mcy - 36)
        p2 = (mcx + 206, mcy + 34)
        p3 = (mcx + 106, mcy - 136)
        draw.line([(mcx + 40, mcy), p1, p2], fill=INK, width=8)
        draw.line([p1, p3], fill=INK, width=7)
        for (px, py), gl, bgc in [(p1, groups[1][:5], (186, 230, 253)), (p2, groups[2][:5], (254, 240, 138)), (p3, groups[3][:5], (254, 202, 202))]:
            draw.ellipse((px - 30, py - 30, px + 30, py + 30), fill=bgc, outline=INK, width=5)
            draw.text((px, py), gl, font=nf, fill=INK, anchor="mm")
        return [(lx, ly), p3, p2]


# ==============================================================================
# 5. ENGINE 9 TIPE ADEGAN DINAMIS (SEMUA VARIATIF — TIDAK PERNAH MONOTON!)
# ==============================================================================

def draw_organ_illustration(draw, cx, cy, organ_type: str, t_sec: float):
    org = str(organ_type or "heart").lower()
    pulse = 1.0 + 0.04 * math.sin(t_sec * 6.0)
    r = 155 * pulse

    if "liver" in org or "hati" in org:
        # Realistic stylized 2-lobe liver
        pts = [(cx - r * 1.15, cy - r * 0.25), (cx - r * 0.35, cy - r * 0.78), (cx + r * 1.05, cy - r * 0.42),
               (cx + r * 0.85, cy + r * 0.25), (cx - r * 0.25, cy + r * 0.55), (cx - r * 1.10, cy + r * 0.75)]
        draw.polygon(pts, fill=(168, 62, 68), outline=INK, width=8)
        draw.line([(cx - r * 0.05, cy - r * 0.65), (cx - r * 0.18, cy + r * 0.48)], fill=INK, width=6)
        # Green gallbladder tucked underneath
        draw.ellipse((cx - r * 0.45, cy + r * 0.32, cx - r * 0.05, cy + r * 0.78), fill=(34, 197, 94), outline=INK, width=6)
    elif "brain" in org or "otak" in org:
        draw_entity(draw, cx, cy, 138, shape="brain", color=(244, 140, 178), emotion="shock", t_sec=t_sec, with_arms=False)
    elif "kidney" in org or "ginjal" in org:
        for side in (-1, 1):
            kx = cx + side * 115
            draw.ellipse((kx - 68, cy - 110, kx + 68, cy + 110), fill=(185, 68, 78), outline=INK, width=8)
            draw.ellipse((kx - side * 52 - 32, cy - 44, kx - side * 52 + 32, cy + 44), fill=(254, 240, 138), outline=INK, width=5)
    elif "stomach" in org or "lambung" in org or "gut" in org or "usus" in org:
        # J-shaped cartoon stomach with bubbling acid level!
        draw.ellipse((cx - 135, cy - 105, cx + 135, cy + 135), fill=(244, 142, 158), outline=INK, width=8)
        draw.rectangle((cx - 72, cy - 195, cx - 22, cy - 75), fill=(244, 142, 158), outline=INK, width=7)
        draw.chord((cx - 115, cy - 15, cx + 115, cy + 118), 0, 180, fill=(250, 204, 21), outline=INK, width=5)
        for i in range(4):
            bx = cx - 60 + i * 40
            by = int(cy + 75 - ((t_sec * 40 + i * 18) % 55))
            draw.ellipse((bx - 9, by - 9, bx + 9, by + 9), fill=(255, 255, 255), outline=INK, width=3)
    elif "lung" in org or "paru" in org:
        draw.rectangle((cx - 22, cy - 195, cx + 22, cy - 55), fill=(226, 232, 240), outline=INK, width=6)
        for side in (-1, 1):
            draw.ellipse((cx + side * 105 - 88, cy - 115, cx + side * 105 + 88, cy + 135), fill=(251, 146, 168), outline=INK, width=8)
    elif "tooth" in org or "gigi" in org or "mouth" in org:
        draw_entity(draw, cx, cy, 145, shape="tooth", color=(248, 250, 252), emotion="sweat", t_sec=t_sec, with_arms=False)
    else:
        draw_entity(draw, cx, cy, 140, shape="heart", color=(239, 68, 68), emotion="sweat", t_sec=t_sec, with_arms=False)


def render_scene_frame(sc: dict, hero: dict, prodi_meta: dict, t_local: float, dur: float, video_title: str, is_first: bool = False) -> Image.Image:
    progress = clamp(t_local / max(0.2, dur), 0.0, 1.0)
    st = str(sc.get("scene_type") or "story_scene").lower()
    pal_name = str(sc.get("palette") or prodi_meta["default_palette"]).lower()
    c1, c2 = PALETTES.get(pal_name, PALETTES[prodi_meta["default_palette"]])
    bg_style = str(sc.get("bg_style") or "sunburst").lower()

    hero_shape = hero.get("shape", "ion")
    hero_color = hex_to_rgb(hero.get("color"), hex_to_rgb(prodi_meta["accent"]))
    hero_label = str(hero.get("symbol") or hero.get("name") or "")[:14]
    emo = sc.get("emotion", "happy")

    img = Image.new("RGB", (W, H), c1)
    draw = ImageDraw.Draw(img)

    # ------------------------------------------------------------------
    # 1. STORY_SCENE: Raka beraksi di 11 lokasi berbeda (dengan kucing/anjing/properti/gelembung zoom)!
    # ------------------------------------------------------------------
    if st == "story_scene":
        location = sc.get("location") or prodi_meta["preferred_locations"][0]
        draw_location_bg(draw, location, t_local)

        outfit = sc.get("raka_outfit") or ("casual" if is_first else prodi_meta["default_outfit"])
        pose = sc.get("raka_pose") or ("standing" if is_first else "waving")

        if pose == "closeup":
            # Close-up Raka di lokasi nyata (bukan pink sunburst melulu!)
            draw_raka(draw, W // 2, 760, scale=1.15, emotion=emo, outfit=outfit, pose="closeup", t_sec=t_local)
            if emo in ("shock", "sweat"):
                draw_outlined_text(draw, (575, 435 + math.sin(t_local * 8) * 6), "?!", get_font(78, True), fill=(250, 204, 21), stroke_w=9)
        else:
            raka_x = 225 if sc.get("companion") or sc.get("prop_icon") else W // 2
            draw_raka(draw, raka_x, 705, scale=1.12, emotion=emo, outfit=outfit, pose=pose, t_sec=t_local)

            # Companion (cat, dog, patient, or hero mascot!)
            comp = str(sc.get("companion") or "").lower()
            if comp in ("cat", "dog"):
                draw_entity(draw, 515, 760, 82, shape=comp, color=(251, 191, 36) if comp == "cat" else (194, 128, 72), emotion=sc.get("companion_emotion", "shock"), t_sec=t_local, with_arms=False)
            elif comp == "hero":
                draw_entity(draw, 515, 710 + math.sin(t_local * 5) * 10, 96, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)
            elif sc.get("prop_icon"):
                draw_mini_icon(draw, 485, 810, 66, icon_name=sc.get("prop_icon"), accent=hero_color)

            # Optional zoom bubble revealing the microscopic hero or key trigger!
            if sc.get("show_zoom_hero", is_first):
                pop = ease_out_back(clamp((t_local - 0.25) / 0.45, 0.0, 1.0))
                if pop > 0.05:
                    mx, my, mr = 530, 560, int(116 * pop)
                    draw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(240, 249, 255), outline=INK, width=8)
                    draw_entity(draw, mx, my - 4, max(22, int(mr * 0.52)), shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local, with_arms=False)

        # Opening Title on first scene OR crisp action badge on middle/closing scenes
        if is_first:
            title_txt = sanitize_badge(video_title, prodi_meta["label"], 40)
            t_lines = textwrap.wrap(title_txt, width=15)[:3]
            tf = get_font(54, bold=True)
            yt = 118
            for line in t_lines:
                draw_outlined_text(draw, (W // 2, yt), line, tf, fill=(255, 255, 255), stroke_color=INK, stroke_w=8)
                yt += 64
        else:
            badge = sanitize_badge(sc.get("badge_text"), "TIPS KLINIS")
            draw_tilted_pill_badge(img, W // 2, 180, badge, bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=40)
            if sc.get("sub_text"):
                sub = str(sc["sub_text"]).strip().upper()[:36]
                sf = fit_font(draw, sub, 640, 28, min_size=18, bold=True)
                draw_outlined_text(draw, (W // 2, 272), sub, sf, fill=(255, 255, 255), stroke_w=6)

    # ------------------------------------------------------------------
    # 2. SPLIT_COMPARE: Layar Terbelah 2 (MITOS vs FAKTA / NORMAL vs BAHAYA / MANUSIA vs HEWAN)
    # ------------------------------------------------------------------
    elif st == "split_compare":
        left_title = sanitize_badge(sc.get("left_title"), "ANGGAPAN SALAH", 18)
        right_title = sanitize_badge(sc.get("right_title"), "FAKTA ILMIAH", 18)
        left_sub = str(sc.get("left_detail") or "").strip().upper()[:26]
        right_sub = str(sc.get("right_detail") or "").strip().upper()[:26]

        # Split Top vs Bottom (clean horizontal split looks awesome on 9:16 Reels!)
        top_c = (220, 62, 74) if sc.get("top_is_bad", True) else c1
        bot_c = (24, 168, 108) if sc.get("top_is_bad", True) else c2
        draw.rectangle((0, 0, W, 560), fill=top_c)
        draw.rectangle((0, 560, W, H), fill=bot_c)
        draw.line([(0, 560), (W, 560)], fill=INK, width=10)

        # VS circle in center divider
        draw.ellipse((W // 2 - 48, 512, W // 2 + 48, 608), fill=(250, 204, 21), outline=INK, width=7)
        draw_outlined_text(draw, (W // 2, 560), "VS", get_font(36, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=2)

        # Top panel
        pop1 = ease_out_back(clamp(t_local / 0.40, 0.0, 1.0))
        draw_tilted_pill_badge(img, W // 2, 145, left_title, bg_rgb=(254, 226, 226), text_rgb=(153, 27, 27), angle_deg=-1.5, font_size=34, scale=pop1)
        draw_mini_icon(draw, 195, 345, 76, icon_name=sc.get("icon_left", "warning"), accent=(239, 68, 68))
        draw_entity(draw, 485, 340 + math.sin(t_local * 5) * 8, 86, shape=sc.get("partner_shape") or hero_shape, color=hex_to_rgb(sc.get("partner_color"), (245, 158, 11)), emotion="shock", t_sec=t_local, with_arms=False)
        if left_sub:
            draw_outlined_text(draw, (W // 2, 470), left_sub, fit_font(draw, left_sub, 640, 28, 18), fill=(255, 255, 255), stroke_w=5)

        # Bottom panel
        pop2 = ease_out_back(clamp((t_local - 0.35) / 0.40, 0.0, 1.0))
        draw_tilted_pill_badge(img, W // 2, 690, right_title, bg_rgb=(220, 252, 231), text_rgb=(22, 101, 52), angle_deg=1.5, font_size=34, scale=pop2)
        draw_mini_icon(draw, 195, 865, 76, icon_name=sc.get("icon_right", "check"), accent=(34, 197, 94))
        draw_entity(draw, 485, 860 + math.sin(t_local * 5 + 1) * 8, 86, shape=hero_shape, color=hero_color, emotion="happy", t_sec=t_local, with_arms=False)
        if right_sub:
            draw_outlined_text(draw, (W // 2, 985), right_sub, fit_font(draw, right_sub, 640, 28, 18), fill=(255, 255, 255), stroke_w=5)

        if is_first:
            title_txt = sanitize_badge(video_title, prodi_meta["label"], 36)
            draw_outlined_text(draw, (W // 2, 62), title_txt, fit_font(draw, title_txt, 660, 38, 22), fill=(250, 204, 21), stroke_w=7)

    # ------------------------------------------------------------------
    # 3. ORGAN_ZOOM: Ilustrasi Organ Tubuh Nyata + Target Radar + Penjelasan!
    # ------------------------------------------------------------------
    elif st == "organ_zoom":
        draw_styled_bg(draw, bg_style if bg_style != "sunburst" else "grid_lab", c1, c2, t_local)
        draw_tilted_pill_badge(img, W // 2, 185, sanitize_badge(sc.get("badge_text"), "ORGAN TARGET"), bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=38)
        if sc.get("sub_text"):
            sub = str(sc["sub_text"]).strip().upper()[:34]
            draw_outlined_text(draw, (W // 2, 275), sub, fit_font(draw, sub, 640, 28, 18), fill=(255, 255, 255), stroke_w=5)

        # Clean spotlight circle behind organ
        draw.ellipse((W // 2 - 235, 360, W // 2 + 235, 830), fill=(248, 250, 252), outline=INK, width=8)
        draw_organ_illustration(draw, W // 2, 595, sc.get("organ_type", "heart"), t_local)

        # Animated target pulsing radar ring + mini hero molecule entering!
        rr = int(38 + 18 * abs(math.sin(t_local * 5.0)))
        tx, ty = W // 2 + 62, 575
        draw.ellipse((tx - rr, ty - rr, tx + rr, ty + rr), outline=(239, 68, 68), width=6)
        hx = int(110 + ease_out_cubic(progress) * (W // 2 - 90))
        draw_entity(draw, hx, 865, 76, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local, with_arms=False)

    # ------------------------------------------------------------------
    # 4. TIMELINE_STAGE: Kronologi Waktu Berjalan (MENIT 0 -> MENIT 15 -> MENIT 60)
    # ------------------------------------------------------------------
    elif st == "timeline_stage":
        draw_styled_bg(draw, bg_style if bg_style != "sunburst" else "gradient_soft", c1, c2, t_local)
        draw_tilted_pill_badge(img, W // 2, 165, sanitize_badge(sc.get("badge_text"), "KRONOLOGI REAKSI"), bg_rgb=(250, 204, 21), angle_deg=-1.5, font_size=38)

        milestones = (sc.get("milestones") or [
            {"time": "MENIT 1", "text": "ZAT MASUK KE TUBUH", "icon": "cup"},
            {"time": "MENIT 15", "text": "DISERAP KE DARAH", "icon": "blood"},
            {"time": "MENIT 45", "text": "EFEK PUNCAK TERJADI", "icon": "molecule"},
        ])[:3]

        # Vertical timeline bar on left
        bar_x = 135
        draw.line([(bar_x, 310), (bar_x, 825)], fill=INK, width=14)
        fill_h = int(310 + progress * 515)
        draw.line([(bar_x, 310), (bar_x, fill_h)], fill=(250, 204, 21), width=8)

        ys = [340, 565, 790]
        for idx_m, ms in enumerate(milestones):
            my = ys[idx_m]
            pop = ease_out_back(clamp((t_local - idx_m * (dur / 4.2)) / 0.35, 0.0, 1.0))
            if pop <= 0.05:
                continue
            # Node circle on timeline
            draw.ellipse((bar_x - 32, my - 32, bar_x + 32, my + 32), fill=(250, 204, 21), outline=INK, width=6)
            draw_mini_icon(draw, bar_x, my, 24, icon_name=ms.get("icon", "clock"), accent=hero_color)

            # White info card on right
            cx0, cy0, cx1, cy1 = 200, my - 68, W - 44, my + 68
            draw.rounded_rectangle((cx0 + 6, cy0 + 8, cx1 + 6, cy1 + 8), radius=22, fill=INK)
            draw.rounded_rectangle((cx0, cy0, cx1, cy1), radius=22, fill=(255, 255, 255), outline=INK, width=6)

            t_lbl = str(ms.get("time") or f"TAHAP {idx_m+1}").strip().upper()[:16]
            draw.rounded_rectangle((cx0 + 18, cy0 + 14, cx0 + 210, cy0 + 50), radius=10, fill=c1, outline=INK, width=3)
            draw.text((cx0 + 114, cy0 + 32), t_lbl, font=fit_font(draw, t_lbl, 176, 20, 14), fill=(255, 255, 255), anchor="mm")

            m_txt = str(ms.get("text") or "").strip().upper()[:38]
            mlines = textwrap.wrap(m_txt, width=22)[:2]
            ty_m = cy0 + 76
            mf = get_font(23, bold=True)
            for ml in mlines:
                draw.text((cx0 + 22, ty_m), ml, font=mf, fill=INK, anchor="lm")
                ty_m += 30

    # ------------------------------------------------------------------
    # 5. CHEMICAL_BLUEPRINT: 5 Struktur Kimia Akurat + Variasi Tema Kartu!
    # ------------------------------------------------------------------
    elif st == "chemical_blueprint":
        draw_styled_bg(draw, bg_style if bg_style != "sunburst" else "dark_blueprint", c1, c2, t_local)
        px0, py0, px1, py1 = 40, 180, W - 40, 915
        draw.rounded_rectangle((px0 + 8, py0 + 10, px1 + 8, py1 + 10), radius=28, fill=INK)
        card_dark = (bg_style == "dark_blueprint")
        panel_bg = (22, 36, 68) if card_dark else (248, 252, 255)
        grid_col = (34, 54, 96) if card_dark else (226, 236, 248)
        draw.rounded_rectangle((px0, py0, px1, py1), radius=28, fill=panel_bg, outline=INK, width=8)
        for gx in range(px0 + 44, px1, 44):
            draw.line([(gx, py0 + 8), (gx, py1 - 8)], fill=grid_col, width=2)
        for gy in range(py0 + 44, py1, 44):
            draw.line([(px0 + 8, gy), (px1 - 8, gy)], fill=grid_col, width=2)

        chem_name = sanitize_badge(sc.get("chemical_name") or sc.get("badge_text"), "STRUKTUR KIMIA", 26)
        chem_formula = str(sc.get("formula") or hero.get("formula") or "").strip()[:30]
        draw_tilted_pill_badge(img, W // 2, py0, chem_name, bg_rgb=(250, 204, 21), angle_deg=-1.6, font_size=34)
        if chem_formula:
            fcol = (250, 204, 21) if card_dark else (30, 58, 138)
            scol = INK if card_dark else (255, 255, 255)
            draw_outlined_text(draw, (W // 2, py0 + 60), chem_formula, fit_font(draw, chem_formula, 580, 26, 18), fill=fcol, stroke_color=scol, stroke_w=4)

        mol_col = hex_to_rgb(sc.get("molecule_color"), hero_color)
        groups = sc.get("functional_groups") or ["-OH", "-COOH", "-NH2", "=O"]
        if isinstance(groups, str):
            groups = [g.strip() for g in groups.split(",") if g.strip()]
        targets = draw_accurate_chemical(draw, W // 2, 555, sc.get("chem_layout", "single_benzene"), mol_col, groups, emo, t_local)

        callouts = sc.get("callouts") or ["STRUKTUR INTI", "GUGUS AKTIF", "SITUS REAKSI"]
        label_positions = [(185, 315), (535, 340), (505, 845)]
        for i_c, txt_c in enumerate(callouts[:3]):
            reveal = ease_out_back(clamp((t_local - i_c * 0.40) / 0.36, 0.0, 1.0))
            if reveal <= 0.1:
                continue
            lx, ly = label_positions[i_c]
            tx, ty = targets[i_c % len(targets)]
            lbl = str(txt_c).strip().upper()[:18]
            cf = fit_font(draw, lbl, 240, 19, 14, bold=True)
            bb = draw.textbbox((0, 0), lbl, font=cf)
            lw, lh = bb[2] - bb[0], bb[3] - bb[1]
            lx = int(clamp(lx, px0 + lw / 2 + 22, px1 - lw / 2 - 22))
            draw_curved_pointer(draw, lx, ly + (18 if ly < ty else -18), tx, ty, curve_dx=-22 if i_c == 0 else 22)
            draw.rounded_rectangle((lx - lw / 2 - 12, ly - lh / 2 - 8, lx + lw / 2 + 12, ly + lh / 2 + 8), radius=11, fill=(250, 204, 21), outline=INK, width=4)
            draw.text((lx, ly), lbl, font=cf, fill=INK, anchor="mm")

    # ------------------------------------------------------------------
    # 6. PATHWAY_JOURNEY: 6 Penampang Organ/Jaringan Berbeda
    # ------------------------------------------------------------------
    elif st == "pathway_journey":
        env = str(sc.get("pathway_type") or "blood_vessel").lower()
        if "gut" in env or "villi" in env or "usus" in env:
            draw.rectangle((0, 0, W, H), fill=(244, 152, 168))
            draw.rectangle((0, 300, W, 880), fill=(255, 232, 214))
            for x in range(-40, W + 80, 76):
                draw.ellipse((x, 220, x + 76, 365), fill=(244, 152, 168), outline=INK, width=6)
                draw.ellipse((x, 815, x + 76, 960), fill=(244, 152, 168), outline=INK, width=6)
            draw.rectangle((0, 0, W, 285), fill=(244, 152, 168))
            draw.rectangle((0, 895, W, H), fill=(244, 152, 168))
            lane_y = 590
        elif "tooth" in env or "enamel" in env or "gigi" in env:
            draw.rectangle((0, 0, W, 430), fill=(186, 230, 253))
            draw.rectangle((0, 430, W, 620), fill=(248, 250, 252), outline=INK, width=7)
            draw.rectangle((0, 620, W, 840), fill=(254, 240, 178), outline=INK, width=7)
            draw.rectangle((0, 840, W, H), fill=(251, 113, 133), outline=INK, width=7)
            for ly, lbl in [(465, "ENAMEL"), (655, "DENTIN"), (875, "PULPA SARAF")]:
                draw_outlined_text(draw, (118, ly), lbl, get_font(22, True), fill=INK, stroke_color=(255, 255, 255), stroke_w=4)
            lane_y = 370
        elif "nerve" in env or "synapse" in env or "brain" in env:
            draw.rectangle((0, 0, W, H), fill=(30, 27, 75))
            draw.rectangle((0, 430, W, 750), fill=(67, 56, 202), outline=INK, width=7)
            for mx in range(40, W, 160):
                draw.rounded_rectangle((mx, 395, mx + 125, 455), radius=24, fill=(165, 180, 252), outline=INK, width=6)
                draw.rounded_rectangle((mx, 725, mx + 125, 785), radius=24, fill=(165, 180, 252), outline=INK, width=6)
            lane_y = 590
        elif "lung" in env or "alveoli" in env:
            draw.rectangle((0, 0, W, H), fill=(254, 205, 211))
            for ax, ay in [(140, 320), (360, 290), (580, 320), (140, 880), (360, 910), (580, 880)]:
                draw.ellipse((ax - 115, ay - 115, ax + 115, ay + 115), fill=(255, 241, 242), outline=INK, width=6)
            draw.rectangle((0, 390, W, 810), fill=(255, 241, 242))
            lane_y = 600
        elif "kidney" in env or "tubule" in env:
            draw.rectangle((0, 0, W, H), fill=(180, 83, 9))
            draw.rectangle((0, 340, W, 850), fill=(254, 243, 199), outline=INK, width=7)
            for x in range(0, W, 110):
                draw.rounded_rectangle((x, 295, x + 104, 355), radius=14, fill=(245, 158, 11), outline=INK, width=5)
                draw.rounded_rectangle((x, 835, x + 104, 895), radius=14, fill=(245, 158, 11), outline=INK, width=5)
            lane_y = 595
        else:
            draw.rectangle((0, 0, W, H), fill=(153, 27, 27))
            draw.rectangle((0, 330, W, 860), fill=(220, 38, 38), outline=INK, width=7)
            for x in range(0, W, 120):
                draw.rounded_rectangle((x, 285, x + 116, 345), radius=18, fill=(248, 113, 113), outline=INK, width=5)
                draw.rounded_rectangle((x, 845, x + 116, 905), radius=18, fill=(248, 113, 113), outline=INK, width=5)
            lane_y = 595

        for i in range(8):
            fx = int((i * 130 + t_local * 210) % (W + 120) - 60)
            fy = lane_y - 150 + (i % 5) * 75
            draw.line([(fx, fy), (fx + 48, fy)], fill=(255, 255, 255), width=5)

        hx = int(140 + progress * (W - 280))
        hy = int(lane_y + math.sin(t_local * 7.0) * 20)
        draw_entity(draw, hx, hy, 108, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)
        draw_tilted_pill_badge(img, W // 2, 165, sanitize_badge(sc.get("badge_text"), "JALUR TUBUH"), bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=34)

    # ------------------------------------------------------------------
    # 7. BATTLE_ARENA: Duel / Interaksi Molekul & Reseptor (5 Mode Berbeda!)
    # ------------------------------------------------------------------
    elif st == "battle_arena":
        mode = str(sc.get("interaction_mode") or "trap_bind").lower()
        draw_styled_bg(draw, bg_style, c1, c2, t_local)

        ant_shape = sc.get("partner_shape") or "polyphenol"
        ant_color = hex_to_rgb(sc.get("partner_color"), (217, 119, 6))
        ant_label = str(sc.get("partner_label") or "SENYAWA B")[:14]

        if "barrier" in mode or "block" in mode or "wall" in mode:
            wall_y = 665
            draw.rectangle((0, wall_y, W, H), fill=(244, 152, 168), outline=INK, width=7)
            draw.rectangle((W // 2 - 48, wall_y - 4, W // 2 + 48, wall_y + 145), fill=(255, 241, 242), outline=INK, width=6)
            blbl = str(sc.get("barrier_label") or "PINTU SERAP SEL").strip().upper()[:24]
            draw_outlined_text(draw, (W // 2, wall_y + 185), blbl, fit_font(draw, blbl, 640, 28, 16), fill=(255, 255, 255), stroke_w=5)
            bounce = abs(math.sin(t_local * 4.5)) * 72
            cy_b = wall_y - 135 - bounce
            draw_entity(draw, W // 2 - 60, cy_b, 84, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, W // 2 + 60, cy_b, 82, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock", t_sec=t_local, with_arms=False)
            if bounce < 25:
                draw_outlined_text(draw, (W // 2, wall_y - 12), "X", get_font(76, True), fill=(239, 68, 68), stroke_w=8)
            draw_tilted_pill_badge(img, W // 2, 195, sanitize_badge(sc.get("badge_text"), "TERBLOKIR!"), bg_rgb=(250, 204, 21), angle_deg=-2.2, font_size=38)

        elif "receptor" in mode or "lock" in mode:
            # Receptor dock at bottom: Partner steals the receptor slot so Hero can't dock! (e.g. Caffeine blocking Adenosine!)
            ry = 710
            draw.rounded_rectangle((W // 2 - 140, ry, W // 2 + 140, ry + 135), radius=24, fill=(71, 85, 105), outline=INK, width=7)
            draw.chord((W // 2 - 75, ry - 48, W // 2 + 75, ry + 62), 0, 180, fill=c1, outline=INK, width=6)
            rlbl = str(sc.get("barrier_label") or "RESEPTOR SEL").strip().upper()[:22]
            draw_outlined_text(draw, (W // 2, ry + 95), rlbl, fit_font(draw, rlbl, 250, 22, 14), fill=(255, 255, 255), stroke_w=4)
            p_in = ease_out_cubic(clamp(progress / 0.5, 0.0, 1.0))
            ay = int(380 + p_in * 245)
            draw_entity(draw, W // 2, ay, 82, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            # Hero bouncing off on the right!
            hx = W // 2 + 175 + int(abs(math.sin(t_local * 5.0)) * 35)
            draw_entity(draw, hx, 535, 76, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock", t_sec=t_local, with_arms=False)
            draw_tilted_pill_badge(img, W // 2, 190, sanitize_badge(sc.get("badge_text"), "RESEPTOR DIKUNCI!"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)

        elif "separate" in mode or "filter" in mode:
            draw.rectangle((0, 735, W, H), fill=darken(c1, 22), outline=INK, width=7)
            for dx in range(20, W - 20, 44):
                draw.line([(dx, 555), (dx + 24, 555)], fill=(255, 255, 255), width=6)
            hy = int(680 - ease_out_cubic(progress) * 320)
            draw_entity(draw, W // 2, hy, 100, shape=hero_shape, color=hero_color, label=hero_label, emotion="happy", t_sec=t_local)
            comps = sc.get("left_behind") or [ant_label, "RESIDU"]
            for idx_cp, (px, clbl) in enumerate(zip([180, 540], comps[:2])):
                draw_entity(draw, px, 745 + math.sin(t_local * 4 + idx_cp) * 6, 54, shape=ant_shape, color=ant_color, emotion="shock", t_sec=t_local, with_arms=False)
                draw_tilted_pill_badge(img, px, 645, str(clbl)[:12], bg_rgb=(250, 204, 21) if idx_cp == 0 else (255, 255, 255), angle_deg=-2.0 + idx_cp * 4.0, font_size=24)
            draw_tilted_pill_badge(img, W // 2, 165, sanitize_badge(sc.get("badge_text"), "PROSES PEMISAHAN"), bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=34)

        else:
            # TRAP_BIND / ATTACK_DEFEND
            p_move = ease_out_cubic(clamp(progress / 0.55, 0.0, 1.0))
            sep = int(195 - p_move * 102)
            hx_l, hx_r = W // 2 - sep, W // 2 + sep
            cy_m = 585 + math.sin(t_local * 5.0) * 10
            if p_move > 0.70:
                for off_y in (-26, 0, 26):
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=(250, 204, 21), width=12)
                    draw.line([(hx_l + 40, cy_m + off_y), (hx_r - 40, cy_m + off_y)], fill=INK, width=5)
                draw_mini_icon(draw, W // 2, cy_m - 125, 42, icon_name="lock", accent=hero_color)
            draw_entity(draw, hx_l, cy_m, 98, shape=ant_shape, color=ant_color, label=ant_label, emotion="angry", t_sec=t_local, with_arms=False)
            draw_entity(draw, hx_r, cy_m, 92, shape=hero_shape, color=hero_color, label=hero_label, emotion="shock" if p_move > 0.7 else "sweat", t_sec=t_local, with_arms=False)
            draw_tilted_pill_badge(img, W // 2, 215, sanitize_badge(sc.get("badge_text"), "REAKSI PENGIKATAN"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)

    # ------------------------------------------------------------------
    # 8. FLOWCHART_STEPS: Alur 3-4 Kotak Berikon (Bisa Horizontal atau Tangga!)
    # ------------------------------------------------------------------
    elif st == "flowchart_steps":
        draw_styled_bg(draw, bg_style, c1, c2, t_local)
        steps = (sc.get("steps") or [
            {"label": "PEMICU", "icon": "cup"},
            {"label": "REAKSI", "icon": "molecule"},
            {"label": "DAMPAK", "icon": "lock"},
        ])[:4]
        n = max(2, len(steps))
        box_s = 136 if n <= 3 else 120
        gap = 52 if n <= 3 else 32
        start_x = (W - (n * box_s + (n - 1) * gap)) // 2
        box_y = 315

        for i, stp in enumerate(steps):
            pop = ease_out_back(clamp((t_local - i * 0.28) / 0.34, 0.0, 1.0))
            if pop <= 0.05:
                continue
            bx = start_x + i * (box_s + gap) + box_s // 2
            by = box_y + box_s // 2
            hs = int((box_s / 2) * pop)
            draw.rounded_rectangle((bx - hs + 6, by - hs + 8, bx + hs + 6, by + hs + 8), radius=22, fill=INK)
            draw.rounded_rectangle((bx - hs, by - hs, bx + hs, by + hs), radius=22, fill=(255, 255, 255), outline=INK, width=7)
            draw_mini_icon(draw, bx, by, max(16, int(hs * 0.70)), icon_name=stp.get("icon", "molecule"), accent=hero_color)
            lbl = str(stp.get("label") or f"TAHAP {i+1}").strip().upper()[:14]
            lf = fit_font(draw, lbl, box_s + 24, 22 if n <= 3 else 18, 13, bold=True)
            draw_outlined_text(draw, (bx, box_y + box_s + 36), lbl, lf, fill=(255, 255, 255), stroke_w=5)
            if i < n - 1:
                ax = start_x + (i + 1) * box_s + i * gap + gap // 2
                draw.polygon([(ax - 11, by - 15), (ax + 13, by), (ax - 11, by + 15)], fill=(250, 204, 21), outline=INK, width=4)

        draw_tilted_pill_badge(img, W // 2, 575, sanitize_badge(sc.get("badge_text"), "ALUR MEKANISME"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)
        draw_entity(draw, W // 2, 790 + math.sin(t_local * 6.5) * 10, 114, shape=hero_shape, color=hero_color, emotion=emo or "excited", t_sec=t_local)

    # ------------------------------------------------------------------
    # 9. GAUGE_METER: Meteran / Grafik Naik-Turun Real-Time
    # ------------------------------------------------------------------
    elif st == "gauge_meter":
        draw_styled_bg(draw, bg_style, c1, c2, t_local)
        direction = str(sc.get("direction") or "down").lower()
        going_up = direction in ("up", "naik", "increase", "high")

        gx, gy_top, gy_bot = 148, 310, 810
        draw.rounded_rectangle((gx - 28, gy_top, gx + 28, gy_bot), radius=28, fill=(248, 250, 252), outline=INK, width=7)
        cur_lvl = (0.22 + 0.66 * ease_out_cubic(progress)) if going_up else (0.86 - 0.62 * ease_out_cubic(progress))
        fill_y = int(gy_bot - (gy_bot - gy_top - 40) * cur_lvl)
        fill_col = (239, 68, 68) if going_up else (59, 130, 246)
        draw.rounded_rectangle((gx - 18, fill_y, gx + 18, gy_bot - 6), radius=16, fill=fill_col)
        draw.ellipse((gx - 48, gy_bot - 42, gx + 48, gy_bot + 54), fill=fill_col, outline=INK, width=7)
        for ty in range(gy_top + 45, gy_bot - 50, 55):
            draw.line([(gx + 28, ty), (gx + 46, ty)], fill=INK, width=5)

        arr_x = W - 114
        if going_up:
            draw_cartoon_arrow(draw, arr_x, 825, arr_x, 340, fill=(250, 204, 21), shaft_w=26, head_w=62, head_len=52)
        else:
            draw_cartoon_arrow(draw, arr_x, 340, arr_x, 825, fill=(250, 204, 21), shaft_w=26, head_w=62, head_len=52)

        draw_tilted_pill_badge(img, W // 2 + 16, 200, sanitize_badge(sc.get("badge_text"), "NAIK DRASTIS" if going_up else "TURUN DRASTIS"), bg_rgb=(250, 204, 21), angle_deg=-2.0, font_size=38)
        if sc.get("meter_label"):
            ml = str(sc["meter_label"]).strip().upper()[:24]
            draw_outlined_text(draw, (W // 2 + 16, 320), ml, fit_font(draw, ml, 380, 32, 18), fill=(255, 255, 255), stroke_w=6)
        draw_entity(draw, W // 2 + 10, 600 + math.sin(t_local * 8.0) * 10, 114, shape=hero_shape, color=hero_color, label=hero_label, emotion=emo or "sweat", t_sec=t_local)

    # ------------------------------------------------------------------
    # 10. BIG_STAT_CARD: Angka Statistik Raksasa + Visual Grid Proporsi!
    # ------------------------------------------------------------------
    else:
        draw_styled_bg(draw, bg_style, c1, c2, t_local)
        stat_num = str(sc.get("stat_number") or "60%").strip().upper()[:14]
        stat_sub = str(sc.get("stat_label") or "EFEK KLINIS").strip().upper()[:26]
        stat_res = sanitize_badge(sc.get("badge_text"), "DAMPAK NYATA", 26)

        pop = ease_out_back(clamp(t_local / 0.45, 0.0, 1.0))
        draw_outlined_text(draw, (W // 2, 185), stat_num, fit_font(draw, stat_num, 620, max(44, int(86 * pop)), 32), fill=(255, 255, 255), stroke_w=10)
        draw_outlined_text(draw, (W // 2, 268), stat_sub, fit_font(draw, stat_sub, 620, 32, 18), fill=(255, 255, 255), stroke_w=6)
        draw_tilted_pill_badge(img, W // 2, 375, stat_res, bg_rgb=(250, 204, 21), angle_deg=-1.8, font_size=36, scale=pop)
        draw_entity(draw, W // 2, 700, int(138 * (0.90 + 0.14 * pop)), shape=hero_shape, color=hero_color, label=hero_label, emotion=emo, t_sec=t_local)

    return img


# ==============================================================================
# 6. BANK API GEMINI, TTS 3-LAPIS, KARAOKE SUBTITLE & RENDER PIPE FFmpeg (APAD FIX)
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
        "User-Agent": "LentiformReelsBot/5.1",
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
    upload_url = f"https://uploads.github.com/repos/{repo}/releases/{release_id}/assets?name={urllib.parse.quote(asset_name)}"
    req = urllib.request.Request(upload_url, data=file_path.read_bytes(), method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", content_type)
    req.add_header("User-Agent", "LentiformReelsBot/5.1")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        dl_url = res.get("browser_download_url")
        if not dl_url:
            raise RuntimeError("GitHub tidak mengembalikan browser_download_url.")
        return dl_url


def current_wib_month_info():
    """Menggunakan WIB (UTC+7) agar reset bulanan tepat tanggal 1 jam 00:00 WIB."""
    now_wib = datetime.fromtimestamp(time.time() + 7 * 3600, tz=timezone.utc)
    ym = now_wib.strftime("%Y-%m")
    return ym, f"reels-{ym}"


def github_delete(url: str, token: str):
    req = urllib.request.Request(url, method="DELETE")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "LentiformReelsBot/5.1")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        if err.code in (404, 422):
            return err.code
        raise


def cleanup_previous_months(db, repo: str, token: str, current_ym: str, current_month_tag: str):
    """
    Auto-reset bulanan:
    1) Menghapus semua dokumen Firestore `lentiform_reels` dari bulan sebelumnya.
    2) Menghapus semua GitHub Release lama (`reels-YYYY-MM` selain bulan ini) beserta git tag-nya.
    Dipanggil SETELAH batch pertama bulan baru terunggah agar feed website tidak pernah kosong (0 video).
    """
    print(f"\n[RESET BULANAN] Memeriksa & membersihkan arsip bulan sebelum {current_ym}...")
    # 1. Bersihkan dokumen Firestore bulan sebelumnya
    deleted_docs = 0
    try:
        all_docs = list(db.collection("lentiform_reels").stream())
        to_delete = []
        for snap in all_docs:
            data = snap.to_dict() or {}
            doc_mtag = str(data.get("monthTag") or "").strip()
            created_ym = str(data.get("createdAt") or "")[:7]
            is_current = (doc_mtag == current_month_tag) or (not doc_mtag and created_ym == current_ym)
            if not is_current:
                to_delete.append(snap.reference)

        for i in range(0, len(to_delete), 400):
            batch = db.batch()
            for ref in to_delete[i:i + 400]:
                batch.delete(ref)
            batch.commit()
            deleted_docs += len(to_delete[i:i + 400])
        if deleted_docs:
            print(f"   -> {deleted_docs} dokumen Firestore bulan lama berhasil dihapus.")
    except Exception as exc:
        print(f"[WARN] Gagal membersihkan sebagian dokumen Firestore lama: {exc}")

    # 2. Bersihkan GitHub Releases + Git Tags bulan sebelumnya
    deleted_releases = 0
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "LentiformReelsBot/5.1",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        _, rels = http_json(f"https://api.github.com/repos/{repo}/releases?per_page=30", payload=None, headers=headers, method="GET", timeout=30)
        if isinstance(rels, list):
            for r in rels:
                tag = str(r.get("tag_name") or "")
                rid = r.get("id")
                if tag.startswith("reels-") and tag != current_month_tag and rid:
                    github_delete(f"https://api.github.com/repos/{repo}/releases/{rid}", token)
                    github_delete(f"https://api.github.com/repos/{repo}/git/refs/tags/{urllib.parse.quote(tag)}", token)
                    deleted_releases += 1
                    print(f"   -> GitHub Release lama `{tag}` berhasil dihapus.")
    except Exception as exc:
        print(f"[WARN] Gagal membersihkan GitHub Release lama: {exc}")

    if deleted_docs == 0 and deleted_releases == 0:
        print("   -> Tidak ada arsip bulan lama yang perlu dihapus.")


def discover_available_models(api_key: str) -> list:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote(api_key)}&pageSize=50"
    try:
        _, data = http_json(url, payload=None, method="GET", timeout=20)
        found = []
        for m in data.get("models") or []:
            if "generateContent" not in (m.get("supportedGenerationMethods") or []):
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
    text = "".join(p["text"] for p in parts if isinstance(p, dict) and p.get("text") and not p.get("thought"))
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
                "generationConfig": {"temperature": 0.85, "responseMimeType": "application/json"},
            }
            try:
                status, data = http_json(url, payload, timeout=75)
                if status != 200:
                    errors_seen.append(f"Key#{key_num} {model}: HTTP {status}")
                    continue
                result = extract_json_text(data)
                print(f"   -> Storyboard v5.1 berhasil dibuat memakai Key#{key_num} ({model})")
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
                        model_queue.extend(extra)
                continue
            except Exception as exc:
                msg = f"Key#{key_num} {model}: {exc}"
                errors_seen.append(msg)
                print(f"[WARN] {msg}")
                continue
    raise RuntimeError(f"Semua key Bank API Gemini gagal: {' | '.join(errors_seen[-4:])}")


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
    wav_path.unlink(missing_ok=True)


def synth_via_gemini_tts(keys, text: str, voice_name: str, mp3_path: Path):
    start = random.randrange(len(keys))
    for ki in range(len(keys)):
        key_num = (start + ki) % len(keys) + 1
        key = keys[(start + ki) % len(keys)]
        for model in GEMINI_TTS_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}"
            for vcfg in [{"prebuiltVoiceConfig": {"voiceName": voice_name}}, {"voice": voice_name}]:
                payload = {
                    "contents": [{"role": "user", "parts": [{"text": text}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": vcfg}},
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
    chunks, cur = [], ""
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
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=id&client=tw-ob&q={urllib.parse.quote(ch)}"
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
        subprocess.run(["ffmpeg", "-y", "-loglevel", "warning", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(mp3_path)], check=True)
        lst.unlink(missing_ok=True)
        for s in seg_files:
            s.unlink(missing_ok=True)
    return "google-http-tts:id"


async def synth_scene_voice(keys, text: str, gemini_voice: str, edge_voices: list, mp3_path: Path):
    provider = synth_via_gemini_tts(keys, text, gemini_voice, mp3_path)
    if provider:
        return provider, []
    provider, words = await synth_via_edge_tts(text, edge_voices, mp3_path)
    if provider:
        return provider, words
    return synth_via_google_http_tts(text, mp3_path), []


def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
    ], text=True).strip()
    return max(1.6, float(out))


def ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int((sec % 3600) // 60):02d}:{sec % 60:05.2f}"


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
Style: TikTokSub,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00121826,&H96121826,1,0,0,0,100,100,0,0,1,6,2,2,42,42,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    cursor = 0.0
    YELLOW, WHITE = "{\\c&H0015CCFA&}", "{\\c&H00FFFFFF&}"

    for sc in scenes_timing:
        dur = sc["duration"]
        speech_dur = max(1.0, dur - 0.16)
        raw_words = sc.get("words") or []
        if raw_words:
            timed = [{"w": str(w["text"]).strip().upper(), "t0": cursor + w["offset"], "t1": cursor + w["offset"] + max(0.18, w["duration"])} for w in raw_words if str(w.get("text") or "").strip()]
        else:
            toks = [t.strip().upper() for t in sc["narration"].split() if t.strip()]
            weights = [max(2, len(t) + (5 if t.endswith((".", "!", "?")) else (2 if t.endswith(",") else 0))) for t in toks]
            total_w = sum(weights) or 1
            timed, tc = [], cursor + 0.04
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
                parts = [f"{YELLOW}{ass_escape(g['w'])}{WHITE}" if j == wi else ass_escape(g["w"]) for j, g in enumerate(grp)]
                plain_len = sum(len(x["w"]) + 1 for x in grp)
                # Auto-shrink or wrap long medical terms so subtitles NEVER clip!
                max_word_len = max((len(x["w"]) for x in grp), default=5)
                fs_tag = "{\\fs30}" if max_word_len >= 18 else ("{\\fs35}" if max_word_len >= 14 else "")
                if plain_len > 20 and len(parts) == 3:
                    phrase = f"{fs_tag}{parts[0]} {parts[1]}\\N{parts[2]}"
                else:
                    phrase = f"{fs_tag}{' '.join(parts)}"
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
                    frame = render_scene_frame(sc, hero, prodi_meta, t_local, exact_dur, video_title, is_first=(idx == 0))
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
                    proc.stdin.close()
                except Exception:
                    pass
            ret = proc.wait()

        if ret != 0 or not clip_path.exists() or clip_path.stat().st_size < 1000:
            err_txt = err_log.read_text(encoding="utf-8", errors="ignore").strip()[-600:]
            raise RuntimeError(f"FFmpeg gagal merender adegan {idx + 1} (exit {ret}): {err_txt}")
        clip_paths.append(clip_path)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{c.resolve()}'" for c in clip_paths), encoding="utf-8")
    merged_mp4 = work_dir / "merged.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "warning", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(merged_mp4)], check=True)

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
# 7. PROMPT SUTRADARA STORYBOARD DINAMIS ("SEMESTA RAKA" — ANTI MONOTON!)
# ==============================================================================

def build_prompt(prodi_id: str, recent_titles: list, chosen_format: dict):
    meta = PRODI_META[prodi_id]
    titles_txt = "\n".join(f"- {t}" for t in recent_titles[:40]) or "- (Belum ada)"
    seq_txt = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(chosen_format["sequence_hint"]))
    loc_choices = " | ".join(meta["preferred_locations"])

    return f"""Kamu adalah sutradara serial animasi sains 2D TikTok **"Semesta Raka"** khusus program studi **{meta['label']}** ({meta['audience']}).

ATURAN PRODI KETAT (WAJIB 100%):
- Ruang lingkup WAJIB untuk {meta['label']}: {meta['allowed_scope']}
- LARANGAN KERAS: {meta['forbidden_scope']}
- TOPIK YANG SUDAH ADA DI SEMUA PRODI (DILARANG mengulang topik/senyawa yang sama walaupun beda prodi!):
{titles_txt}

FORMAT EPISODE KALI INI: **{chosen_format['name']}** (`{chosen_format['id']}`)
- Arahan Pembuka: {chosen_format['opening_guide']}
- Rencana 7 Adegan Episode Ini:
{seq_txt}

ATURAN KREATIVITAS & ANTI-MONOTON:
- Karakter manusia bernama **Raka** — buat ceritanya terasa hidup seperti episode baru ("Ketemu lagi sama Raka! Kali ini Raka lagi..."), dengan lokasi nyata yang cocok ({loc_choices}), kostum sesuai situasi, dan pose bervariasi!
- DILARANG menggunakan kata placeholder seperti "EQUATION", "BADGE", atau "TAHAP 1" di `badge_text`. Semua `badge_text` wajib istilah medis/ilmiah nyata berbahasa Indonesia yang tajam!
- Pilih `bg_style` BERBEDA-BEDA antar adegan (`sunburst`, `grid_lab`, `polka_comic`, `dark_blueprint`, `striped_comic`, `gradient_soft`) dan palet warna beragam agar video tidak terasa seperti template monoton!
- Untuk `chemical_blueprint`, WAJIB pilih `chem_layout` yang AKURAT secara kimiawi:
  * `linear_chain` untuk molekul rantai lurus/kecil (asam laktat, etanol, asam lemak, asetilkolin, H2S, asam tartarat)
  * `single_benzene` untuk 1 cincin aromatik (parasetamol, aspirin, dopamin, adrenalin, histamin, salisilat)
  * `purine_bicyclic` untuk cincin ganda 6+5 (kafein, teobromin, adenosin, serotonin, melatonin)
  * `polyphenol_multi` untuk polifenol multi-cincin (tanin, flavonoid, katekin, kurkumin)
  * `ionic_crystal` untuk mineral/kisi ion (hidroksiapatit, fluorapatit, kalsium-fosfat, elektrolit)
- Narasi bergaya bercerita asyik & pintar (9-15 kata per adegan, ZERO emoji, 100% akurat ilmiah).

Keluarkan HARUS berupa 1 objek JSON valid dengan skema berikut:
{{
  "topic": "Bidang singkat (maks 3 kata)",
  "title": "Judul hook singkat & unik (maks 34 karakter)",
  "accent": "{meta['accent']}",
  "hero": {{
    "name": "Nama tokoh mikroskopis utama (contoh: KAFEIN / FLUORIDA / TEOBROMIN / ION BESI)",
    "symbol": "Simbol pendek (maks 8 karakter, contoh: Ca2+ / F- / Fe2+ / ATP / C8H10N4O2)",
    "formula": "Rumus kimia singkat",
    "shape": "PILIH: ion | polyphenol | rbc | wbc | bacteria | virus | neuron | tooth | droplet | pill | heart | brain | cat | dog",
    "color": "#38BDF8"
  }},
  "scenes": [
    {{
      "scene_type": "PILIH: story_scene | split_compare | organ_zoom | timeline_stage | chemical_blueprint | pathway_journey | battle_arena | flowchart_steps | gauge_meter | big_stat_card",
      "palette": "PILIH: blue | teal | orange | purple | pink | green | red | amber | navy | mint | coral | indigo",
      "bg_style": "PILIH: sunburst | grid_lab | polka_comic | dark_blueprint | striped_comic | gradient_soft",
      "emotion": "PILIH: happy | smile | excited | shock | sweat | angry | sad | sleepy | dizzy",
      "narration": "1-2 kalimat pendek lisan Bahasa Indonesia yang mengalir asyik (9-15 kata saja!)",
      "badge_text": "Istilah/headline klinis nyata (maks 24 karakter, BUKAN placeholder!)",
      "sub_text": "Subteks opsional singkat (maks 28 karakter)",

      "location": "Khusus story_scene: cafe_table | home_living | bedroom_night | park_outdoor | hospital_er | dental_clinic | vet_clinic | bathroom_mirror | kitchen_dining | gym_jogging | lab_microscope",
      "raka_outfit": "Khusus story_scene: casual | doctor_coat | dentist_scrubs | vet_scrubs | sport | pajamas",
      "raka_pose": "Khusus story_scene: standing | pointing | thinking | running | waving | closeup",
      "companion": "Khusus story_scene (opsional): cat | dog | hero | ''",
      "companion_emotion": "shock | happy | sad | sleepy",
      "prop_icon": "cup | chocolate | tooth | pill | blood | cat | dog | clock | water",
      "show_zoom_hero": true,

      "left_title": "Khusus split_compare: judul panel atas (maks 18 karakter)",
      "right_title": "Khusus split_compare: judul panel bawah (maks 18 karakter)",
      "left_detail": "Khusus split_compare: keterangan singkat panel atas (maks 26 karakter)",
      "right_detail": "Khusus split_compare: keterangan singkat panel bawah (maks 26 karakter)",
      "top_is_bad": true,
      "icon_left": "warning | cup | chocolate | bacteria | tooth | clock | molecule",
      "icon_right": "check | water | shield | tooth | pill | lock | heart",

      "organ_type": "Khusus organ_zoom: heart | liver | brain | kidney | stomach | lung | tooth",

      "milestones": [
        {{"time": "MENIT 1", "text": "Deskripsi singkat maks 30 karakter", "icon": "cup"}},
        {{"time": "MENIT 20", "text": "Deskripsi singkat maks 30 karakter", "icon": "blood"}},
        {{"time": "MENIT 60", "text": "Deskripsi singkat maks 30 karakter", "icon": "brain"}}
      ],

      "chemical_name": "Khusus chemical_blueprint: nama senyawa nyata",
      "formula": "Khusus chemical_blueprint: rumus kimia akurat",
      "chem_layout": "Khusus chemical_blueprint: linear_chain | single_benzene | purine_bicyclic | polyphenol_multi | ionic_crystal",
      "molecule_color": "#F59E0B",
      "functional_groups": ["-OH", "-CH3", "=O", "-NH2"],
      "callouts": ["LABEL 1", "LABEL 2", "LABEL 3"],

      "pathway_type": "Khusus pathway_journey: blood_vessel | digestive_villi | tooth_enamel | nerve_synapse | alveoli_lung | kidney_tubule",

      "interaction_mode": "Khusus battle_arena: trap_bind | barrier_block | receptor_lock | separate_filter",
      "partner_shape": "polyphenol | ion | bacteria | virus | droplet | pill | tooth | rbc | brain",
      "partner_color": "#D97706",
      "partner_label": "NAMA ZAT B",
      "barrier_label": "NAMA RESEPTOR/PINTU",
      "left_behind": ["ZAT A", "ZAT B"],

      "steps": [
        {{"label": "TAHAP A", "icon": "cup"}},
        {{"label": "TAHAP B", "icon": "molecule"}},
        {{"label": "TAHAP C", "icon": "lock"}}
      ],

      "direction": "Khusus gauge_meter: up | down",
      "meter_label": "CONTOH: pH TURUN 4.5",
      "stat_number": "Khusus big_stat_card: 75%",
      "stat_label": "KETERANGAN SINGKAT ANGKA"
    }}
  ],
  "quiz": {{
    "question": "1 pertanyaan singkat menguji inti mekanisme ilmiah dari video ini",
    "options": ["Pilihan A", "Pilihan B", "Pilihan C"],
    "answerIndex": 1,
    "explanation": "Penjelasan 1 kalimat padat dan akurat mengapa pilihan tersebut benar"
  }}
}}

Hasilkan TEPAT 7 adegan yang dinamis, bervariasi lokasi & gayanya, akurat secara ilmiah, dan seru ditonton sampai habis!"""


async def produce_one_reel(db, repo, gh_token, release_id, keys, prodi_id, recent_titles, recent_formats, month_tag):
    meta = PRODI_META[prodi_id]
    # Rotate story format so back-to-back videos NEVER use the same format!
    avail_formats = [f for f in STORY_FORMATS if f["id"] not in recent_formats[:2]] or STORY_FORMATS
    chosen_format = random.choice(avail_formats)
    recent_formats.insert(0, chosen_format["id"])

    print(f"=== LENTIFORM DYNAMIC CINEMA ENGINE v5.1 | Prodi: {meta['label']} | Format: {chosen_format['id']} ===")
    print(f"[STEP 1/5] Menyusun storyboard dinamis '{chosen_format['name']}' via Bank API Gemini...")
    raw = call_gemini_bank(keys, build_prompt(prodi_id, recent_titles, chosen_format))

    scenes_raw = raw.get("scenes") or []
    if len(scenes_raw) < 4:
        raise RuntimeError("Gemini menghasilkan kurang dari 4 adegan storyboard.")
    scenes_raw = scenes_raw[:7]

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
            print(f"[STEP 2/5] Adegan {idx + 1}/{len(scenes_raw)} ({sc.get('scene_type')} | loc={sc.get('location', '-')} | bg={sc.get('bg_style', '-')}): Sintesis suara ({gemini_voice})...")
            aud_path = work_dir / f"scene_{idx}.mp3"
            tts_provider, words = await synth_scene_voice(keys, narration, gemini_voice, edge_voices, aud_path)
            used_voice_label = tts_provider
            dur = probe_duration(aud_path) + 0.18
            print(f"   -> Adegan {idx + 1} audio siap: {tts_provider}, durasi={dur:.1f} dtk")
            sc_copy = dict(sc)
            sc_copy["narration"] = narration
            sc_copy["audio_path"] = aud_path
            sc_copy["words"] = words
            sc_copy["duration"] = dur
            scenes_timing.append(sc_copy)

        if len(scenes_timing) < 4:
            raise RuntimeError("Adegan valid setelah sintesis suara kurang dari 4.")

        print("[STEP 3/5] Merender animasi vektor 2D dinamis 30 FPS + subtitle karaoke via Pillow & FFmpeg...")
        out_mp4 = work_dir / f"{reel_id}.mp4"
        poster_jpg = work_dir / f"{reel_id}_poster.jpg"
        render_vector_mp4(scenes_timing, hero, meta, work_dir, out_mp4, video_title, poster_jpg)
        total_dur = round(sum(s["duration"] for s in scenes_timing), 1)
        mp4_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"   -> Selesai render v5.1: {mp4_mb:.2f} MB ({total_dur} detik, {FPS} FPS)")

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
            "seriesStyle": "lentiform-dynamic-v51",
            "storyFormat": chosen_format["id"],
            "monthTag": month_tag,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }

        print("[STEP 5/5] Menyimpan metadata & Mini-Quiz ke Cloud Firestore (`lentiform_reels`)...")
        db.collection("lentiform_reels").document(reel_id).set(doc)
        recent_titles.insert(0, doc["title"])
        print(f"[SUKSES v5.1] [{doc['prodi']} | {chosen_format['id']}] {doc['title']} -> {video_url}")


async def main():
    keys = parse_api_keys()
    db = init_firestore()

    repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
    gh_token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if not repo or not gh_token:
        raise RuntimeError("GITHUB_REPOSITORY / GITHUB_TOKEN tidak tersedia. Jalankan skrip ini melalui GitHub Actions.")

    current_ym, month_tag = current_wib_month_info()
    max_monthly = int(os.environ.get("MAX_MONTHLY_VIDEOS") or os.environ.get("MAX_TOTAL_VIDEOS") or "300")
    auto_reset = str(os.environ.get("MONTHLY_AUTO_RESET", "true")).lower() != "false"

    all_docs = list(db.collection("lentiform_reels").order_by("createdAt", direction=firestore.Query.DESCENDING).limit(max_monthly + 50).stream())
    current_month_docs = []
    has_old_month_docs = False
    for d in all_docs:
        data = d.to_dict() or {}
        d_mtag = str(data.get("monthTag") or "").strip()
        d_ym = str(data.get("createdAt") or "")[:7]
        if d_mtag == month_tag or (not d_mtag and d_ym == current_ym):
            current_month_docs.append(data)
        else:
            has_old_month_docs = True

    remaining_quota = max_monthly - len(current_month_docs)
    if remaining_quota <= 0:
        print(f"[STOP AMAN] Kuota bulan {current_ym} sudah penuh ({len(current_month_docs)}/{max_monthly} video). Akan otomatis reset di bulan berikutnya.")
        return

    recent_titles = [d.get("title") for d in current_month_docs[:80] if d.get("title")]
    recent_formats = [d.get("storyFormat") for d in current_month_docs[:10] if d.get("storyFormat")]

    rel = ensure_github_release(repo, gh_token, month_tag)
    release_id = int(rel["id"])

    requested_count = max(1, min(10, int(os.environ.get("REELS_COUNT") or "2")))
    count = min(requested_count, remaining_quota)
    forced = (os.environ.get("FORCE_PRODI") or "").strip().lower()

    if forced in PRODI_META:
        batch_plan = [forced] * count
    elif count == 10:
        # 10 video sekaligus: 6 Kedokteran + 2 Kedokteran Gigi + 2 Kedokteran Hewan (rasio 3:1:1)
        batch_plan = [
            "kedokteran", "kedokteran-gigi", "kedokteran", "kedokteran-hewan", "kedokteran",
            "kedokteran", "kedokteran-gigi", "kedokteran", "kedokteran-hewan", "kedokteran",
        ]
    elif count == 5:
        batch_plan = ["kedokteran", "kedokteran", "kedokteran", "kedokteran-gigi", "kedokteran-hewan"]
    elif count in (1, 2):
        # Slot terjadwal 5x/hari x 2 video = 10 video/hari (6 Kedokteran + 2 Gigi + 2 Hewan)
        slot_prodi = pick_prodi()
        batch_plan = [slot_prodi] * count
    else:
        cycle = [
            "kedokteran", "kedokteran-gigi", "kedokteran-hewan", "kedokteran", "kedokteran",
            "kedokteran", "kedokteran-gigi", "kedokteran-hewan", "kedokteran", "kedokteran",
        ]
        batch_plan = cycle[:count]

    produced_ok = 0
    for idx, pid in enumerate(batch_plan):
        print(f"\n=== Memproduksi Video {idx + 1}/{len(batch_plan)} ({PRODI_META[pid]['label']}) | Kuota {current_ym}: {len(current_month_docs) + produced_ok + 1}/{max_monthly} ===")
        await produce_one_reel(db, repo, gh_token, release_id, keys, pid, recent_titles, recent_formats, month_tag)
        produced_ok += 1

    # Jalankan reset bulanan otomatis setelah minimal 1 video bulan baru sukses tayang
    if auto_reset and produced_ok > 0 and (has_old_month_docs or len(current_month_docs) == 0):
        cleanup_previous_months(db, repo, gh_token, current_ym, month_tag)


if __name__ == "__main__":
    asyncio.run(main())
