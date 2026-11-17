
import json
import sys
import subprocess

from pathlib import Path

from config import OUT
from topic_generator import next_topic
from script_generator import make_script
from audio_generator import make_voice
from subtitle_generator import make_srt
from video_editor import render, get_duration
from thumbnail_generator import create_thumbnail


PROJECT_DIR = Path(__file__).resolve().parent

CLIPS_DIR = PROJECT_DIR / "flow_clips"


def extract_thumbnail_frame(video_path):

    frame_path = OUT / "thumbnail_frame.jpg"

    OUT.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i", str(video_path),
            "-frames:v", "1",
            "-q:v", "2",
            str(frame_path)
        ],
        capture_output=True,
        text=True
    )

    if result.returncode != 0 or not frame_path.exists():

        raise RuntimeError(
            "Could not extract thumbnail frame: "
            + result.stderr[-1500:]
        )

    return frame_path


def main():

    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Select daily technology topic

    topic = next_topic()

    print("\nToday's topic:", topic)

    # 2. Generate Hindi narration and English subtitles

    script = make_script(topic)

    script_file = OUT / "script.json"

    script_file.write_text(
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

    # 3. Find downloaded cinematic video clips

    clips = sorted(CLIPS_DIR.glob("*.mp4"))

    if not clips:

        raise RuntimeError(
            "No MP4 videos found in flow_clips. "
            "Download a video clip and save it there."
        )

    print(
        f"\nFound {len(clips)} downloaded video clip(s)."
    )

    # 4. Generate Hindi narration

    print("\nGenerating Hindi voice narration...")

    audio = make_voice(
        script["narration_hi"]
    )

    # 5. Generate English subtitles

    print("\nGenerating English subtitles...")

    subtitles = make_srt(
        [
            scene["caption_en"]
            for scene in script["scenes"]
        ],
        get_duration(audio)
    )

    # 6. Render complete YouTube Short

    print("\nRendering final YouTube Short...")

    video, seconds = render(
        clips,
        audio,
        subtitles
    )

    # 7. Create thumbnail

    print("\nCreating thumbnail...")

    frame = extract_thumbnail_frame(clips[0])

    thumbnail = create_thumbnail(
        frame,
        script["title"]
    )

    # 8. Prepare YouTube metadata

    metadata = {

        "title": script["title"][:100],

        "description": (
            script.get("description", "")
            + "\n\n#Shorts #FutureTech #Technology"
        ),

        "tags": script.get("tags", [])
        + ["Shorts", "Future Tech"],

        "categoryId": "28",

        "fact_note": script.get("fact_note", ""),

        "duration_seconds": round(seconds, 2),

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

    print("\n================================")
    print("VIDEO CREATED SUCCESSFULLY!")
    print("================================")

    print("Video:", video)

    print("Duration:", round(seconds, 1), "seconds")

    print("Audio: Hindi")

    print("Subtitles: English")

    print("Thumbnail:", thumbnail)

    print("Metadata:", metadata_file)


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\nVIDEO GENERATION FAILED:")
        print(error)

        sys.exit(1)
