#!/usr/bin/env python3
"""
Lentiform Auto Reels Producer — GitHub Releases Edition v2.5 (Unified Pixar Series Pack)
- Unified Pixar-style 3D animated film aesthetic across all 3 prodi (warm, cohesive, non-"AI slop", zero gibberish screens)
- Clean Opening Hook Title Card (0.0s - 3.8s, fade in/out) with "TAHUKAH KAMU?" / curiosity hook
- Single clean bottom subtitle ONLY (upper/middle kicker subtitle completely removed!)
- Rotates Gemini API keys from GEMINI_API_KEYS secret + auto-discovers active models
- Generates Pixar-style 3D visuals via Cloudflare Workers AI (FLUX.1-schnell / SDXL-Lightning) + Pollinations fallback
- Synthesizes natural Indonesian voice via Gemini Studio TTS -> Edge TTS -> Google TTS fallback
- Uploads MP4 + poster JPG to GitHub Releases & saves metadata + Mini-Quiz to Firestore `lentiform_reels`
"""

import asyncio
import base64
import io
import json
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
from PIL import Image, ImageDraw, ImageFilter

# Unified Lentiform Visual Style Bible (same cinematic Pixar 3D movie look for every video!)
UNIFIED_PIXAR_STYLE = (
    "3D animated feature film still in the style of Pixar Animation Studios (Inside Out and Big Hero 6), "
    "charming stylized shapes, soft matte subsurface scattering textures, expressive warm volumetric daylight, "
    "cinematic shallow depth of field, clean cohesive color grading, soft cozy atmosphere, "
    "STRICTLY NO digital screens, NO monitors, NO gauges, NO clocks, NO charts, NO neon black void, "
    "STRICTLY NO text, NO numbers, NO letters, NO watermark"
)

PRODI_META = {
    "kedokteran": {
        "label": "Kedokteran",
        "audience": "mahasiswa Kedokteran (preklinik dan klinik)",
        "accent": "#38BDF8",
        "gemini_voices": ["Kore", "Puck", "Aoede", "Charon", "Zephyr"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "world_palette": "warm sunlit hospital clinic and soft pastel sky-blue and warm coral Pixar miniature body world",
        "style_hint": f"{UNIFIED_PIXAR_STYLE}, palette: warm sunlit cream, soft sky blue, and gentle coral tones"
    },
    "kedokteran-gigi": {
        "label": "Kedokteran Gigi",
        "audience": "mahasiswa Kedokteran Gigi",
        "accent": "#2DD4BF",
        "gemini_voices": ["Aoede", "Kore", "Zephyr", "Puck"],
        "edge_voices": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
        "world_palette": "bright sunlit modern dental studio and clean glossy pastel mint-teal and pearl-white Pixar miniature oral world",
        "style_hint": f"{UNIFIED_PIXAR_STYLE}, palette: fresh pastel mint teal, pearl white, and warm sunlit cream tones"
    },
    "kedokteran-hewan": {
        "label": "Kedokteran Hewan",
        "audience": "mahasiswa Kedokteran Hewan",
        "accent": "#34D399",
        "gemini_voices": ["Puck", "Charon", "Kore", "Aoede"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "world_palette": "cozy sunlit Pixar veterinary clinic with adorable expressive stylized animals and warm emerald-sage nature tones",
        "style_hint": f"{UNIFIED_PIXAR_STYLE}, palette: cozy sunlit wood, soft sage emerald green, and warm golden daylight tones"
    }
}

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-4-hydrogen",
    "gemini-3.1-flash-lite",
    "gemini-helium",
    "gemini-2.5-flash-lite"
]

GEMINI_TTS_MODELS = [
    "gemini-3.8-flash-lite-tts",
    "gemini-3.8-flash-tts",
    "gemini-2.5-flash-preview-tts"
]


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
    # 5 slots/day in WIB (UTC+7):
    # 07:00 WIB (00 UTC) -> kedokteran (1)
    # 10:00 WIB (03 UTC) -> kedokteran-gigi (1)
    # 13:00 WIB (06 UTC) -> kedokteran (2)
    # 16:00 WIB (09 UTC) -> kedokteran-hewan (1)
    # 19:00 WIB (12 UTC) -> kedokteran (3)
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
        "User-Agent": "LentiformReelsBot/2.5",
        "X-GitHub-Api-Version": "2022-11-28"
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
        "prerelease": False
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
    req.add_header("User-Agent", "LentiformReelsBot/2.5")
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
                    "temperature": 0.72,
                    "responseMimeType": "application/json"
                }
            }
            try:
                status, data = http_json(url, payload, timeout=75)
                if status != 200:
                    errors_seen.append(f"Key#{key_num} {model}: HTTP {status}")
                    continue
                result = extract_json_text(data)
                print(f"   -> Skrip berhasil dibuat memakai Key#{key_num} ({model})")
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


