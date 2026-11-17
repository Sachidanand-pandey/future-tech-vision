# Future Tech Shorts

A separate project. It does not change your Kya Bache repository.

## What it creates
- English AI narration using Edge TTS
- Hindi subtitles generated with Groq
- Five cinematic AI image scenes
- Vertical 1080x1920 MP4
- FFmpeg camera zoom, colour grading and subtitle rendering
- Thumbnail, metadata and YouTube upload
- Daily GitHub Actions workflow

## Important limitation
This first version animates the camera over still AI images. It does not create real character/object motion such as a robot walking or a car driving. Unlimited true text-to-video generation is not reliably available for free. Cloudflare image generation has quotas; the script stops on quota/auth errors and does not switch to paid services.

## Windows setup (PowerShell)
Install FFmpeg first and confirm `ffmpeg -version` and `ffprobe -version` work.
Extract this folder under Downloads, then run:

```powershell
cd "$HOME\Downloads\future_tech_shorts"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and add Groq and Cloudflare credentials. Never upload `.env` to GitHub.

Run a local test:
```powershell
python main.py
```

Output: `output\short.mp4`, `output\thumbnail.jpg`, `output\metadata.json`, `output\subtitles_hi.srt`.

## GitHub setup
Create a NEW repository for this project. Add these repository Actions secrets:
- GROQ_API_KEY
- CLOUDFLARE_API_TOKEN
- CLOUDFLARE_ACCOUNT_ID
- YOUTUBE_CLIENT_ID
- YOUTUBE_CLIENT_SECRET
- YOUTUBE_REFRESH_TOKEN

Push the project to the new repository. Go to Actions > Future Tech Daily Shorts > Run workflow.

The workflow uploads as PRIVATE initially. Review the first videos before changing the workflow's `YOUTUBE_PRIVACY` value to `public`.

GitHub schedules may start late. API quotas can change or run out. Check facts before publishing: AI-generated research and scripts are drafts, not verified sources. Label speculative concepts clearly and use only music/sound effects you have rights to use.
