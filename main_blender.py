import json, os, sys, subprocess
from pathlib import Path
from dotenv import load_dotenv
from config import OUT
from topic_generator import next_topic
from script_generator import make_script
from audio_generator import make_voice
from subtitle_generator import make_srt
from video_editor import render, get_duration
from thumbnail_generator import create_thumbnail

ROOT=Path(__file__).resolve().parent
BLENDER_SCRIPT=ROOT/'blender_render_scenes.py'

def extract_frame(path):
    out=OUT/'thumbnail_frame.jpg'
    r=subprocess.run(['ffmpeg','-y','-i',str(path),'-frames:v','1','-q:v','2',str(out)],capture_output=True,text=True)
    if r.returncode or not out.exists(): raise RuntimeError('Thumbnail frame extraction failed: '+r.stderr[-1200:])
    return out

def main():
    load_dotenv(); OUT.mkdir(parents=True,exist_ok=True)
    exe=os.getenv('BLENDER_EXE','blender')
    topic=next_topic(); print('Today topic:',topic)
    script=make_script(topic)
    script_path=OUT/'script.json'
    script_path.write_text(json.dumps({'topic':topic,**script},ensure_ascii=False,indent=2),encoding='utf-8')
    clips_dir=OUT/'blender_clips'; clips_dir.mkdir(parents=True,exist_ok=True)
    for old in clips_dir.glob('scene_*.mp4'): old.unlink()
    cmd=[exe,'-b','-t','2','-P',str(BLENDER_SCRIPT),'--',str(script_path),str(clips_dir)]
    print('Rendering five new procedural 3D clips with Blender...')
    result=subprocess.run(cmd,cwd=str(ROOT))
    if result.returncode: raise RuntimeError('Blender failed. Check BLENDER_EXE and graphics drivers.')
    clips=sorted(clips_dir.glob('scene_*.mp4'))
    if len(clips)!=5: raise RuntimeError(f'Expected five fresh clips, found {len(clips)}')
    audio=make_voice(script['narration_hi'])
    subtitles=make_srt([s['caption_en'] for s in script['scenes']],get_duration(audio))
    video,seconds=render(clips,audio,subtitles)
    thumb=create_thumbnail(extract_frame(clips[0]),script['title'])
    metadata={'title':script['title'][:100],'description':script.get('description','')+'\n\n#Shorts #FutureTech #Technology','tags':script.get('tags',[])+['Shorts','Future Tech'],'categoryId':'28','fact_note':script.get('fact_note',''),'duration_seconds':round(seconds,2),'language':'hi','subtitle_language':'en'}
    (OUT/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    print('VIDEO CREATED:',video,'Duration:',round(seconds,1),'seconds')
    print('Thumbnail:',thumb)
if __name__=='__main__':
    try: main()
    except Exception as e: print('VIDEO GENERATION FAILED:',e); sys.exit(1)