def is_valid_image_bytes(raw: bytes) -> bool:
    if not raw or len(raw) < 6000:
        return False
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.verify()
        return True
    except Exception:
        return False


def generate_via_cloudflare_ai(prompt_en: str, out_path: Path, is_opening: bool = False):
    cf_account = (os.environ.get("CF_ACCOUNT_ID") or os.environ.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
    cf_ai_token = (os.environ.get("CF_AI_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or "").strip()
    if not cf_account or not cf_ai_token:
        return None

    attempts = [
        ("@cf/black-forest-labs/flux-1-schnell", {"prompt": prompt_en[:1800], "steps": 6}, "cloudflare-flux-schnell"),
        ("@cf/black-forest-labs/flux-1-schnell", {"prompt": prompt_en[:1800], "num_steps": 6}, "cloudflare-flux-schnell"),
        ("@cf/bytedance/stable-diffusion-xl-lightning", {"prompt": prompt_en[:1800], "num_steps": 4, "width": 768, "height": 1280}, "cloudflare-sdxl-lightning"),
        ("@cf/lykon/dreamshaper-8-lcm", {"prompt": prompt_en[:1800], "num_steps": 6, "width": 768, "height": 1280}, "cloudflare-dreamshaper"),
    ]

    for model_id, payload, label in attempts:
        url = f"https://api.cloudflare.com/client/v4/accounts/{cf_account}/ai/run/{model_id}"
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
            req.add_header("Authorization", f"Bearer {cf_ai_token}")
            req.add_header("Content-Type", "application/json")
            req.add_header("User-Agent", "LentiformReelsBot/2.5")
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read()
                ctype = (resp.headers.get("Content-Type") or "").lower()
                img_bytes = None
                if "application/json" in ctype or raw[:1] == b"{":
                    obj = json.loads(raw.decode("utf-8", errors="ignore"))
                    b64 = (obj.get("result") or {}).get("image")
                    if b64:
                        img_bytes = base64.b64decode(b64)
                else:
                    img_bytes = raw

                if img_bytes and is_valid_image_bytes(img_bytes):
                    out_path.write_bytes(img_bytes)
                    normalize_vertical_image(out_path, is_opening=is_opening)
                    return label
        except urllib.error.HTTPError as err:
            body = ""
            try:
                body = err.read().decode("utf-8", errors="ignore")[:180].replace("\n", " ")
            except Exception:
                pass
            print(f"[WARN] Cloudflare Workers AI ({label}) gagal HTTP {err.code}: {body}")
        except Exception as exc:
            print(f"[WARN] Cloudflare Workers AI ({label}) gagal: {exc}")

    return None


def generate_scene_image(prompt_en, out_path: Path, accent="#38BDF8", is_opening: bool = False):
    # 1. Primary: Cloudflare Workers AI
    cf_provider = generate_via_cloudflare_ai(prompt_en, out_path, is_opening=is_opening)
    if cf_provider:
        return cf_provider

    # 2. Backup: Pollinations.ai Classic
    clean_prompt = re.sub(r"%", " percent ", str(prompt_en or ""))
    clean_prompt = re.sub(r"[^a-zA-Z0-9,\.\-\s]", " ", clean_prompt)
    clean_prompt = re.sub(r"\s+", " ", clean_prompt).strip()[:320]
    seed = random.randint(1000, 999999)
    encoded = urllib.parse.quote(clean_prompt, safe="")

    poll_urls = [
        f"https://image.pollinations.ai/prompt/{encoded}?width=576&height=1024&nologo=true&seed={seed}",
        f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=768&nologo=true&seed={seed + 1}",
    ]

    for attempt, poll_url in enumerate(poll_urls):
        try:
            req = urllib.request.Request(
                poll_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"
                }
            )
            with urllib.request.urlopen(req, timeout=85) as resp:
                raw = resp.read()
                if is_valid_image_bytes(raw):
                    out_path.write_bytes(raw)
                    normalize_vertical_image(out_path, is_opening=is_opening)
                    time.sleep(5)
                    return "pollinations-classic"
                print(f"[WARN] Pollinations attempt {attempt + 1} bukan gambar valid ({len(raw)} bytes)")
        except urllib.error.HTTPError as err:
            print(f"[WARN] Pollinations attempt {attempt + 1} gagal: HTTP {err.code}")
            time.sleep(15 if err.code == 429 else 4)
        except Exception as exc:
            print(f"[WARN] Pollinations attempt {attempt + 1} gagal: {exc}")
            time.sleep(4)

    # 3. Last-resort fallback
    print("[WARN] Semua generator gambar gagal. Memakai backdrop studio.")
    make_fallback_backdrop(out_path, accent)
    return "studio-fallback"


def normalize_vertical_image(path: Path, is_opening: bool = False):
    img = Image.open(path).convert("RGB")
    target_w, target_h = 720, 1280
    src_ratio = img.width / img.height
    dst_ratio = target_w / target_h
    if src_ratio > dst_ratio:
        new_w = int(img.height * dst_ratio)
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    else:
        new_h = int(img.width / dst_ratio)
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))
    img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)

    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Bottom gradient ONLY for clean readability of the single bottom subtitle (keeps middle bright & Pixar-colorful)
    bottom_start = int(target_h * 0.62)
    for y in range(bottom_start, target_h):
        ratio = (y - bottom_start) / (target_h - bottom_start)
        alpha = int(min(185, ratio * ratio * 190))
        draw.line([(0, y), (target_w, y)], fill=(8, 14, 28, alpha))

    # Top gradient: slightly deeper on Scene 1 so the Opening Hook Title pops sharply, very gentle on scenes 2-4
    top_end = int(target_h * (0.36 if is_opening else 0.14))
    max_top_alpha = 185 if is_opening else 95
    for y in range(0, top_end):
        ratio = 1.0 - (y / top_end)
        alpha = int(min(max_top_alpha, (ratio ** 1.6) * max_top_alpha))
        draw.line([(0, y), (target_w, y)], fill=(8, 14, 28, alpha))

    combined = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    combined.save(path, format="JPEG", quality=92)


