
import subprocess
import json
from pathlib import Path
from config import OUT


def run(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr[-3000:])

    return result.stdout


def get_duration(path):
    raw = run([
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        str(path)
    ])

    return float(json.loads(raw)["format"]["duration"])


def render(clips, audio, subtitle_path):

    clips = [Path(p) for p in clips]

    if not clips:
        raise RuntimeError("No video clips provided.")

    for clip in clips:
        if not clip.exists():
            raise FileNotFoundError(
                f"Video clip not found: {clip}"
            )

    voice_duration = get_duration(audio)

    total = min(voice_duration + 0.4, 58.0)
    per_scene = total / len(clips)

    normalized_clips = []

    print("Preparing cinematic video clips...")

    for index, source in enumerate(clips, 1):

        output_clip = OUT / f"normalized_{index:02}.mp4"

        print(
            f"Processing scene {index}/{len(clips)}"
        )

        # Loop short clips to fill the scene duration.
        # This repeats footage, not new AI-generated motion.
        run([
            "ffmpeg",
            "-y",
            "-stream_loop", "-1",
            "-i", str(source),
            "-t", f"{per_scene:.3f}",
            "-vf",
            (
                "scale=1080:1920:"
                "force_original_aspect_ratio=increase,"
                "crop=1080:1920,"
                "fps=25,"
                "setsar=1,"
                "eq=contrast=1.08:saturation=1.12,"
                "format=yuv420p,"
                "fade=t=in:st=0:d=0.25"
            ),
            "-an",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-r", "25",
            "-pix_fmt", "yuv420p",
            str(output_clip)
        ])

        normalized_clips.append(output_clip)

    # Join normalized scenes.
    listing = OUT / "clips.txt"

    lines = []

    for clip in normalized_clips:
        path = clip.resolve().as_posix()
        lines.append(f"file '{path}'")

    listing.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    silent = OUT / "silent.mp4"

    print("Combining scenes...")

    run([
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(listing),
        "-c", "copy",
        str(silent)
    ])

    # Add Hindi subtitles.
    srt = (
        str(Path(subtitle_path).resolve())
        .replace("\\", "/")
        .replace(":", "\\:")
        .replace("'", "\\'")
    )

    subtitle_filter = (
        f"subtitles='{srt}':"
        "force_style='FontName=Arial,"
        "FontSize=22,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BorderStyle=1,"
        "Outline=3,"
        "Shadow=1,"
        "Alignment=2,"
        "MarginV=180'"
    )

    final = OUT / "short.mp4"

    print("Adding Hindi narration and English subtitles...")

    run([
        "ffmpeg",
        "-y",
        "-i", str(silent),
        "-i", str(audio),
        "-vf", subtitle_filter,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-t", f"{total:.2f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        str(final)
    ])

    if not final.exists() or final.stat().st_size < 100000:
        raise RuntimeError(
            "Final MP4 is missing or unexpectedly small."
        )

    print("Video rendering completed:", final)

    return final, total
