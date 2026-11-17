
import asyncio
import os
import time
import edge_tts

from dotenv import load_dotenv
from config import OUT

load_dotenv()

PRIMARY_VOICE = os.getenv(
    "EDGE_TTS_VOICE",
    "hi-IN-MadhurNeural"
)

BACKUP_VOICE = "hi-IN-SwaraNeural"


async def create_audio(text, path, voice):

    communicate = edge_tts.Communicate(
        text,
        voice,
        rate="+0%"
    )

    await communicate.save(str(path))


def make_voice(text):

    OUT.mkdir(parents=True, exist_ok=True)

    path = OUT / "narration_hi.mp3"

    voices = [PRIMARY_VOICE, BACKUP_VOICE]

    for voice in voices:

        for attempt in range(1, 4):

            print(
                f"Generating Hindi voice: {voice} "
                f"(Attempt {attempt}/3)",
                flush=True
            )

            try:

                if path.exists():
                    path.unlink()

                asyncio.run(
                    create_audio(text, path, voice)
                )

                if path.exists() and path.stat().st_size > 1000:

                    print(
                        "Hindi narration generated successfully!",
                        flush=True
                    )

                    print("Voice used:", voice)

                    return path

                raise RuntimeError(
                    "Audio file missing or too small."
                )

            except Exception as error:

                print(
                    f"Voice generation failed: {error}",
                    flush=True
                )

                if attempt < 3:
                    time.sleep(5 * attempt)

    raise RuntimeError(
        "Hindi narration failed with both voices after retries."
    )
