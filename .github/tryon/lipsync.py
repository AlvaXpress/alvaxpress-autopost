# Free test (posts nothing): makes the AI model in the latest preview reel talk, lip-synced to a Hinglish voice,
# with a free LatentSync Hugging Face Space (LatentSync is Apache-2.0). Output: out/lipsync.mp4
import os, subprocess, shutil, urllib.request, asyncio
from gradio_client import Client, handle_file
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
def log(*a): print(*a, flush=True)
urllib.request.urlretrieve('https://raw.githubusercontent.com/AlvaXpress/alvaxpress-autopost/reel-preview/reel.mp4', 'src.mp4')
text = os.environ.get('SAY') or 'Hi! Ye dekho, ye organza printed saree. Wedding season ke liye ekdum perfect. Fabric itna soft hai, aur print kitna pyaara! Abhi alvax dot in par visit karo.'
import edge_tts
asyncio.run(edge_tts.Communicate(text, 'hi-IN-SwaraNeural', rate='+8%').save('voice.mp3'))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 'voice.mp3', '-ar', '16000', '-ac', '1', 'voice.wav'], check=True)
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'voice.wav']).decode().strip())
log('voice seconds', dur)
# the talking part: the first clip(s) of the reel, as long as the voice, at 25 fps (what the model expects)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 'src.mp4', '-t', f'{dur + 0.3:.2f}', '-an', '-vf', 'fps=25', '-c:v', 'libx264', '-crf', '16', 'in.mp4'], check=True)
ok = False
for space in ['LennyInTech/LatentSync', 'fffiloni/LatentSync']:
    try:
        c = Client(space, verbose=False, **TK)
        try: log(c.view_api(return_format='str', print_info=False)[:900])
        except Exception: pass
        r = None
        for args in [dict(input_video_path={'video': handle_file('in.mp4')}, input_audio_path=handle_file('voice.wav')), dict(input_video_path=handle_file('in.mp4'), input_audio_path=handle_file('voice.wav'))]:
            try: r = c.predict(**args, api_name='/generate_lip_sync_video'); break
            except Exception as e: log('  call failed', space, str(e)[:250])
        if r is None:
            try: r = c.predict(video_path={'video': handle_file('in.mp4'), 'subtitles': None}, audio_path=handle_file('voice.wav'), api_name='/main')
            except Exception as e: log('  /main failed', space, str(e)[:250])
        if r is None:
            try: r = c.predict({'video': handle_file('in.mp4')}, handle_file('voice.wav'), fn_index=0)
            except Exception as e: log('  fn0 failed', space, str(e)[:250])
        if r is None: continue
        v = r[0] if isinstance(r, (list, tuple)) else r
        if isinstance(v, dict): v = v.get('video') or v.get('path') or v
        if isinstance(v, dict): v = v.get('path')
        shutil.copy(v, os.path.join(OUT, 'lipsync.mp4')); log('Lip-sync OK from', space); ok = True; break
    except Exception as e:
        log('space failed', space, str(e)[:250])
shutil.copy('in.mp4', os.path.join(OUT, 'input.mp4'))
log('done', ok)