def make_fallback_backdrop(path: Path, accent="#38BDF8"):
    img = Image.new("RGB", (720, 1280), (14, 28, 56))
    draw = ImageDraw.Draw(img)
    draw.ellipse((60, 260, 660, 860), fill=(32, 72, 124))
    img = img.filter(ImageFilter.GaussianBlur(65))
    img.save(path, format="JPEG", quality=90)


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
        str(mp3_path)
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
                {"voice": voice_name}
            ]
            for vcfg in voice_configs:
                payload = {
                    "contents": [{"role": "user", "parts": [{"text": text}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": vcfg
                        }
                    }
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
                communicate = edge_tts.Communicate(text=text, voice=v, rate="+5%")
                word_events = []
                with open(mp3_path, "wb") as audio_file:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            audio_file.write(chunk["data"])
                        elif chunk["type"] == "WordBoundary":
                            word_events.append({
                                "offset": chunk["offset"] / 10_000_000.0,
                                "duration": chunk["duration"] / 10_000_000.0,
                                "text": chunk["text"]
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
            str(mp3_path)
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
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(2.2, float(out))


def ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def wrap_ass_text(text: str, max_chars: int = 22) -> str:
    wrapped = textwrap.wrap(str(text or "").strip(), width=max_chars, break_long_words=False)
    if not wrapped:
        return ""
    return "\\N".join(ass_escape(line) for line in wrapped)


def build_ass_subtitles(scenes_timing, ass_path: Path, accent_hex="#38BDF8", hook_badge="", hook_title="", prodi_label=""):
    hx = accent_hex.lstrip("#")
    if len(hx) != 6:
        hx = "38BDF8"
    ass_accent = f"&H00{hx[4:6]}{hx[2:4]}{hx[0:2]}"

    # Clean unified typography:
    # - HookBadge + HookTitle: appears ONLY at the opening (0.15s - ~3.8s) at top-center with smooth fade!
    # - Caption: ONLY ONE subtitle track at the bottom-center (middle kicker subtitle REMOVED!)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookBadge,DejaVu Sans,23,{ass_accent},&H00FFFFFF,&H00091224,&H88091224,1,0,0,0,100,100,2,0,1,3,0,8,56,56,120,1
Style: HookTitle,DejaVu Sans,37,&H00FFFFFF,&H00FFFFFF,&H00081020,&H99081020,1,0,0,0,100,100,0,0,1,4,2,8,56,56,162,1
Style: Caption,DejaVu Sans,36,&H00FFFFFF,&H00FFFFFF,&H00081020,&H99081020,1,0,0,0,100,100,0,0,1,4,2,2,58,58,215,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # 1. Opening Hook Title Overlay (shows ONLY during the opening hook ~3.8s, fades cleanly away)
    first_dur = scenes_timing[0]["duration"] if scenes_timing else 4.0
    intro_end = min(4.2, max(2.8, first_dur - 0.35))
    badge_txt = (hook_badge or "TAHUKAH KAMU?").strip().upper()
    if prodi_label:
        badge_line = f"{badge_txt}  •  {prodi_label.upper()}"
    else:
        badge_line = badge_txt

    if hook_title:
        lines.append(
            f"Dialogue: 2,{ass_time(0.10)},{ass_time(intro_end)},HookBadge,,0,0,0,,{{\\fad(220,450)}}{ass_escape(badge_line)}"
        )
        lines.append(
            f"Dialogue: 2,{ass_time(0.18)},{ass_time(intro_end)},HookTitle,,0,0,0,,{{\\fad(260,450)}}{wrap_ass_text(hook_title, 22)}"
        )

    # 2. Single Clean Bottom Subtitle Track (NO second upper subtitle!)
    cursor = 0.0
    for sc in scenes_timing:
        dur = sc["duration"]
        speech_dur = max(1.5, dur - 0.30)
        words = sc.get("words") or []
        if words:
            chunk_size = 4
            for i in range(0, len(words), chunk_size):
                grp = words[i:i + chunk_size]
                t_start = cursor + grp[0]["offset"]
                t_end = cursor + grp[-1]["offset"] + max(0.35, grp[-1]["duration"])
                if i + chunk_size < len(words):
                    next_start = cursor + words[i + chunk_size]["offset"]
                    t_end = min(cursor + dur, max(t_end, next_start))
                else:
                    t_end = min(cursor + dur, max(t_end, cursor + dur - 0.06))
                txt = " ".join(w["text"] for w in grp).strip()
                if txt:
                    lines.append(
                        f"Dialogue: 1,{ass_time(t_start)},{ass_time(t_end)},Caption,,0,0,0,,{wrap_ass_text(txt, 22)}"
                    )
        else:
            all_words = sc["narration"].split()
            chunk_size = 4
            chunks = [" ".join(all_words[i:i + chunk_size]) for i in range(0, len(all_words), chunk_size)]
            weights = [max(4, len(c) + (6 if c.endswith((".", "!", "?")) else (3 if c.endswith(",") else 0))) for c in chunks]
            total_w = sum(weights) or 1
            t_cur = cursor + 0.06
            for txt, w in zip(chunks, weights):
                seg_dur = speech_dur * (w / total_w)
                t_next = min(cursor + dur - 0.04, t_cur + seg_dur)
                lines.append(
                    f"Dialogue: 1,{ass_time(t_cur)},{ass_time(t_next)},Caption,,0,0,0,,{wrap_ass_text(txt, 22)}"
                )
                t_cur = t_next
        cursor += dur

    ass_path.write_text("\n".join(lines), encoding="utf-8")


def render_mp4(scenes_timing, work_dir: Path, out_mp4: Path, accent_hex="#38BDF8", hook_badge="", hook_title="", prodi_label=""):
    fps = 30
    clip_paths = []

    for idx, sc in enumerate(scenes_timing):
        dur = sc["duration"]
        frames = max(30, int(round(dur * fps)))
        clip = work_dir / f"clip_{idx}.mp4"
        mode = idx % 4
        if mode == 0:
            zp = "z='min(zoom+0.00075,1.14)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        elif mode == 1:
            zp = f"z='1.10':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)'"
        elif mode == 2:
            zp = "z='max(1.14-0.00075*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        else:
            zp = f"z='1.10':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{frames})'"

        vf = (
            f"scale=1440:2560:flags=lanczos,"
            f"zoompan={zp}:d={frames}:s=720x1280:fps={fps},"
            f"format=yuv420p"
        )
        cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-loop", "1", "-i", str(sc["image_path"]),
            "-i", str(sc["audio_path"]),
            "-vf", vf,
            "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(clip)
        ]
        subprocess.run(cmd, check=True)
        clip_paths.append(clip)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{c.resolve()}'" for c in clip_paths),
        encoding="utf-8"
    )
    merged_mp4 = work_dir / "merged.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(merged_mp4)
    ], check=True)

    ass_path = work_dir / "subs.ass"
    build_ass_subtitles(
        scenes_timing,
        ass_path,
        accent_hex=accent_hex,
        hook_badge=hook_badge,
        hook_title=hook_title,
        prodi_label=prodi_label
    )
    esc_ass = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "warning",
        "-i", str(merged_mp4),
        "-vf", f"ass='{esc_ass}'",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
        "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        str(out_mp4)
    ], check=True)


