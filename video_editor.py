
import subprocess
import json
from pathlib import Path

from config import OUT


FPS = 25
WIDTH = 1080
HEIGHT = 1920
SCENE_COUNT = 5


def run(command):

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:

        raise RuntimeError(
            "FFmpeg error:\n" + result.stderr[-4000:]
        )

    return result.stdout


def get_media_info(path):

    raw = run([
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration:stream=codec_type",
        "-of", "json",
        str(path)
    ])

    return json.loads(raw)


def get_duration(path):

    info = get_media_info(path)

    duration = info.get("format", {}).get("duration")

    if duration is None:
        raise RuntimeError(
            f"Could not read media duration: {path}"
        )

    return float(duration)


def has_stream(path, stream_type):

    info = get_media_info(path)

    for stream in info.get("streams", []):

        if stream.get("codec_type") == stream_type:
            return True

    return False


def escape_subtitle_path(path):

    value = str(Path(path).resolve())

    value = value.replace("\\", "/")
    value = value.replace(":", "\\:")
    value = value.replace("'", "\\'")

    return value


def build_subtitle_filter(subtitle_path):

    srt = escape_subtitle_path(subtitle_path)

    return (
        f"subtitles='{srt}':"
        "force_style='"
        "FontName=Liberation Sans,"
        "FontSize=24,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BorderStyle=1,"
        "Outline=3,"
        "Shadow=1,"
        "Alignment=2,"
        "MarginV=160"
        "'"
    )


def validate_final_video(final, voice_duration):

    if not final.exists() or final.stat().st_size < 100000:

        raise RuntimeError(
            "Final MP4 is missing or unexpectedly small."
        )

    if not has_stream(final, "video"):

        raise RuntimeError(
            "Final video does not contain a video stream."
        )

    if not has_stream(final, "audio"):

        raise RuntimeError(
            "Final video does not contain an audio stream."
        )

    final_duration = get_duration(final)

    if abs(final_duration - voice_duration) > 1.0:

        raise RuntimeError(
            f"Final video duration mismatch. "
            f"Video: {final_duration:.2f}s, "
            f"Audio: {voice_duration:.2f}s."
        )

    return final_duration


