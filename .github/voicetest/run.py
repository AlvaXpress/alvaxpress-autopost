# Voice test round 4 (desmon 14 Dec 2026): every free Indian male voice that runs on GitHub, same confident Day 1 line,
# each with a numbered card, joined into one video. Posts nothing.
import asyncio, os, subprocess, sys, urllib.request
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'edge-tts', 'piper-tts'], check=False)
import edge_tts
HI = 'दोस्तों, आज है डे 1! मैंने एक चैलेंज लिया है, एक साल में अपना प्रॉफ़िटेबल क्लोदिंग बिज़नेस खड़ा करना। और ये है मेरी जर्नी! कौन सा कलर पसंद आया? कमेंट करो, और विज़िट करो alvax डॉट इन।'
EN = 'Dosto, aaj hai Day 1! Maine ek challenge liya hai, ek saal mein apna profitable clothing business khada karna. Aur yeh hai meri journey! Kaunsa colour pasand aaya? Comment karo, aur visit karo alvax dot in.'
E = [('Madhur - Hindi male', 'hi-IN-MadhurNeural', HI, '+3%', '-4Hz'), ('Prabhat - Indian English male', 'en-IN-PrabhatNeural', EN, '+3%', '+0Hz'),
     ('Prabhat - Indian English male, reading Hindi', 'en-IN-PrabhatNeural', HI, '+3%', '+0Hz'), ('Manohar - Marathi male, reading Hindi', 'mr-IN-ManoharNeural', HI, '+3%', '+0Hz'),
     ('Niranjan - Gujarati male', 'gu-IN-NiranjanNeural', EN, '+3%', '+0Hz'), ('Bashkar - Bengali male', 'bn-IN-BashkarNeural', EN, '+3%', '+0Hz'),
     ('Valluvar - Tamil male', 'ta-IN-ValluvarNeural', EN, '+3%', '+0Hz'), ('Mohan - Telugu male', 'te-IN-MohanNeural', EN, '+3%', '+0Hz'),
     ('Gagan - Kannada male', 'kn-IN-GaganNeural', EN, '+3%', '+0Hz'), ('Midhun - Malayalam male', 'ml-IN-MidhunNeural', EN, '+3%', '+0Hz'),
     ('Andrew - multilingual male, reading Hindi', 'en-US-AndrewMultilingualNeural', HI, '+3%', '+0Hz'), ('Brian - multilingual male, reading Hindi', 'en-US-BrianMultilingualNeural', HI, '+3%', '+0Hz')]
os.makedirs('out', exist_ok=True); F = '.github/fashion/fonts/Poppins-SemiBold.ttf'; parts = []; n = 0
def seg(label, wav):
    global n; n += 1; s = f'seg{n}.mp4'; txt = f'Voice {n}\n{label}'.replace(':', '')
    open(f'lab{n}.txt', 'w').write(txt)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x18121a:s=720x1280:r=30', '-i', wav, '-vf',
                    f"drawtext=fontfile={F}:textfile=lab{n}.txt:fontcolor=white:fontsize=40:x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=24",
                    '-af', 'apad=pad_dur=0.8', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ar', '44100', '-ac', '2', s], check=True)
    parts.append(s); os.replace(wav, f'out/voice{n}' + os.path.splitext(wav)[1]); print('ok', n, label)
for label, v, t, r, pt in E:
    try: asyncio.run(edge_tts.Communicate(t, v, rate=r, pitch=pt).save('tmp.mp3')); seg(label, 'tmp.mp3')
    except Exception as e: print('voice failed', v, e)
# Piper (free, offline) Hindi male voices
for nm in ('pratham', 'rohan'):
    try:
        base = f'https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/{nm}/medium/hi_IN-{nm}-medium.onnx'
        urllib.request.urlretrieve(base, 'v.onnx'); urllib.request.urlretrieve(base + '.json', 'v.onnx.json')
        subprocess.run([sys.executable, '-m', 'piper', '-m', 'v.onnx', '-f', 'tmp.wav'], input=HI.encode(), check=True)
        seg(f'Piper {nm} - Hindi male (offline)', 'tmp.wav')
    except Exception as e: print('piper failed', nm, e)
open('list.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'out/voice-test.mp4'], check=True)
