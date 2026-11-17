
import asyncio
import os

import edge_tts
from dotenv import load_dotenv

from config import OUT


load_dotenv()

# Natural Hindi male voice
VOICE = os.getenv(
    "EDGE_TTS_VOICE",
    "hi-IN-MadhurNeural"
)


async def create_audio(text, path):

    communicate = edge_tts.Communicate(
        text,
        VOICE,
        rate="+0%"
    )

    await communicate.save(str(path))


def make_voice(text):

    path = OUT / "narration_hi.mp3"

    OUT.mkdir(parents=True, exist_ok=True)

    print("Hindi voice:", VOICE)

    try:
        asyncio.run(create_audio(text, path))

    except Exception as error:
        raise RuntimeError(
            f"Hindi voice generation failed: {error}"
        )

    if not path.exists() or path.stat().st_size < 1000:
        raise RuntimeError(
            "Hindi voice generation failed or audio is empty."
        )

    print("Hindi narration generated successfully!")

    return path
