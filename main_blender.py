
import json
import os
import sys
import subprocess

from pathlib import Path
from dotenv import load_dotenv

from config import OUT
from godot_renderer import find_godot, render_godot_movie
from topic_generator import next_topic
from script_generator import make_script
from audio_generator import make_voice
from subtitle_generator import make_srt
from video_editor import render_from_movie, get_duration
from thumbnail_generator import create_thumbnail


ROOT = Path(__file__).resolve().parent
GODOT_PROJECT = ROOT / "godot_3d" / "project.godot"

SCENE_COUNT = 5
GODOT_FPS = 24


def save_json(path, data):

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


def extract_frame(path):

    out = OUT / "thumbnail_frame.jpg"

    result = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out)
        ],
        capture_output=True,
        text=True
    )

    if result.returncode != 0 or not out.exists():

        raise RuntimeError(
            "Thumbnail frame extraction failed: "
            + result.stderr[-1500:]
        )

    if out.stat().st_size < 1000:

        raise RuntimeError(
            "Extracted thumbnail frame is invalid."
        )

    return out


def validate_script(script):

    if not isinstance(script, dict):

        raise RuntimeError(
            "Script generator did not return valid JSON data."
        )

    required_fields = [
        "title",
        "narration_hi",
        "scenes"
    ]

    for field in required_fields:

        if field not in script:

            raise RuntimeError(
                f"Script is missing required field: {field}"
            )

    if not isinstance(script["title"], str) or not script["title"].strip():

        raise RuntimeError(
            "Generated video title is empty."
        )

    if (
        not isinstance(script["narration_hi"], str)
        or not script["narration_hi"].strip()
    ):

        raise RuntimeError(
            "Hindi narration is empty."
        )

    if (
        not isinstance(script["scenes"], list)
        or len(script["scenes"]) != SCENE_COUNT
    ):

        raise RuntimeError(
            f"Script must contain exactly {SCENE_COUNT} scenes."
        )

    for index, scene in enumerate(script["scenes"], start=1):

        if not isinstance(scene, dict):

            raise RuntimeError(
                f"Scene {index} is not valid."
            )

        if (
            "caption_en" not in scene
            or not isinstance(scene["caption_en"], str)
            or not scene["caption_en"].strip()
        ):

            raise RuntimeError(
                f"Scene {index} has a missing or empty English caption."
            )

        if (
            "narration_line_hi" in scene
            and (
                not isinstance(scene["narration_line_hi"], str)
                or not scene["narration_line_hi"].strip()
            )
        ):

            raise RuntimeError(
                f"Scene {index} has invalid Hindi narration."
            )

    print(
        "\nScript validation successful!",
        flush=True
    )


def main():

    load_dotenv()

    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    # STEP 1: Check Godot 3D configuration

    if not GODOT_PROJECT.exists():

        raise FileNotFoundError(
            f"Godot project not found: {GODOT_PROJECT}"
        )

    find_godot()

    # STEP 2: Generate a fresh topic

    print(
        "\nGenerating a fresh technology topic...",
        flush=True
    )

    topic = next_topic()

    if not isinstance(topic, str) or not topic.strip():

        raise RuntimeError(
            "Topic generator returned an empty topic."
        )

    print(
        "\nToday's topic:",
        topic,
        flush=True
    )

    # STEP 3: Generate script

    print(
        "\nGenerating Hindi narration and English captions...",
        flush=True
    )

    script = make_script(topic)

    validate_script(script)

    print(
        "\nGenerated title:",
        script["title"],
        flush=True
    )

    # STEP 4: Generate Hindi narration

    print(
        "\nGenerating Hindi voice narration...",
        flush=True
    )

    audio = Path(
        make_voice(script["narration_hi"])
    )

    if not audio.exists():

        raise RuntimeError(
            f"Hindi narration file not found: {audio}"
        )

    audio_duration = get_duration(audio)

    if audio_duration <= 0:

        raise RuntimeError(
            "Generated narration has an invalid duration."
        )

    print(
        f"\nHindi narration ready: {audio_duration:.2f} seconds",
        flush=True
    )

    # STEP 5: Prepare 3D scene render data

    target_duration = audio_duration + 0.5

    render_data = {
        "topic": topic,
        **script,
        "target_duration_seconds": target_duration
    }

    script_path = OUT / "script.json"

    save_json(
        script_path,
        render_data
    )

    print(
        f"\nGodot 3D target duration: {target_duration:.2f} seconds",
        flush=True
    )

    # STEP 6: Generate English subtitles

    captions = [
        scene["caption_en"]
        for scene in script["scenes"]
    ]

    subtitles = Path(
        make_srt(
            captions,
            audio_duration
        )
    )

    if not subtitles.exists():

        raise RuntimeError(
            "English subtitle file was not created."
        )

    print(
        "\nEnglish subtitles ready!",
        flush=True
    )

    # STEP 7: Render five 3D scenes in one pass via Godot Movie Maker

    raw_avi = OUT / "raw_3d.avi"

    print(
        "\nStarting Godot 3D scene rendering...",
        flush=True
    )

    print(
        "Target scenes:",
        SCENE_COUNT,
        flush=True
    )

    render_godot_movie(
        script_path,
        raw_avi,
        fps=GODOT_FPS
    )

    print(
        "\nAll five 3D scenes rendered successfully in Godot!",
        flush=True
    )

    # STEP 8: Extract clean thumbnail frame & encode final vertical video

    print(
        "\nCreating video thumbnail...",
        flush=True
    )

    first_frame = extract_frame(
        raw_avi
    )

    thumb = create_thumbnail(
        first_frame,
        script["title"]
    )

    print(
        "\nCreating final vertical video...",
        flush=True
    )

    video, seconds = render_from_movie(
        raw_avi,
        audio,
        subtitles
    )

    if raw_avi.exists():
        raw_avi.unlink()

    if not Path(video).exists():

        raise RuntimeError(
            "Final video was not created."
        )

    # STEP 11: Prepare YouTube metadata

    tags = script.get(
        "tags",
        []
    )

    if not isinstance(tags, list):
        tags = []

    tags = [
        str(tag)
        for tag in tags
        if str(tag).strip()
    ]

    tags.extend([
        "Shorts",
        "Future Tech"
    ])

    # Remove duplicate tags.

    tags = list(dict.fromkeys(tags))

    description = script.get(
        "description",
        ""
    )

    if not isinstance(description, str):
        description = ""

    metadata = {
        "title": script["title"][:100],

        "description": (
            description
            + "\n\n#Shorts #FutureTech #Technology"
        ),

        "tags": tags,

        "categoryId": "28",

        "fact_note": script.get(
            "fact_note",
            ""
        ),

        "topic": topic,

        "duration_seconds": round(
            seconds,
            2
        ),

        "language": "hi",

        "subtitle_language": "en"
    }

    metadata_file = OUT / "metadata.json"

    save_json(
        metadata_file,
        metadata
    )

    # STEP 12: Final result

    print("\n================================")
    print("FUTURE TECH VISION")
    print("VIDEO CREATED SUCCESSFULLY")
    print("================================")

    print(
        "\nTopic:",
        topic
    )

    print(
        "Title:",
        metadata["title"]
    )

    print(
        "Video:",
        video
    )

    print(
        "Duration:",
        round(seconds, 2),
        "seconds"
    )

    print(
        "Thumbnail:",
        thumb
    )

    print(
        "Metadata:",
        metadata_file
    )

    print("\n================================")


if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        print(
            "\nVIDEO GENERATION FAILED:",
            error,
            flush=True
        )

        sys.exit(1)
