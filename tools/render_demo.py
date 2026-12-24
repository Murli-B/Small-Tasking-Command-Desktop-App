#!/usr/bin/env python3
"""Render ASTRA's documentation screenshot and a simulated MP4 demo.

This is a documentation tool, not a substitute for testing real audio hardware.
It uses Pillow and imageio-ffmpeg, both listed in the development extra.
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover - depends on the optional dev extra
    raise SystemExit(
        "Install the development extra first: pip install -e '.[dev]'"
    ) from exc

try:
    import imageio_ffmpeg
except ImportError as exc:  # pragma: no cover - depends on the optional dev extra
    raise SystemExit(
        "Install imageio-ffmpeg first: pip install imageio-ffmpeg"
    ) from exc


WIDTH, HEIGHT = 1280, 720
FPS = 12
BACKGROUND = (7, 11, 18)
PANEL = (14, 21, 32)
PANEL_DARK = (10, 16, 25)
GRID = (20, 31, 45)
TEXT = (232, 237, 244)
MUTED = (139, 153, 171)
RED = (244, 63, 94)
GOLD = (245, 184, 66)
GREEN = (52, 211, 153)
BORDER = (42, 54, 70)


@dataclass(frozen=True)
class Step:
    duration: float
    title: str
    subtitle: str
    transcript: str
    log: str
    wake: str
    tts: str
    music: str
    active_step: int
    accent: tuple[int, int, int]


STEPS = (
    Step(
        2.0,
        "READY TO LISTEN",
        "Say 'activate Astra' to begin the prototype.",
        "Listening for a wake phrase...",
        "microphone simulation standing by",
        "LISTENING",
        "READY",
        "OFF",
        0,
        RED,
    ),
    Step(
        2.0,
        "WAKE WORD DETECTED",
        "The command classifier recognized activation.",
        "activate astra",
        "wake phrase -> activate",
        "DETECTED",
        "READY",
        "OFF",
        0,
        GOLD,
    ),
    Step(
        2.0,
        "HINDI GREETING",
        "Piper speech output is part of the real runtime.",
        "ASTRA active hai. Main sun raha hoon.",
        "greeting queued for Hindi TTS",
        "ACTIVE",
        "SPEAKING",
        "OFF",
        1,
        RED,
    ),
    Step(
        3.0,
        "MUSIC LOOP ACTIVE",
        "The configured audio file loops until stop.",
        "background music: your-file.mp3",
        "ffplay loop started / stop command armed",
        "ACTIVE",
        "READY",
        "PLAYING",
        2,
        GOLD,
    ),
    Step(
        2.0,
        "STOP COMMAND",
        "Stop phrases take priority over wake phrases.",
        "stop",
        "stop command -> shutdown requested",
        "STOP",
        "STOPPING",
        "STOPPING",
        3,
        RED,
    ),
    Step(
        2.0,
        "ASTRA STOPPED",
        "Music and resources are cleaned up safely.",
        "Session ended. ESC and Ctrl+C are also supported.",
        "music stopped / resources closed",
        "IDLE",
        "STOPPED",
        "OFF",
        3,
        GREEN,
    ),
)


def font(size: int, *, bold: bool = False, mono: bool = False):
    if mono:
        names = ("DejaVuSansMono.ttf", "LiberationMono-Regular.ttf")
    elif bold:
        names = ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf")
    else:
        names = ("DejaVuSans.ttf", "LiberationSans-Regular.ttf")
    directories = (
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation2"),
        Path("/usr/share/fonts/truetype/liberation"),
    )
    for directory in directories:
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return ImageFont.truetype(str(candidate), size)
    try:
        return ImageFont.truetype(names[0], size)
    except OSError:
        return ImageFont.load_default()


def text(
    draw: ImageDraw.ImageDraw, xy, value: str, size: int, color=TEXT, **kwargs
) -> None:
    draw.text(xy, value, font=font(size, **kwargs), fill=color)


def panel(
    draw: ImageDraw.ImageDraw, box, *, radius=18, fill=PANEL, outline=BORDER
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=1)


def pill(
    draw: ImageDraw.ImageDraw, box, label: str, color: tuple[int, int, int]
) -> None:
    draw.rounded_rectangle(
        box, radius=12, fill=tuple(int(c * 0.16) for c in color), outline=color, width=1
    )
    text(draw, (box[0] + 14, box[1] + 8), label, 13, color, bold=True)


def draw_background(image: Image.Image, frame_number: int) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=BACKGROUND)
    for x in range(0, WIDTH, 64):
        draw.line((x, 0, x, HEIGHT), fill=GRID, width=1)
    for y in range(0, HEIGHT, 64):
        draw.line((0, y, WIDTH, y), fill=GRID, width=1)
    # A restrained red/gold glow makes the preview feel like a HUD without
    # obscuring the text or imitating a real desktop recording.
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    pulse = 12 + int(5 * math.sin(frame_number / 18))
    glow_draw.ellipse(
        (930 - pulse, -100 - pulse, 1370 + pulse, 300 + pulse), fill=(244, 63, 94, 24)
    )
    glow_draw.ellipse(
        (-160, 480 - pulse, 300 + pulse, 900 + pulse), fill=(245, 184, 66, 14)
    )
    image.paste(glow, (0, 0), glow)
    return ImageDraw.Draw(image)


def draw_header(draw: ImageDraw.ImageDraw) -> None:
    panel(draw, (48, 30, 1232, 92), radius=16, fill=PANEL_DARK)
    draw.rounded_rectangle((66, 46, 94, 74), radius=7, fill=RED)
    draw.polygon((75, 51, 86, 60, 75, 69), fill=BACKGROUND)
    text(draw, (110, 43), "ASTRA", 27, TEXT, bold=True)
    text(draw, (225, 53), "VOICE ASSISTANT / PROTOTYPE", 14, MUTED, bold=True)
    pill(draw, (1000, 47, 1208, 77), "KALI LINUX  /  DEMO", GOLD)


def draw_waveform(draw: ImageDraw.ImageDraw, step: Step, local_time: float) -> None:
    left, right = 82, 804
    baseline = 410
    draw.line((left, baseline, right, baseline), fill=BORDER, width=1)
    bars = 52
    for index in range(bars):
        x = left + index * (right - left) / bars
        active = (
            step.music == "PLAYING" or step.tts == "SPEAKING" or step.wake == "DETECTED"
        )
        if active:
            height = 8 + int(24 * (0.5 + 0.5 * math.sin(index * 0.72 + local_time * 5)))
        else:
            height = 4 + (index % 3) * 2
        color = step.accent if active else MUTED
        draw.rounded_rectangle(
            (x, baseline - height, x + 5, baseline + height), radius=2, fill=color
        )
    text(draw, (82, 458), "AUDIO ACTIVITY  /  SIMULATED", 12, MUTED, mono=True)


def draw_main(draw: ImageDraw.ImageDraw, step: Step, local_time: float) -> None:
    panel(draw, (48, 120, 836, 568))
    text(draw, (76, 145), "COMMAND SESSION", 14, MUTED, bold=True)
    pill(draw, (634, 139, 808, 171), step.title, step.accent)
    text(draw, (76, 194), step.title, 29, TEXT, bold=True)
    text(draw, (76, 237), step.subtitle, 15, MUTED)

    panel(draw, (76, 278, 808, 364), radius=12, fill=PANEL_DARK, outline=BORDER)
    text(draw, (94, 291), "TRANSCRIPT", 12, MUTED, mono=True)
    text(draw, (94, 318), step.transcript, 20, step.accent, mono=True)
    draw_waveform(draw, step, local_time)
    text(draw, (76, 500), "> " + step.log, 15, TEXT, mono=True)
    text(draw, (76, 532), "ESC / Ctrl+C  ->  safe shutdown", 13, MUTED)


def draw_sidebar(draw: ImageDraw.ImageDraw, step: Step) -> None:
    panel(draw, (860, 120, 1232, 568))
    text(draw, (888, 145), "SYSTEM STATUS", 14, MUTED, bold=True)
    rows = (
        ("WAKE WORD", step.wake),
        ("WHISPER", "tiny / simulated"),
        ("HINDI TTS", step.tts),
        ("MUSIC LOOP", step.music),
        ("ESC EXIT", "ARMED"),
    )
    for index, (label, value) in enumerate(rows):
        y = 196 + index * 67
        if index:
            draw.line((888, y - 17, 1204, y - 17), fill=BORDER, width=1)
        color = (
            GREEN
            if value in {"READY", "ARMED", "OFF", "IDLE", "STOPPED"}
            else step.accent
        )
        draw.ellipse((890, y + 5, 900, y + 15), fill=color)
        text(draw, (916, y), label, 13, MUTED, bold=True)
        text(draw, (916, y + 23), value, 16, TEXT, mono=True)
    panel(draw, (888, 526, 1204, 550), radius=8, fill=PANEL_DARK, outline=BORDER)
    text(draw, (902, 532), "NO HARDWARE REQUIRED FOR THIS DEMO", 11, MUTED, mono=True)


def draw_timeline(draw: ImageDraw.ImageDraw, step: Step) -> None:
    panel(draw, (48, 592, 1232, 674), radius=14, fill=PANEL_DARK)
    labels = ("01  WAKE WORD", "02  GREETING", "03  MUSIC LOOP", "04  STOP")
    centers = (210, 500, 790, 1080)
    draw.line((centers[0], 625, centers[-1], 625), fill=BORDER, width=3)
    for index, (label, x) in enumerate(zip(labels, centers)):
        active = index == step.active_step
        complete = index < step.active_step or step.title == "ASTRA STOPPED"
        color = step.accent if active else GREEN if complete else MUTED
        draw.ellipse((x - 9, 616, x + 9, 634), fill=color)
        text(draw, (x - 70, 644), label, 12, color, bold=True)


def render_frame(step: Step, local_time: float, frame_number: int) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = draw_background(image, frame_number)
    draw_header(draw)
    draw_main(draw, step, local_time)
    draw_sidebar(draw, step)
    draw_timeline(draw, step)
    text(
        draw,
        (48, 694),
        "SIMULATED DEMO  /  NO MICROPHONE OR MODEL FILES USED",
        11,
        MUTED,
        mono=True,
    )
    text(draw, (1050, 694), f"ASTRA  {frame_number:04d}", 11, MUTED, mono=True)
    return image


def iter_frames(fps: int):
    frame_number = 0
    for step_index, step in enumerate(STEPS):
        count = max(1, round(step.duration * fps))
        for local_frame in range(count):
            local_time = local_frame / fps
            yield step_index, step, local_time, frame_number
            frame_number += 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--fps", type=int, default=FPS)
    args = parser.parse_args()
    if args.fps < 1:
        parser.error("--fps must be positive")

    screenshot_dir = args.output_root / "docs" / "screenshots"
    demo_dir = args.output_root / "docs" / "demo"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    demo_dir.mkdir(parents=True, exist_ok=True)
    screenshot_path = screenshot_dir / "astra-hud.png"
    stop_screenshot_path = screenshot_dir / "astra-stop.png"
    video_path = demo_dir / "astra-demo.mp4"

    frames = list(iter_frames(args.fps))
    # Save representative stills from the actual rendered frames.
    screenshot_saved = False
    stop_screenshot_saved = False
    for index, step, local_time, frame_number in frames:
        if (
            step.title == "MUSIC LOOP ACTIVE"
            and local_time >= 1.0
            and not screenshot_saved
        ):
            render_frame(step, local_time, frame_number).save(screenshot_path)
            screenshot_saved = True
        if (
            step.title == "ASTRA STOPPED"
            and local_time >= 0.5
            and not stop_screenshot_saved
        ):
            render_frame(step, local_time, frame_number).save(stop_screenshot_path)
            stop_screenshot_saved = True

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(args.fps),
        "-i",
        "-",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-shortest",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "64k",
        "-movflags",
        "+faststart",
        str(video_path),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for _, step, local_time, frame_number in frames:
            frame = render_frame(step, local_time, frame_number)
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        return_code = process.wait()
    except Exception:
        process.kill()
        process.wait()
        raise
    if return_code != 0:
        print(f"FFmpeg failed with exit code {return_code}", file=sys.stderr)
        return return_code

    print(f"Wrote {screenshot_path}")
    print(f"Wrote {stop_screenshot_path}")
    print(f"Wrote {video_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
