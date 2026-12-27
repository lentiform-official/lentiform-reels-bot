#!/usr/bin/env python3
"""
Lentiform Auto Reels Producer — GitHub Releases Edition v2.4 (100% Free, Zero Credit Card)
- Rotates Gemini API keys from GEMINI_API_KEYS secret (supports 10+ keys)
- Uses active 2026 free-tier Gemini models + automatic ListModels discovery fallback
- Generates realistic 3D cinematic medical visuals via:
    1) Cloudflare Workers AI (FLUX.1-schnell + SDXL-Lightning fallback) — FREE 10,000 Neurons/day (~170 images/day), NO credit card
    2) Pollinations.ai Classic fallback (WAF-safe prompt sanitization + valid image verification)
- Synthesizes ultra-natural human Indonesian voice via:
    1) Gemini 3.8 / 2.5 Studio TTS (using GEMINI_API_KEYS)
    2) Edge Neural TTS fallback
    3) Direct HTTP Google TTS safety net
- Renders crisp 720x1280 9:16 MP4 with smooth Ken Burns camera motion + clean auto-wrapped subtitles (never clipped!)
- Uploads MP4 + poster JPG directly to GitHub Releases using built-in GITHUB_TOKEN
- Saves metadata + Mini-Quiz to Firestore `lentiform_reels`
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

PRODI_META = {
    "kedokteran": {
        "label": "Kedokteran",
        "audience": "mahasiswa Kedokteran (preklinik dan klinik)",
        "accent": "#38BDF8",
        "gemini_voices": ["Kore", "Puck", "Aoede", "Charon", "Zephyr"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "style_hint": "cinematic 3D medical visualization, Pixar-meets-Kurzgesagt realistic lighting, dramatic volumetric rim light, clean anatomical accuracy, dark studio depth of field, ultra sharp render, NO text, NO letters, NO watermark"
    },
    "kedokteran-gigi": {
        "label": "Kedokteran Gigi",
        "audience": "mahasiswa Kedokteran Gigi",
        "accent": "#2DD4BF",
        "gemini_voices": ["Aoede", "Kore", "Zephyr", "Puck"],
        "edge_voices": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
        "style_hint": "cinematic 3D dental and oral biology visualization, translucent glossy enamel and clinical macro lighting, Pixar-level realistic 3D shading, dark navy studio background, ultra sharp render, NO text, NO letters, NO watermark"
    },
    "kedokteran-hewan": {
        "label": "Kedokteran Hewan",
        "audience": "mahasiswa Kedokteran Hewan",
        "accent": "#34D399",
        "gemini_voices": ["Puck", "Charon", "Kore", "Aoede"],
        "edge_voices": ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
        "style_hint": "cinematic 3D veterinary medicine and wildlife biology visualization, warm Pixar-level realistic animal and cellular 3D rendering, soft volumetric light, dark studio background, ultra sharp render, NO text, NO letters, NO watermark"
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
        "User-Agent": "LentiformReelsBot/2.4",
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
    req.add_header("User-Agent", "LentiformReelsBot/2.4")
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


def generate_via_cloudflare_ai(prompt_en: str, out_path: Path):
    cf_account = (os.environ.get("CF_ACCOUNT_ID") or os.environ.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
    cf_ai_token = (os.environ.get("CF_AI_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or "").strip()
    if not cf_account or not cf_ai_token:
        return None

    # Note: flux-1-schnell ONLY accepts `prompt` and `steps` (sending width/height causes 400 on CF Workers AI!)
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
            req.add_header("User-Agent", "LentiformReelsBot/2.4")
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
                    normalize_vertical_image(out_path)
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


def generate_scene_image(prompt_en, out_path: Path, accent="#38BDF8"):
    # 1. Primary: Cloudflare Workers AI (FREE 10,000 Neurons/day, NO credit card)
    cf_provider = generate_via_cloudflare_ai(prompt_en, out_path)
    if cf_provider:
        return cf_provider

    # 2. Backup: Pollinations.ai Classic (sanitize % and special chars to avoid Cloudflare WAF 403)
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
                    normalize_vertical_image(out_path)
                    time.sleep(5)
                    return "pollinations-classic"
                print(f"[WARN] Pollinations attempt {attempt + 1} bukan gambar valid ({len(raw)} bytes)")
        except urllib.error.HTTPError as err:
            print(f"[WARN] Pollinations attempt {attempt + 1} gagal: HTTP {err.code}")
            if err.code == 429:
                time.sleep(15)
            else:
                time.sleep(4)
        except Exception as exc:
            print(f"[WARN] Pollinations attempt {attempt + 1} gagal: {exc}")
            time.sleep(4)

    # 3. Last-resort fallback
    print("[WARN] Semua generator gambar gagal (isi secret CF_ACCOUNT_ID & CF_AI_API_TOKEN agar gambar 3D FLUX selalu muncul 100%!). Memakai backdrop studio.")
    make_fallback_backdrop(out_path, accent)
    return "studio-fallback"


def normalize_vertical_image(path: Path):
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
    for y in range(int(target_h * 0.56), target_h):
        ratio = (y - target_h * 0.56) / (target_h * 0.44)
        alpha = int(min(195, ratio * ratio * 205))
        draw.line([(0, y), (target_w, y)], fill=(4, 8, 20, alpha))
    for y in range(0, int(target_h * 0.16)):
        ratio = 1.0 - (y / (target_h * 0.16))
        alpha = int(min(130, ratio * ratio * 135))
        draw.line([(0, y), (target_w, y)], fill=(4, 8, 20, alpha))

    combined = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    combined.save(path, format="JPEG", quality=92)


def make_fallback_backdrop(path: Path, accent="#38BDF8"):
    img = Image.new("RGB", (720, 1280), (8, 16, 36))
    draw = ImageDraw.Draw(img)
    draw.ellipse((60, 260, 660, 860), fill=(20, 48, 92))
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


def build_ass_subtitles(scenes_timing, ass_path: Path, accent_hex="#38BDF8"):
    hx = accent_hex.lstrip("#")
    if len(hx) != 6:
        hx = "38BDF8"
    ass_accent = f"&H00{hx[4:6]}{hx[2:4]}{hx[0:2]}"

    # WrapStyle: 0 = smart balanced word-wrapping (NEVER clips left/right edges!)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kicker,DejaVu Sans,25,{ass_accent},&H00FFFFFF,&H00080D1C,&H80080D1C,1,0,0,0,100,100,2,0,1,3,0,2,56,56,390,1
Style: Caption,DejaVu Sans,35,&H00FFFFFF,&H00FFFFFF,&H00070C18,&H96070C18,1,0,0,0,100,100,0,0,1,4,2,2,60,60,235,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    cursor = 0.0
    for sc in scenes_timing:
        dur = sc["duration"]
        speech_dur = max(1.5, dur - 0.30)
        kicker = sc.get("highlight") or sc.get("kicker") or ""
        if kicker:
            lines.append(
                f"Dialogue: 0,{ass_time(cursor + 0.08)},{ass_time(cursor + dur - 0.08)},Kicker,,0,0,0,,{wrap_ass_text(kicker.upper(), 28)}"
            )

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


def render_mp4(scenes_timing, work_dir: Path, out_mp4: Path, accent_hex="#38BDF8"):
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
    build_ass_subtitles(scenes_timing, ass_path, accent_hex)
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
    return f"""Kamu adalah sutradara dan penulis skrip video edukasi pendek (Reels/TikTok 30-35 detik) untuk {meta['audience']} di Indonesia.