def render_from_movie(movie_path, audio, subtitle_path):
    """Encode raw Godot 3D movie with Hindi audio and English subtitles in a single FFmpeg pass."""
    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    movie_path = Path(movie_path)
    audio = Path(audio)
    subtitle_path = Path(subtitle_path)

    if not movie_path.exists():
        raise FileNotFoundError(f"3D movie file not found: {movie_path}")

    if not has_stream(movie_path, "video"):
        raise RuntimeError("3D movie file does not contain a video stream.")

    if not audio.exists():
        raise FileNotFoundError(f"Hindi narration not found: {audio}")

    if not has_stream(audio, "audio"):
        raise RuntimeError("Narration file does not contain an audio stream.")

    if not subtitle_path.exists():
        raise FileNotFoundError(f"English subtitles not found: {subtitle_path}")

    voice_duration = get_duration(audio)
    if voice_duration <= 0:
        raise RuntimeError("Hindi narration is empty.")

    movie_duration = get_duration(movie_path)
    if movie_duration < voice_duration - 0.15:
        raise RuntimeError(
            f"3D movie is too short. Video: {movie_duration:.2f}s, "
            f"Audio: {voice_duration:.2f}s."
        )

    subtitle_filter = build_subtitle_filter(subtitle_path)
    video_filter = (
        f"scale={WIDTH}:{HEIGHT}:flags=lanczos,"
        "setsar=1,"
        "eq=contrast=1.08:saturation=1.12,"
        f"{subtitle_filter},"
        "format=yuv420p"
    )

    final = OUT / "short.mp4"

    print(
        "\nEncoding 1080x1920 Short with Hindi narration and English subtitles...",
        flush=True
    )

    run([
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(movie_path),
        "-i", str(audio),
        "-vf", video_filter,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-t", f"{voice_duration:.3f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "160k",
        "-af", "apad",
        "-shortest",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(final)
    ])

    final_duration = validate_final_video(final, voice_duration)

    print("\nVideo rendering completed successfully!", flush=True)
    print("Final video:", final, flush=True)
    print("Final duration:", round(final_duration, 2), "seconds", flush=True)
    print("Resolution: 1080x1920", flush=True)
    print("Frame rate:", FPS, "FPS", flush=True)

    return final, final_duration


def render(clips, audio, subtitle_path):

    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    clips = [Path(p) for p in clips]
    audio = Path(audio)
    subtitle_path = Path(subtitle_path)

    # STEP 1: Validate input files

    if len(clips) != SCENE_COUNT:

        raise RuntimeError(
            f"Expected exactly {SCENE_COUNT} video clips, "
            f"received {len(clips)}."
        )

    for index, clip in enumerate(clips, 1):

        if not clip.exists():

            raise FileNotFoundError(
                f"Video clip {index} not found: {clip}"
            )

        if not has_stream(clip, "video"):

            raise RuntimeError(
                f"Scene {index} does not contain a video stream."
            )

    if not audio.exists():

        raise FileNotFoundError(
            f"English narration not found: {audio}"
        )

    if not has_stream(audio, "audio"):

        raise RuntimeError(
            "Narration file does not contain an audio stream."
        )

    if not subtitle_path.exists():

        raise FileNotFoundError(
            f"Hindi subtitles not found: {subtitle_path}"
        )

    # STEP 2: Read actual narration duration

    voice_duration = get_duration(audio)

    if voice_duration <= 0:

        raise RuntimeError(
            "English narration is empty."
        )

    scene_duration = voice_duration / SCENE_COUNT

    normalized_clips = []

    print(
        f"\nNarration duration: {voice_duration:.2f} seconds",
        flush=True
    )

    print(
        f"Target duration per scene: {scene_duration:.2f} seconds",
        flush=True
    )

    # STEP 3: Normalize all five scenes

    print(
        "\nPreparing five cinematic 3D scenes...",
        flush=True
    )

    for index, source in enumerate(clips, 1):

        output_clip = OUT / f"normalized_{index:02}.mp4"

        source_duration = get_duration(source)

        if source_duration <= 0:

            raise RuntimeError(
                f"Scene {index} has invalid duration."
            )

        if source_duration < scene_duration - 0.05:

            raise RuntimeError(
                f"Scene {index} is too short. "
                f"Available: {source_duration:.2f}s, "
                f"required: {scene_duration:.2f}s. "
                "Check target_duration_seconds in main_blender.py."
            )

        print(
            f"Processing scene {index}/{SCENE_COUNT}...",
            flush=True
        )

        video_filter = (
            f"scale={WIDTH}:{HEIGHT}:"
            "force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},"
            f"fps={FPS},"
            "setsar=1,"
            "eq=contrast=1.08:saturation=1.12,"
            "format=yuv420p"
        )

        run([
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel", "error",
            "-i", str(source),
            "-t", f"{scene_duration:.4f}",
            "-vf", video_filter,
            "-an",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-r", str(FPS),
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_clip)
        ])

        if not output_clip.exists():

            raise RuntimeError(
                f"Failed to create normalized scene {index}."
            )

        normalized_duration = get_duration(output_clip)

        if normalized_duration < scene_duration - 0.10:

            raise RuntimeError(
                f"Normalized scene {index} is too short. "
                f"Expected approximately {scene_duration:.2f}s, "
                f"got {normalized_duration:.2f}s."
            )

        normalized_clips.append(output_clip)

    # STEP 4: Create FFmpeg concat list

    listing = OUT / "clips.txt"

    lines = []

    for clip in normalized_clips:

        path = clip.resolve().as_posix()

        lines.append(
            f"file '{path}'"
        )

    listing.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    # STEP 5: Combine all five scenes

    silent = OUT / "silent.mp4"

    print(
        "\nCombining all five scenes...",
        flush=True
    )

    # Re-encode during concatenation to avoid
    # stream-copy timestamp and compatibility issues.

    run([
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-f", "concat",
        "-safe", "0",
        "-i", str(listing),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(silent)
    ])

    if not silent.exists():

        raise RuntimeError(
            "Failed to combine the five scenes."
        )

    combined_duration = get_duration(silent)

    if combined_duration < voice_duration - 0.15:

        raise RuntimeError(
            f"Combined video is too short. "
            f"Video: {combined_duration:.2f}s, "
            f"Audio: {voice_duration:.2f}s."
        )

    # STEP 6: Prepare Hindi subtitles

    subtitle_filter = build_subtitle_filter(subtitle_path)

    # STEP 7: Add English narration and Hindi subtitles

    final = OUT / "short.mp4"

    print(
        "\nAdding English narration and Hindi subtitles...",
        flush=True
    )

    run([
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(silent),
        "-i", str(audio),
        "-vf", subtitle_filter,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-t", f"{voice_duration:.3f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "160k",
        "-af", "apad",
        "-shortest",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(final)
    ])

    # STEP 8: Validate final video

    final_duration = validate_final_video(final, voice_duration)

    print(
        "\nVideo rendering completed successfully!",
        flush=True
    )

    print(
        "Final video:",
        final,
        flush=True
    )

    print(
        "Final duration:",
        round(final_duration, 2),
        "seconds",
        flush=True
    )

    print(
        "Resolution: 1080x1920",
        flush=True
    )

    print(
        "Frame rate:",
        FPS,
        "FPS",
        flush=True
    )

    print(
        "Scenes combined:",
        SCENE_COUNT,
        flush=True
    )

    return final, final_duration
