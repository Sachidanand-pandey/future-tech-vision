# Custom Voice Sample

Drop a clean 10–30 second recording of **your own voice** in this folder named:

- `my_voice.wav` (recommended) or `my_voice.mp3` / `my_voice.m4a`

Tips for best cloning quality:
- Speak naturally in English in a quiet room with no background music or echo.
- 10–30 seconds of clear speech works best.

Once committed and pushed to GitHub, the workflow will automatically detect `voice/my_voice.*` and clone your voice for every daily Short.

*(Alternatively, for faster ~2s cloud cloning without uploading an audio file, set `ELEVENLABS_API_KEY` + `ELEVENLABS_VOICE_ID` or `FISH_AUDIO_API_KEY` + `FISH_AUDIO_REFERENCE_ID` in GitHub Secrets.)*