Buat 1 konsep video edukasi yang SUPER MENARIK, akurat secara ilmiah berbasis buku ajar kedokteran standar, gaya bahasa seperti narator edukasi manusia yang luwes (bukan kaku seperti buku teks), tanpa singkatan prodi yang tidak perlu, dan ZERO emoji.

Judul yang SUDAH ADA (WAJIB buat topik baru yang benar-benar berbeda):
{titles_txt}

Keluarkan HARUS berupa 1 objek JSON valid persis dengan skema berikut:
{{
  "topic": "Nama bidang/departemen singkat (maks 4 kata)",
  "title": "Judul hook penasaran berbentuk pertanyaan atau fakta klinis mengejutkan (maks 90 karakter)",
  "accent": "{meta['accent']}",
  "scenes": [
    {{
      "kicker": "LABEL PENDEK (2-3 kata)",
      "highlight": "Angka atau istilah kunci layar (maks 4 kata)",
      "narration": "1-2 kalimat narasi Bahasa Indonesia yang enak diucapkan lisan oleh narator (16-26 kata, jelas, natural)",
      "image_prompt": "Detailed ENGLISH visual prompt describing ONE concrete realistic 3D scene illustrating this narration. Style: {meta['style_hint']}. Centered focal subject, dramatic lighting, NO percent symbols, NO text."
    }}
  ],
  "quiz": {{
    "question": "1 pertanyaan singkat menguji inti pemahaman dari video ini",
    "options": ["Pilihan A", "Pilihan B", "Pilihan C"],
    "answerIndex": 1,
    "explanation": "Penjelasan 1 kalimat padat dan akurat mengapa pilihan tersebut benar"
  }}
}}

