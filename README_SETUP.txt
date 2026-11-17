FUTURE TECH VISION - BLENDER STARTER

This is a procedural Blender animation starter, NOT a photorealistic AI video model.
It creates topic-family 3D scenes locally with no per-video API charge.
Your AMD Radeon Vega 8 / 10 GB RAM is limited, so render at low resolution and expect slow renders.

1. Install Blender for Windows: https://www.blender.org/download/
2. Find blender.exe. Example: C:\Program Files\Blender Foundation\Blender 4.5\blender.exe
3. Add to your project .env:
   BLENDER_EXE=C:\Program Files\Blender Foundation\Blender 4.5\blender.exe
   EDGE_TTS_VOICE=hi-IN-MadhurNeural
4. Copy blender_render_scenes.py and main_blender.py into your project root.
5. Keep your Hindi script_generator.py, audio_generator.py, subtitle_generator.py,
   video_editor.py and thumbnail_generator.py from the earlier setup.
6. Test: & "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --version
7. Run: python main_blender.py

The existing video_editor.py must support render(clips, audio, subtitles) where clips is a list of MP4 Paths.
If it does not, share its current contents before replacing it.

First render may be slow. If memory/driver errors occur, lower resolution_percentage to 40 and frames to 72.
Do not configure GitHub Actions for this local Blender render yet. A GitHub runner will not have your local Blender installation or GPU. Once local rendering works, use Windows Task Scheduler; the laptop must be on and awake at run time.
Keep YouTube uploads PRIVATE until you preview the output.
