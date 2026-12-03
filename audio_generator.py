import asyncio
import os
import time
from pathlib import Path

import edge_tts
from dotenv import load_dotenv

from config import OUT

load_dotenv()

PRIMARY_VOICE = os.getenv("EDGE_TTS_VOICE", "hi-IN-MadhurNeural")

BACKUP_VOICES = [
    "hi-IN-SwaraNeural",
]

VOICE_RATE = os.getenv("EDGE_TTS_RATE", "+0%")
MAX_ATTEMPTS = 3


async def create_audio(text, path, voice):
    communicate = edge_tts.Communicate(text, voice, rate=VOICE_RATE)
    await communicate.save(str(path))


def make_voice(text):
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("Hindi narration text is empty.")

    OUT.mkdir(parents=True, exist_ok=True)

    path = OUT / "narration_hi.mp3"
    temporary_path = OUT / "narration_hi_temp.mp3"

    voices = [PRIMARY_VOICE] + [v for v in BACKUP_VOICES if v != PRIMARY_VOICE]

    for voice in voices:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(
                f"\nGenerating Hindi narration: {voice} "
                f"(Attempt {attempt}/{MAX_ATTEMPTS})",
                flush=True,
            )
            try:
                if temporary_path.exists():
                    temporary_path.unlink()

                asyncio.run(create_audio(text, temporary_path, voice))

                if not temporary_path.exists() or temporary_path.stat().st_size < 1000:
                    raise RuntimeError("Generated audio is missing or too small.")

                if path.exists():
                    path.unlink()

                temporary_path.replace(path)

                print("\nHindi narration generated successfully!", flush=True)
                print("Voice used:", voice, flush=True)
                print("Audio file:", path, flush=True)
                print(
                    "Audio size:",
                    round(path.stat().st_size / 1024, 2),
                    "KB",
                    flush=True,
                )
                return path

            except Exception as error:
                print(f"Voice generation failed: {error}", flush=True)
                if temporary_path.exists():
                    temporary_path.unlink()
                if attempt < MAX_ATTEMPTS:
                    wait_time = 5 * attempt
                    print(f"Retrying in {wait_time} seconds...", flush=True)
                    time.sleep(wait_time)

    raise RuntimeError("Hindi narration failed with all available voices.")
