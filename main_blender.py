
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


def extract_frame(path):

    out = OUT / "thumbnail_frame.jpg"

    result = subprocess.run(
        [
            "ffmpeg",
            "-y",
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

    if result.returncode or not out.exists():

        raise RuntimeError(
            "Thumbnail frame extraction failed: "
            + result.stderr[-1200:]
        )

    return out


def main():

    load_dotenv()

    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    exe = os.getenv(
        "BLENDER_EXE",
        "blender"
    )

    # STEP 1: Select topic

    topic = next_topic()

    print(
        "\nToday's topic:",
        topic,
        flush=True
    )

    # STEP 2: Generate AI script

    script = make_script(topic)

    print(
        "\nHindi script generated successfully!",
        flush=True
    )

    # STEP 3: Save script

    script_path = OUT / "script.json"

    script_path.write_text(
        json.dumps(
            {
                "topic": topic,
                **script
            },
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    # STEP 4: Generate Hindi narration BEFORE Blender

    print(
        "\nGenerating Hindi narration before 3D rendering...",
        flush=True
    )

    audio = make_voice(
        script["narration_hi"]
    )

    print(
        "\nHindi narration ready!",
        flush=True
    )

    # STEP 5: Prepare Blender output folder

    clips_dir = OUT / "blender_clips"

    clips_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    for old in clips_dir.glob("scene_*.mp4"):
        old.unlink()

    # STEP 6: Render five 3D scenes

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
        "\nRendering five new procedural 3D clips with Blender...",
        flush=True
    )

    result = subprocess.run(
        cmd,
        cwd=str(ROOT)
    )

    if result.returncode:

        raise RuntimeError(
            "Blender failed. Check BLENDER_EXE and rendering logs."
        )

    clips = sorted(
        clips_dir.glob("scene_*.mp4")
    )

    if len(clips) != 5:

        raise RuntimeError(
            f"Expected five fresh clips, found {len(clips)}"
        )

    print(
        "\nAll five 3D scenes rendered successfully!",
        flush=True
    )

    # STEP 7: Generate English subtitles

    subtitles = make_srt(
        [
            scene["caption_en"]
            for scene in script["scenes"]
        ],
        get_duration(audio)
    )

    print(
        "\nEnglish subtitles generated!",
        flush=True
    )

    # STEP 8: Combine 3D clips, narration and subtitles

    video, seconds = render(
        clips,
        audio,
        subtitles
    )

    # STEP 9: Generate thumbnail

    first_frame = extract_frame(
        clips[0]
    )

    thumb = create_thumbnail(
        first_frame,
        script["title"]
    )

    # STEP 10: Save YouTube metadata

    metadata = {
        "title": script["title"][:100],

        "description": (
            script.get("description", "")
            + "\n\n#Shorts #FutureTech #Technology"
        ),

        "tags": (
            script.get("tags", [])
            + ["Shorts", "Future Tech"]
        ),

        "categoryId": "28",

        "fact_note": script.get(
            "fact_note",
            ""
        ),

        "duration_seconds": round(
            seconds,
            2
        ),

        "language": "hi",

        "subtitle_language": "en"
    }

    metadata_file = OUT / "metadata.json"

    metadata_file.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    # STEP 11: Final result

    print("\n================================")
    print("FUTURE TECH VIDEO CREATED")
    print("================================")

    print(
        "VIDEO CREATED:",
        video
    )

    print(
        "Duration:",
        round(seconds, 1),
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


if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        print(
            "\nVIDEO GENERATION FAILED:",
            error
        )

        sys.exit(1)
