
import json
import os
import sys
import subprocess

from pathlib import Path
from dotenv import load_dotenv

from config import OUT
from topic_generator import next_topic
from script_generator import make_script
from audio_generator import make_voice
from subtitle_generator import make_srt
from video_editor import render, get_duration
from thumbnail_generator import create_thumbnail


ROOT = Path(__file__).resolve().parent
BLENDER_SCRIPT = ROOT / "blender_render_scenes.py"

SCENE_COUNT = 5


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
        "narration_en",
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
        not isinstance(script["narration_en"], str)
        or not script["narration_en"].strip()
    ):

        raise RuntimeError(
            "English narration is empty."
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
            "caption_hi" not in scene
            or not isinstance(scene["caption_hi"], str)
            or not scene["caption_hi"].strip()
        ):

            raise RuntimeError(
                f"Scene {index} has a missing or empty Hindi caption."
            )

        if (
            "narration_en" in scene
            and (
                not isinstance(scene["narration_en"], str)
                or not scene["narration_en"].strip()
            )
        ):

            raise RuntimeError(
                f"Scene {index} has invalid English narration."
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

    # STEP 1: Check Blender configuration

    exe = os.getenv(
        "BLENDER_EXE",
        "blender"
    )

    if not BLENDER_SCRIPT.exists():

        raise FileNotFoundError(
            f"Blender script not found: {BLENDER_SCRIPT}"
        )

    if exe != "blender" and not Path(exe).exists():

        raise FileNotFoundError(
            f"Blender executable not found: {exe}"
        )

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
        "\nGenerating English narration and Hindi captions...",
        flush=True
    )

    script = make_script(topic)

    validate_script(script)

    print(
        "\nGenerated title:",
        script["title"],
        flush=True
    )

    # STEP 4: Generate English narration

    print(
        "\nGenerating English voice narration...",
        flush=True
    )

    audio = Path(
        make_voice(script["narration_en"])
    )

    if not audio.exists():

        raise RuntimeError(
            f"English narration file not found: {audio}"
        )

    audio_duration = get_duration(audio)

    if audio_duration <= 0:

        raise RuntimeError(
            "Generated narration has an invalid duration."
        )

    print(
        f"\nEnglish narration ready: {audio_duration:.2f} seconds",
        flush=True
    )

    # STEP 5: Prepare Blender render data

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
        f"\nBlender target duration: {target_duration:.2f} seconds",
        flush=True
    )

    # STEP 6: Generate Hindi subtitles

    captions = [
        scene["caption_hi"]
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
            "Hindi subtitle file was not created."
        )

    print(
        "\nHindi subtitles ready!",
        flush=True
    )

    # STEP 7: Prepare clean Blender output folder

    clips_dir = OUT / "blender_clips"

    clips_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Remove old clips to prevent accidental reuse.

    for old in clips_dir.glob("scene_*.mp4"):

        old.unlink()

    # STEP 8: Render five fresh Blender scenes

    cmd = [
        exe,
        "-b",
        "-t",
        "2",
        "-P",
        str(BLENDER_SCRIPT),
        "--",
        str(script_path),
        str(clips_dir)
    ]

    print(
        "\nStarting Blender 3D scene rendering...",
        flush=True
    )

    print(
        "Target scenes:",
        SCENE_COUNT,
        flush=True
    )

    result = subprocess.run(
        cmd,
        cwd=str(ROOT)
    )

    if result.returncode != 0:

        raise RuntimeError(
            f"Blender rendering failed with exit code {result.returncode}."
        )

    # Verify all five newly generated clips.

    clips = sorted(
        clips_dir.glob("scene_*.mp4")
    )

    if len(clips) != SCENE_COUNT:

        raise RuntimeError(
            f"Expected {SCENE_COUNT} fresh Blender clips, "
            f"but found {len(clips)}."
        )

    for index, clip in enumerate(clips, start=1):

        if clip.stat().st_size < 1000:

            raise RuntimeError(
                f"Blender scene {index} is empty or invalid."
            )

    print(
        "\nAll five Blender scenes rendered successfully!",
        flush=True
    )

    # STEP 9: Combine scenes, voice and subtitles

    print(
        "\nCreating final vertical video...",
        flush=True
    )

    video, seconds = render(
        clips,
        audio,
        subtitles
    )

    if not Path(video).exists():

        raise RuntimeError(
            "Final video was not created."
        )

    # STEP 10: Generate thumbnail

    print(
        "\nCreating video thumbnail...",
        flush=True
    )

    first_frame = extract_frame(
        clips[0]
    )

    thumb = create_thumbnail(
        first_frame,
        script["title"]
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

        "language": "en",

        "subtitle_language": "hi"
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