def build_prompt(prodi_id: str, recent_titles: list):
    meta = PRODI_META[prodi_id]
    titles_txt = "\n".join(f"- {t}" for t in recent_titles[:30]) or "- (Belum ada)"
    return f"""Kamu adalah sutradara dan penulis skrip seri video edukasi pendek bergaya film animasi Pixar (Reels 30-35 detik) untuk {meta['audience']} di Indonesia.
Buat 1 konsep video yang SUPER MENARIK, hangat, mengalir seperti pencerita manusia yang asyik (bukan kaku seperti buku teks), 100% akurat secara ilmiah, tanpa singkatan prodi yang tidak perlu, dan ZERO emoji.

Judul yang SUDAH ADA (WAJIB buat topik baru yang benar-benar berbeda):
{titles_txt}

Keluarkan HARUS berupa 1 objek JSON valid persis dengan skema berikut:
{{
  "topic": "Nama bidang/departemen singkat (maks 4 kata)",
  "hook_badge": "Label pembuka singkat (pilih salah satu: TAHUKAH KAMU? / KOK BISA? / FAKTA KLINIS)",
  "title": "Judul pertanyaan hook singkat yang langsung memancing rasa penasaran (maks 62 karakter, contoh: Kenapa Tensi Stroke Tidak Langsung Diturunkan?)",
  "accent": "{meta['accent']}",
  "scenes": [
    {{
      "narration": "1-2 kalimat narasi Bahasa Indonesia yang natural dan enak diucapkan lisan (16-24 kata)",
      "image_prompt": "Detailed ENGLISH visual prompt describing ONE charming, coherent Pixar 3D movie scene (NO screens, NO monitors, NO text, NO numbers, NO dark neon void). World: {meta['world_palette']}. Style: {meta['style_hint']}. Clear centered storytelling subject, warm natural lighting."
    }}
  ],
  "quiz": {{
    "question": "1 pertanyaan singkat menguji inti pemahaman dari video ini",
    "options": ["Pilihan A", "Pilihan B", "Pilihan C"],
    "answerIndex": 1,
    "explanation": "Penjelasan 1 kalimat padat dan akurat mengapa pilihan tersebut benar"
  }}
}}

ATURAN KETAT (SERAGAM SATU PAKET LENTIFORM):
- Buat tepat 4 objek di dalam "scenes":
  1) Adegan 1 (HOOK PEMBUKA): Narasi WAJIB diawali kalimat pancingan penasaran seperti "Tahukah kamu, kenapa...?" atau "Pernah bingung enggak, kenapa...?" (JANGAN langsung lompat ke penjelasan klinis tanpa pembuka!). Visualnya WAJIB berupa karakter bergaya film Pixar (misalnya dokter muda ramah, mahasiswa, pasien, dokter gigi, atau dokter hewan bersama hewan lucu) di ruangan terang hangat — DILARANG menggambar layar monitor, alat berangka, atau grafik!
  2) Adegan 2 (MASUK KE DALAM TUBUH): Visual bergaya dunia miniatur Pixar (seperti film Inside Out) yang hangat, berwarna lembut, dan lucu-edukatif untuk menggambarkan proses biologisnya — BUKAN organ neon menyeramkan di latar hitam pekat!
  3) Adegan 3 (MEKANISME KUNCI): Analogi visual Pixar 3D yang mudah dipahami (misalnya sel sebagai karakter/elemen lembut berkilau hangat, aliran darah seperti sungai cahaya lembut, gigi berkilau bersih, dsb.).
  4) Adegan 4 (KESIMPULAN KLINIS): Adegan Pixar hangat penutup yang merangkum hikmah klinisnya.
- SEMUA `image_prompt` HARUS dalam Bahasa Inggris, memiliki gaya visual Pixar yang seragam dan konsisten dari adegan 1 sampai 4, dan DILARANG KERAS menyebut monitor, angka, grafik, layar, tulisan, atau latar hitam neon.
- Pastikan fakta medis/kedokteran gigi/kedokteran hewan 100% sahih."""


