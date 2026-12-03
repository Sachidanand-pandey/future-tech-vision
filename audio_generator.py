import asyncio
import os
import subprocess
import time
from pathlib import Path

import edge_tts
import requests
from dotenv import load_dotenv

from config import OUT, ROOT

load_dotenv()

PRIMARY_VOICE = os.getenv("EDGE_TTS_VOICE", "en-IN-PrabhatNeural")

BACKUP_VOICES = [
    "en-IN-NeerjaExpressiveNeural",
    "en-IN-NeerjaNeural",
]

VOICE_RATE = os.getenv("EDGE_TTS_RATE", "+0%")
MAX_ATTEMPTS = 3

VOICE_DIR = ROOT / "voice"
SUPPORTED_VOICE_EXTS = (".wav", ".mp3", ".m4a", ".ogg", ".flac")


def find_voice_sample():
    """Return path to custom voice sample if CUSTOM_VOICE_SAMPLE or voice/my_voice.* exists."""
    explicit = os.getenv("CUSTOM_VOICE_SAMPLE", "").strip()
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            raise FileNotFoundError(f"Configured CUSTOM_VOICE_SAMPLE not found: {path}")
        return path

    for ext in SUPPORTED_VOICE_EXTS:
        candidate = VOICE_DIR / f"my_voice{ext}"
        if candidate.exists() and candidate.stat().st_size > 1000:
            return candidate

    return None


def _finalize_audio(temporary_path: Path, target_path: Path, source_label: str) -> Path:
    if not temporary_path.exists() or temporary_path.stat().st_size < 1000:
        raise RuntimeError(f"Generated audio from {source_label} is missing or too small.")

    if target_path.exists():
        target_path.unlink()

    temporary_path.replace(target_path)

    print("\nEnglish narration generated successfully!", flush=True)
    print("Voice source:", source_label, flush=True)
    print("Audio file:", target_path, flush=True)
    print("Audio size:", round(target_path.stat().st_size / 1024, 2), "KB", flush=True)
    return target_path


def _generate_elevenlabs(text: str, path: Path, api_key: str, voice_id: str) -> Path:
    model_id = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.80,
        },
    }

    print(f"\nCloning your voice via ElevenLabs ({voice_id})...", flush=True)
    response = requests.post(url, headers=headers, json=payload, timeout=120)
    if response.status_code != 200:
        raise RuntimeError(
            f"ElevenLabs error {response.status_code}: {response.text[:1000]}"
        )

    temp = OUT / "narration_en_temp.mp3"
    temp.write_bytes(response.content)
    return _finalize_audio(temp, path, f"ElevenLabs ({voice_id})")


def _generate_fish_audio(text: str, path: Path, api_key: str, reference_id: str) -> Path:
    url = "https://api.fish.audio/v1/tts"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "text": text,
        "reference_id": reference_id,
        "format": "mp3",
    }

    print(f"\nCloning your voice via Fish Audio ({reference_id})...", flush=True)
    response = requests.post(url, headers=headers, json=payload, timeout=120)
    if response.status_code != 200:
        raise RuntimeError(
            f"Fish Audio error {response.status_code}: {response.text[:1000]}"
        )

    temp = OUT / "narration_en_temp.mp3"
    temp.write_bytes(response.content)
    return _finalize_audio(temp, path, f"Fish Audio ({reference_id})")


def _generate_xtts_clone(text: str, path: Path, sample_path: Path) -> Path:
    os.environ.setdefault("COQUI_TOS_AGREED", "1")
    os.environ.setdefault("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", "1")
    try:
        import torch
        from TTS.api import TTS
    except ImportError as exc:
        raise RuntimeError(
            f"Offline voice cloning import failed ({exc}). "
            "Requires 'coqui-tts[codec]', 'torch', 'torchaudio', and 'torchcodec'."
        ) from exc

    cpu_threads = max(1, os.cpu_count() or 4)
    torch.set_num_threads(cpu_threads)

    ref_wav = OUT / "voice_ref_22k.wav"
    temp_wav = OUT / "narration_en_temp.wav"
    temp_mp3 = OUT / "narration_en_temp.mp3"

    for old in (ref_wav, temp_wav, temp_mp3):
        if old.exists():
            old.unlink()

    # Normalize reference clip to mono 22.05kHz PCM WAV for clean XTTS conditioning.
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(sample_path),
            "-ac", "1", "-ar", "22050", "-t", "30",
            str(ref_wav),
        ],
        check=True,
    )

    print(f"\nCloning your voice offline with XTTS-v2 using {sample_path.name}...", flush=True)
    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cpu")
    tts.tts_to_file(
        text=text,
        file_path=str(temp_wav),
        speaker_wav=str(ref_wav),
        language=os.getenv("VOICE_CLONE_LANG", "en"),
        split_sentences=True,
    )

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(temp_wav),
            "-codec:a", "libmp3lame", "-b:a", "192k",
            str(temp_mp3),
        ],
        check=True,
    )

    for cleanup in (ref_wav, temp_wav):
        if cleanup.exists():
            cleanup.unlink()

    return _finalize_audio(temp_mp3, path, f"XTTS-v2 ({sample_path.name})")


async def create_audio(text, path, voice):
    communicate = edge_tts.Communicate(text, voice, rate=VOICE_RATE)
    await communicate.save(str(path))


def _generate_edge_tts(text: str, path: Path) -> Path:
    temporary_path = OUT / "narration_en_temp.mp3"
    voices = [PRIMARY_VOICE] + BACKUP_VOICES

    for voice in voices:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(
                f"\nGenerating English narration: {voice} "
                f"(Attempt {attempt}/{MAX_ATTEMPTS})",
                flush=True,
            )
            try:
                if temporary_path.exists():
                    temporary_path.unlink()

                asyncio.run(create_audio(text, temporary_path, voice))
                return _finalize_audio(temporary_path, path, f"Edge-TTS ({voice})")

            except Exception as error:
                print(f"Voice generation failed: {error}", flush=True)
                if temporary_path.exists():
                    temporary_path.unlink()
                if attempt < MAX_ATTEMPTS:
                    wait_time = 5 * attempt
                    print(f"Retrying in {wait_time} seconds...", flush=True)
                    time.sleep(wait_time)

    raise RuntimeError("English narration failed with all available voices.")


def make_voice(text):
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("English narration text is empty.")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "narration_en.mp3"

    el_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    el_voice = os.getenv("ELEVENLABS_VOICE_ID", "").strip()
    if el_key and el_voice:
        return _generate_elevenlabs(text, path, el_key, el_voice)

    fish_key = os.getenv("FISH_AUDIO_API_KEY", "").strip()
    fish_ref = os.getenv("FISH_AUDIO_REFERENCE_ID", "").strip()
    if fish_key and fish_ref:
        return _generate_fish_audio(text, path, fish_key, fish_ref)

    sample_path = find_voice_sample()
    if sample_path is not None:
        return _generate_xtts_clone(text, path, sample_path)

    return _generate_edge_tts(text, path)
