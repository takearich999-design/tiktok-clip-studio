#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thai AI Drama Series Renderer (นายจ๋อง Style — Multi-Character Edge-TTS + FFmpeg)
=================================================================================
สร้างคลิปละครผี/เรื่องเล่า AI แยกเสียงพากย์หลายตัวละคร + ซับไตเติลแยกสี + เอฟเฟกต์ซูม/สั่น
รองรับทั้งแนวตั้ง 9:16 (TikTok / Shorts) และแนวนอน 16:9 (YouTube Full Movie)
และรวมหลายตอนเป็น Full Movie ได้ในคำสั่งเดียว

Usage:
  python render_drama_episode.py ep01_dorm900.json --ratio 9:16
  python render_drama_episode.py ep01_dorm900.json --ratio 16:9
  python render_drama_episode.py --merge-full-movie output/ep01_16x9.mp4 output/ep02_16x9.mp4 -o output/FULL_MOVIE.mp4
"""

import argparse
import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None


DEFAULT_VOICES = {
    "ตูน": {"voice": "th-TH-NiwatNeural", "rate": "+8%", "pitch": "+6Hz", "color": "#facc15"},
    "ลุงมั่น": {"voice": "th-TH-NiwatNeural", "rate": "-10%", "pitch": "-14Hz", "color": "#38bdf8"},
    "พี่แหวว": {"voice": "th-TH-PremwadeeNeural", "rate": "-14%", "pitch": "-10Hz", "color": "#fb7185"},
    "ผู้บรรยาย": {"voice": "th-TH-NiwatNeural", "rate": "-4%", "pitch": "-4Hz", "color": "#e2e8f0"},
}


def find_thai_font(size: int):
    """Find the best crisp Thai font available on Windows, macOS, or Linux."""
    candidates = [
        # Windows Thai system fonts
        r"C:\Windows\Fonts\leelawdb.ttf",
        r"C:\Windows\Fonts\leelawui.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        # macOS Thai fonts
        "/System/Library/Fonts/Thonburi.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        # Linux Thai fonts
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
        "/usr/share/fonts/truetype/tlwg/Garuda-Bold.ttf",
        "/usr/share/fonts/truetype/tlwg/Loma-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def hex_to_rgba(hex_str: str, alpha: int = 255):
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return (250, 204, 21, alpha)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def wrap_thai_lines(draw, text: str, font, max_width: int):
    """Wrap Thai/mixed text cleanly into lines fitting max_width."""
    lines = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        words = para.split(" ")
        cur = ""
        for word in words:
            candidate = f"{cur} {word}".strip() if cur else word
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if bbox[2] - bbox[0] <= max_width:
                cur = candidate
            else:
                if cur:
                    lines.append(cur)
                # If a single Thai chunk without spaces exceeds max_width, split by character
                if draw.textbbox((0, 0), word, font=font)[2] > max_width:
                    buf = ""
                    for ch in word:
                        if draw.textbbox((0, 0), buf + ch, font=font)[2] > max_width and buf:
                            lines.append(buf)
                            buf = ch
                        else:
                            buf += ch
                    cur = buf
                else:
                    cur = word
        if cur:
            lines.append(cur)
    return lines


def render_overlay_png(out_path: Path, width: int, height: int, badge: str, speaker: str, color_hex: str, text: str, subtext: str = ""):
    """Render a transparent PNG with Series Badge + Speaker-Colored Dialogue Box."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    is_wide = width > height
    scale = min(width, height) / 720.0

    # Top Series Badge
    if badge:
        b_font = find_thai_font(max(16, int(22 * scale)))
        bbox = draw.textbbox((0, 0), badge, font=b_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        bx = int(32 * scale)
        by = int((28 if is_wide else 120) * scale)
        pad_x, pad_y = int(18 * scale), int(10 * scale)
        draw.rounded_rectangle(
            [bx, by, bx + tw + pad_x * 2, by + th + pad_y * 2],
            radius=int(24 * scale),
            fill=(15, 23, 42, 200),
            outline=(255, 255, 255, 90),
            width=max(1, int(2 * scale)),
        )
        draw.text((bx + pad_x, by + pad_y - 2), badge, font=b_font, fill=(255, 255, 255, 255))

    # Dialogue Box
    font_main = find_thai_font(max(22, int((36 if is_wide else 40) * scale)))
    font_sub = find_thai_font(max(16, int(24 * scale)))
    font_speaker = find_thai_font(max(18, int(25 * scale)))

    max_text_w = int(width * (0.76 if is_wide else 0.80))
    lines = wrap_thai_lines(draw, text, font_main, max_text_w)
    line_h = int((50 if is_wide else 56) * scale)
    pad_x = int(28 * scale)
    pad_y = int(22 * scale)
    sub_h = int(38 * scale) if subtext else 0

    max_line_w = max([draw.textbbox((0, 0), ln, font=font_main)[2] for ln in lines] or [300])
    box_w = min(int(width * 0.88), max(int(380 * scale), max_line_w + pad_x * 2))
    box_h = len(lines) * line_h + sub_h + pad_y * 2

    cx = width // 2
    cy = int(height * (0.79 if is_wide else 0.70))
    x0, y0 = cx - box_w // 2, cy - box_h // 2
    x1, y1 = cx + box_w // 2, cy + box_h // 2

    accent_rgba = hex_to_rgba(color_hex, 255)
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=int(18 * scale),
        fill=(9, 9, 14, 220),
        outline=accent_rgba,
        width=max(2, int(3 * scale)),
    )

    # Speaker pill perched on top-left of dialogue box
    if speaker:
        sb = draw.textbbox((0, 0), speaker, font=font_speaker)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]
        sp_px, sp_py = int(16 * scale), int(7 * scale)
        sx0 = x0 + int(18 * scale)
        sy0 = y0 - int(sh + sp_py * 2) + int(10 * scale)
        draw.rounded_rectangle(
            [sx0, sy0, sx0 + sw + sp_px * 2, sy0 + sh + sp_py * 2],
            radius=int(10 * scale),
            fill=accent_rgba,
        )
        draw.text((sx0 + sp_px, sy0 + sp_py - 2), speaker, font=font_speaker, fill=(9, 9, 11, 255))

    # Draw dialogue lines centered
    y_cur = y0 + pad_y
    for ln in lines:
        lb = draw.textbbox((0, 0), ln, font=font_main)
        lw = lb[2] - lb[0]
        tx = cx - lw // 2
        # Dark outline shadow for legibility
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            draw.text((tx + ox, y_cur + oy), ln, font=font_main, fill=(0, 0, 0, 235))
        draw.text((tx, y_cur), ln, font=font_main, fill=(255, 255, 255, 255))
        y_cur += line_h

    if subtext:
        sb = draw.textbbox((0, 0), subtext, font=font_sub)
        sw = sb[2] - sb[0]
        draw.text((cx - sw // 2, y_cur + int(4 * scale)), subtext, font=font_sub, fill=accent_rgba)

    img.save(out_path, "PNG")


async def synthesize_voice_mp3(text: str, out_mp3: Path, voice_cfg: dict):
    """Synthesize Thai speech with Edge-TTS (with automatic gTTS Thai fallback)."""
    clean_text = text.replace("\n", " ").strip()
    if edge_tts is not None:
        try:
            communicate = edge_tts.Communicate(
                text=clean_text,
                voice=voice_cfg.get("voice", "th-TH-NiwatNeural"),
                rate=voice_cfg.get("rate", "+0%"),
                pitch=voice_cfg.get("pitch", "+0Hz"),
            )
            await communicate.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return
        except Exception as exc:
            print(f"    [WARN] Edge-TTS ({voice_cfg.get('voice')}) ไม่ตอบสนอง ({exc}) -> สลับใช้เสียงสำรองอัตโนมัติ")
            # Try NiwatNeural fallback first before gTTS
            if voice_cfg.get("voice") != "th-TH-NiwatNeural":
                try:
                    from gtts import gTTS
                    gTTS(text=clean_text, lang="th", slow=True).save(str(out_mp3))
                    return
                except Exception:
                    pass
    try:
        from gtts import gTTS
        gTTS(text=clean_text, lang="th").save(str(out_mp3))
        return
    except ImportError:
        raise RuntimeError("ไม่พบไลบรารี edge-tts หรือ gTTS กรุณารัน: pip install edge-tts gTTS")


def probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return max(1.5, float(res.stdout.strip()))
    except Exception:
        return 4.0


def build_scene_clip(
    scene_idx: int,
    scene: dict,
    base_dir: Path,
    work_dir: Path,
    width: int,
    height: int,
    fps: int,
    badge: str,
    voice_map: dict,
    use_tts: bool,
) -> Path:
    speaker = scene.get("speaker", "")
    v_cfg = voice_map.get(speaker, DEFAULT_VOICES.get(speaker, DEFAULT_VOICES["ผู้บรรยาย"]))
    color_hex = scene.get("speakerColor") or v_cfg.get("color", "#facc15")
    text = scene.get("text", "")
    subtext = scene.get("subtext", "")
    spoken = scene.get("spokenText") or text

    # 1. Generate voiceover audio (or silence fallback)
    audio_mp3 = work_dir / f"scene_{scene_idx:02d}_voice.mp3"
    duration = float(scene.get("duration", 4.5))
    has_audio = False

    if use_tts and spoken.strip():
        print(f"  [Scene {scene_idx+1}] กำลังพากย์เสียงตัวละคร '{speaker or 'ผู้บรรยาย'}'...")
        asyncio.run(synthesize_voice_mp3(spoken, audio_mp3, v_cfg))
        tts_dur = probe_duration(audio_mp3)
        duration = round(tts_dur + float(scene.get("pauseAfter", 0.55)), 2)
        has_audio = True

    # 2. Generate crisp transparent Thai subtitle overlay PNG
    overlay_png = work_dir / f"scene_{scene_idx:02d}_overlay.png"
    render_overlay_png(overlay_png, width, height, badge, speaker, color_hex, text, subtext)

    # 3. Resolve visual asset (image or video clip)
    media_rel = scene.get("media", "")
    media_path = (base_dir / media_rel).resolve() if media_rel else None
    is_video = media_path is not None and media_path.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv"}

    out_clip = work_dir / f"scene_{scene_idx:02d}.mp4"
    frames = max(30, int(math.ceil(duration * fps)))
    motion = scene.get("motion", "zoom_in")

    if media_path and media_path.exists() and is_video:
        # Use AI-generated video clip (looping if shorter than spoken line)
        vf = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},eq=contrast=1.08:saturation=0.92,setsar=1[bg];"
            f"[bg][1:v]overlay=0:0:shortest=1[v]"
        )
        cmd = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(media_path),
            "-loop", "1", "-i", str(overlay_png),
        ]
    elif media_path and media_path.exists():
        # Static 2D cartoon / AI image -> smooth Ken Burns or Camera Shake
        if width > height:
            # 16:9 YouTube layout: blurred full background + crisp centered character art
            bg_chain = (
                f"[0:v]split=2[bg0][fg0];"
                f"[bg0]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},boxblur=20:2,eq=brightness=-0.12[bg];"
                f"[fg0]scale=-2:{int(height*0.96)}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps}[base];"
            )
            vf = f"{bg_chain}[base][1:v]overlay=0:0[v]"
        else:
            if motion == "shake":
                zp = f"zoompan=z='1.08+0.05*exp(-on/12)':x='iw/2-(iw/zoom/2)+sin(on*1.7)*14*exp(-on/16)':y='ih/2-(ih/zoom/2)+cos(on*1.4)*10*exp(-on/16)':d={frames}:s={width}x{height}:fps={fps}"
            elif motion == "zoom_out":
                zp = f"zoompan=z='max(1.0,1.14-0.14*on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
            else:
                zp = f"zoompan=z='min(1.14,1.0+0.14*on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
            vf = (
                f"[0:v]scale={width*2}:{height*2}:force_original_aspect_ratio=increase,"
                f"crop={width*2}:{height*2},{zp},eq=contrast=1.10:saturation=0.88[bg];"
                f"[bg][1:v]overlay=0:0[v]"
            )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-t", str(duration), "-i", str(media_path),
            "-loop", "1", "-t", str(duration), "-i", str(overlay_png),
        ]
    else:
        # Fallback solid dark atmospheric card
        vf = f"[0:v][1:v]overlay=0:0[v]"
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=#0b0f17:s={width}x{height}:r={fps}:d={duration}",
            "-loop", "1", "-t", str(duration), "-i", str(overlay_png),
        ]

    if has_audio:
        cmd += ["-i", str(audio_mp3), "-filter_complex", vf, "-map", "[v]", "-map", "2:a"]
    else:
        cmd += ["-f", "lavfi", "-t", str(duration), "-i", "anullsrc=r=44100:cl=stereo",
                "-filter_complex", vf, "-map", "[v]", "-map", "2:a"]

    cmd += [
        "-t", str(duration),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        str(out_clip),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on scene {scene_idx+1}:\n{res.stderr[-800:]}")
    return out_clip


def merge_videos(video_paths, out_path: Path):
    """Concatenate multiple rendered clips or episodes into a single MP4 (Full Movie)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        for vp in video_paths:
            safe = str(Path(vp).resolve()).replace("'", "'\\''")
            f.write(f"file '{safe}'\n")
        list_file = f.name
    try:
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_file,
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            str(out_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed:\n{res.stderr[-800:]}")
    finally:
        if os.path.exists(list_file):
            os.remove(list_file)


def render_episode(script_path: Path, ratio: str, out_override: str, no_tts: bool):
    if shutil.which("ffmpeg") is None:
        sys.exit("❌ ไม่พบโปรแกรม FFmpeg ในเครื่อง กรุณาติดตั้ง FFmpeg ก่อน (Windows: winget install Gyan.FFmpeg)")
    if Image is None:
        sys.exit("❌ ไม่พบไลบรารี Pillow กรุณารัน: pip install Pillow")

    data = json.loads(script_path.read_text(encoding="utf-8"))
    width, height = (1920, 1080) if ratio == "16:9" else (1080, 1920)
    fps = int(data.get("fps", 30))
    badge = data.get("seriesBadge", "")
    voice_map = {**DEFAULT_VOICES, **data.get("characters", {})}
    scenes = data.get("scenes", [])
    if not scenes:
        sys.exit("❌ ไม่พบข้อมูลฉาก (scenes) ในไฟล์ JSON")

    out_dir = script_path.parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    ratio_tag = "16x9_youtube" if ratio == "16:9" else "9x16_tiktok"
    out_path = Path(out_override) if out_override else (out_dir / f"{script_path.stem}_{ratio_tag}.mp4")

    print(f"🎬 เริ่มเรนเดอร์: {data.get('title', script_path.stem)} ({width}x{height} @ {fps}fps)")
    with tempfile.TemporaryDirectory(prefix="drama_render_") as tmp:
        work_dir = Path(tmp)
        scene_clips = []
        for idx, sc in enumerate(scenes):
            clip = build_scene_clip(
                idx, sc, script_path.parent, work_dir,
                width, height, fps, badge, voice_map, not no_tts
            )
            scene_clips.append(clip)
            print(f"  ✓ ฉากที่ {idx+1}/{len(scenes)} เสร็จสมบูรณ์")

        print("📦 กำลังรวมทุกฉากเป็นไฟล์ MP4 ต้นฉบับ...")
        merge_videos(scene_clips, out_path)

    print(f"\n✅ เรนเดอร์เสร็จสมบูรณ์ 100%: {out_path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="Thai AI Drama Series Renderer (นายจ๋อง Style)")
    parser.add_argument("script", nargs="?", help="ไฟล์บทละคร .json เช่น ep01_dorm900.json")
    parser.add_argument("--ratio", choices=["9:16", "16:9"], default="9:16", help="สัดส่วนภาพ: 9:16 (TikTok) หรือ 16:9 (YouTube)")
    parser.add_argument("-o", "--output", default="", help="ตำแหน่งไฟล์ MP4 ปลายทาง")
    parser.add_argument("--no-tts", action="store_true", help="ข้ามการพากย์เสียงอัตโนมัติ (ใช้เฉพาะภาพและซับ)")
    parser.add_argument("--merge-full-movie", nargs="+", help="รวมหลายไฟล์ EP เป็น YouTube Full Movie เดียว")
    args = parser.parse_args()

    if args.merge_full_movie:
        out_file = Path(args.output or "output/FULL_MOVIE.mp4")
        print(f"🎞️ กำลังรวม {len(args.merge_full_movie)} ตอนเป็น Full Movie -> {out_file}")
        merge_videos(args.merge_full_movie, out_file)
        print(f"✅ สร้าง Full Movie สำเร็จ: {out_file.resolve()}")
        return

    if not args.script:
        parser.print_help()
        sys.exit(1)

    render_episode(Path(args.script), args.ratio, args.output, args.no_tts)


if __name__ == "__main__":
    main()