async def produce_one_reel(db, repo, gh_token, release_id, keys, prodi_id, recent_titles):
    meta = PRODI_META[prodi_id]
    print(f"[STEP 1/5] Membuat skrip & prompt visual Pixar seragam via Bank API Gemini ({meta['label']})...")
    raw = call_gemini_bank(keys, build_prompt(prodi_id, recent_titles))

    scenes_raw = raw.get("scenes") or []
    if len(scenes_raw) < 3:
        raise RuntimeError("Gemini menghasilkan kurang dari 3 adegan.")
    scenes_raw = scenes_raw[:4]

    accent = raw.get("accent") if re.match(r"^#[0-9A-Fa-f]{6}$", str(raw.get("accent") or "")) else meta["accent"]
    hook_badge = str(raw.get("hook_badge") or "TAHUKAH KAMU?").strip()[:26]
    hook_title = str(raw.get("title") or "").strip()[:76]
    gemini_voice = random.choice(meta["gemini_voices"])
    edge_voices = meta["edge_voices"]
    reel_id = f"reel_{prodi_id.replace('-', '_')}_{int(time.time())}"
    used_voice_label = f"gemini-tts:{gemini_voice}"

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        scenes_timing = []

        for idx, sc in enumerate(scenes_raw):
            narration = str(sc.get("narration") or "").strip()
            img_prompt = str(sc.get("image_prompt") or "").strip()
            if not narration:
                continue

            # Enforce unified Pixar style lock on every scene so every reel looks like one cohesive series
            enforced_prompt = f"{img_prompt}. {meta['style_hint']}"

            print(f"[STEP 2/5] Adegan {idx + 1}/{len(scenes_raw)}: Render visual Pixar 3D + suara natural ({gemini_voice})...")
            img_path = work_dir / f"scene_{idx}.jpg"
            aud_path = work_dir / f"scene_{idx}.mp3"

            img_provider = generate_scene_image(enforced_prompt, img_path, accent, is_opening=(idx == 0))
            tts_provider, words = await synth_scene_voice(keys, narration, gemini_voice, edge_voices, aud_path)
            used_voice_label = tts_provider
            dur = probe_duration(aud_path) + 0.30
            print(f"   -> Adegan {idx + 1} selesai: gambar={img_provider}, suara={tts_provider}, durasi={dur:.1f} dtk")

            scenes_timing.append({
                "narration": narration,
                "image_path": img_path,
                "audio_path": aud_path,
                "words": words,
                "duration": dur,
                "img_provider": img_provider
            })

        if len(scenes_timing) < 3:
            raise RuntimeError("Adegan valid setelah sintesis kurang dari 3.")

        if not hook_title:
            hook_title = scenes_timing[0]["narration"][:62]

        print("[STEP 3/5] Merender video MP4 9:16 + judul hook pembuka + 1 subtitle bawah bersih via FFmpeg...")
        out_mp4 = work_dir / f"{reel_id}.mp4"
        poster_jpg = work_dir / f"{reel_id}_poster.jpg"
        poster_jpg.write_bytes(scenes_timing[0]["image_path"].read_bytes())

        render_mp4(
            scenes_timing,
            work_dir,
            out_mp4,
            accent_hex=accent,
            hook_badge=hook_badge,
            hook_title=hook_title,
            prodi_label=meta["label"]
        )
        total_dur = round(sum(s["duration"] for s in scenes_timing), 1)
        mp4_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"   -> Selesai render: {mp4_mb:.2f} MB ({total_dur} detik)")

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
                "explanation": str(q_raw.get("explanation") or "").strip()[:240]
            }

        auto_pub = str(os.environ.get("AUTO_PUBLISH", "true")).lower() != "false"
        doc = {
            "id": reel_id,
            "prodiId": prodi_id,
            "prodi": meta["label"],
            "topic": str(raw.get("topic") or meta["label"]).strip()[:52],
            "hookBadge": hook_badge,
            "title": hook_title[:110],
            "accent": accent,
            "videoUrl": video_url,
            "posterUrl": poster_url,
            "durationSec": total_dur,
            "voice": used_voice_label,
            "narrationSummary": " ".join(s["narration"] for s in scenes_timing),
            "quiz": quiz,
            "status": "published" if auto_pub else "draft",
            "storage": "github-releases",
            "seriesStyle": "lentiform-pixar-v25",
            "createdAt": datetime.now(timezone.utc).isoformat()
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