ATURAN KETAT:
- Buat tepat 4 objek di dalam "scenes" (Hook -> Mekanisme 1 -> Mekanisme 2 -> Dampak Klinis/Penutup).
- Pastikan `image_prompt` SELALU dalam Bahasa Inggris, sangat deskriptif, visual konkret (sel, organ, struktur gigi, anatomi/hewan, alat medis modern), dan SELALU melarang teks di dalam gambar.
- Pastikan fakta medis/kedokteran gigi/kedokteran hewan 100% sahih."""


async def produce_one_reel(db, repo, gh_token, release_id, keys, prodi_id, recent_titles):
    meta = PRODI_META[prodi_id]
    print(f"[STEP 1/5] Membuat skrip & prompt visual via Bank API Gemini ({meta['label']})...")
    raw = call_gemini_bank(keys, build_prompt(prodi_id, recent_titles))

    scenes_raw = raw.get("scenes") or []
    if len(scenes_raw) < 3:
        raise RuntimeError("Gemini menghasilkan kurang dari 3 adegan.")
    scenes_raw = scenes_raw[:4]

    accent = raw.get("accent") if re.match(r"^#[0-9A-Fa-f]{6}$", str(raw.get("accent") or "")) else meta["accent"]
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

            print(f"[STEP 2/5] Adegan {idx + 1}/{len(scenes_raw)}: Render gambar 3D + suara natural manusia ({gemini_voice})...")
            img_path = work_dir / f"scene_{idx}.jpg"
            aud_path = work_dir / f"scene_{idx}.mp3"

            img_provider = generate_scene_image(img_prompt, img_path, accent)
            tts_provider, words = await synth_scene_voice(keys, narration, gemini_voice, edge_voices, aud_path)
            used_voice_label = tts_provider
            dur = probe_duration(aud_path) + 0.30
            print(f"   -> Adegan {idx + 1} selesai: gambar={img_provider}, suara={tts_provider}, durasi={dur:.1f} dtk")

            scenes_timing.append({
                "kicker": str(sc.get("kicker") or raw.get("topic") or meta["label"]).strip()[:36],
                "highlight": str(sc.get("highlight") or "").strip()[:40],
                "narration": narration,
                "image_path": img_path,
                "audio_path": aud_path,
                "words": words,
                "duration": dur,
                "img_provider": img_provider
            })

        if len(scenes_timing) < 3:
            raise RuntimeError("Adegan valid setelah sintesis kurang dari 3.")

        print("[STEP 3/5] Merender video MP4 9:16 + gerakan kamera halus + subtitle dinamis via FFmpeg...")
        out_mp4 = work_dir / f"{reel_id}.mp4"
        poster_jpg = work_dir / f"{reel_id}_poster.jpg"
        poster_jpg.write_bytes(scenes_timing[0]["image_path"].read_bytes())

        render_mp4(scenes_timing, work_dir, out_mp4, accent)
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
            "title": str(raw.get("title") or scenes_timing[0]["narration"][:80]).strip()[:110],
            "accent": accent,
            "videoUrl": video_url,
            "posterUrl": poster_url,
            "durationSec": total_dur,
            "voice": used_voice_label,
            "narrationSummary": " ".join(s["narration"] for s in scenes_timing),
            "quiz": quiz,
            "status": "published" if auto_pub else "draft",
            "storage": "github-releases",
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
