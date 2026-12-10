#!/usr/bin/env python3
"""Assemble the four Astral Age clips with original synthesized music."""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "video.mp4"
SOUNDTRACK = ROOT / "ambient.wav"
WIDTH, HEIGHT, FPS = 720, 1280, 30
CLIP_SECONDS = 10
CROSSFADE_SECONDS = 1
TOTAL_SECONDS = CLIP_SECONDS * 4 - CROSSFADE_SECONDS * 3
SAMPLE_RATE = 44100


def synthesize_soundtrack(path: Path) -> None:
    """Write a gentle four-chord ambient cue as stereo 16-bit PCM WAV."""
    # A minor, F, C, G; each chord occupies one 9-second section, with
    # a three-second tail on the final chord to fill the 37-second edit.
    chords = [
        ([(220.00, 0.16), (261.63, 0.11), (329.63, 0.10), (392.00, 0.055)],
         [440.00, 523.25, 659.25, 783.99]),
        ([(174.61, 0.16), (220.00, 0.11), (261.63, 0.10), (349.23, 0.055)],
         [349.23, 440.00, 523.25, 698.46]),
        ([(130.81, 0.16), (164.81, 0.11), (196.00, 0.10), (261.63, 0.055)],
         [392.00, 523.25, 659.25, 783.99]),
        ([(196.00, 0.16), (246.94, 0.11), (293.66, 0.10), (392.00, 0.055)],
         [392.00, 493.88, 587.33, 783.99]),
    ]
    section = 9.0
    frame_count = int(TOTAL_SECONDS * SAMPLE_RATE)
    pcm = bytearray()

    for frame in range(frame_count):
        t = frame / SAMPLE_RATE
        chord_index = min(int(t // section), 3)
        local_t = t - chord_index * section
        pad, arp = chords[chord_index]

        # Slow attack/release keeps the pads soft and avoids abrupt edges.
        attack = min(1.0, t / 2.0)
        release = min(1.0, (TOTAL_SECONDS - t) / 2.0)
        envelope = max(0.0, min(attack, release))
        value = 0.0
        for freq, gain in pad:
            # Slightly detuned partials give the sustained chords a warm shimmer.
            value += gain * (
                math.sin(2 * math.pi * freq * t)
                + 0.22 * math.sin(2 * math.pi * freq * 2.003 * t)
            )

        # A quiet, evenly spaced eighth-note arpeggio, one note per 0.75 sec.
        beat = int(local_t / 0.75)
        note_time = local_t % 0.75
        note = arp[beat % len(arp)]
        pluck = math.exp(-note_time * 3.8) * math.sin(2 * math.pi * note * note_time)
        value = (value + 0.075 * pluck) * envelope * 0.68
        sample = max(-1.0, min(1.0, value))
        encoded = int(sample * 32767).to_bytes(2, "little", signed=True)
        # A little stereo width from a subtle phase offset on the sparkle.
        right_value = max(-1.0, min(1.0, (value + 0.012 * pluck) * 0.99))
        right = int(right_value * 32767).to_bytes(2, "little", signed=True)
        pcm.extend(encoded)
        pcm.extend(right)

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm)


def find_font() -> str | None:
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
        Path("/usr/share/fonts/DejaVuSerif.ttf"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    matches = sorted(Path("/usr/share/fonts").rglob("DejaVuSerif.ttf"))
    return str(matches[0]) if matches else None


def run() -> None:
    clips = [ASSETS / f"scene{i}.mp4" for i in range(1, 5)]
    missing = [str(path) for path in clips if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing input clips: " + ", ".join(missing))
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg must be installed and available on PATH")

    synthesize_soundtrack(SOUNDTRACK)
    font = find_font()
    filters: list[str] = []
    for i in range(4):
        filters.append(
            f"[{i}:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS},"
            f"format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]"
        )
    filters.extend([
        "[v0][v1]xfade=transition=fade:duration=1:offset=9[x1]",
        "[x1][v2]xfade=transition=fade:duration=1:offset=18[x2]",
        "[x2][v3]xfade=transition=fade:duration=1:offset=27[x3]",
    ])

    font_option = f":fontfile='{font}'" if font else ":font='DejaVu Serif'"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".txt", dir=ROOT, delete=False
    ) as caption_file:
        caption_file.write("The stars don't grant wishes;\nthey just keep the receipts.")
        caption_path = Path(caption_file.name)

    filters.append(
        "[x3]drawtext="
        f"text='ASTRAL AGE'{font_option}:fontsize=58:fontcolor=white:"
        "x=(w-text_w)/2:y=105:"
        "shadowcolor=black@0.55:shadowx=2:shadowy=3:"
        "borderw=1:bordercolor=black@0.15:"
        "alpha='if(lt(t,1),t,if(lt(t,4),1,4-t))':enable='between(t,0,4)',"
        "drawtext="
        f"textfile='{caption_path}'{font_option}:fontsize=27:fontcolor=white:"
        "x=(w-text_w)/2:y=h-210:line_spacing=10:shadowcolor=black@0.7:shadowx=2:shadowy=2:"
        "enable='between(t,32,37)'[vout]"
    )

    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning"]
    for clip in clips:
        command.extend(["-i", str(clip)])
    command.extend(["-i", str(SOUNDTRACK)])
    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "4:a:0",
        "-t", str(TOTAL_SECONDS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(OUTPUT),
    ])
    try:
        subprocess.run(command, check=True)
    finally:
        caption_path.unlink(missing_ok=True)
    print(f"Created {OUTPUT} ({TOTAL_SECONDS:.0f} seconds) with {SOUNDTRACK.name} soundtrack")


if __name__ == "__main__":
    run()
