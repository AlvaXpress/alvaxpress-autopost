# Voice test for the challenge reel (desmon, 14 Dec 2026): the same diary-style Day 1 line in 4 free voices,
# joined into one video with a "Voice N" card before each, so desmon can pick one by ear. Posts nothing.
import asyncio, os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'edge-tts'], check=True)
import edge_tts
HI = 'दोस्तों, आज Day 1 है! मैंने एक challenge लिया है, एक साल में अपना profitable clothing business खड़ा करना। हर दिन एक नया product, और आज का product है ये खूबसूरत लहंगा। चलो देखते हैं!'
EN = 'Dosto, aaj Day 1 hai! Maine ek challenge liya hai, ek saal mein apna profitable clothing business khada karna. Har din ek naya product, aur aaj ka product hai yeh khoobsurat lehenga. Chalo dekhte hain!'
# round 3 (desmon 14 Dec): strong, confident male voice, deeper and steadier than round 2's light Madhur
HI = 'दोस्तों, आज है डे 1! मैंने एक चैलेंज लिया है, एक साल में अपना प्रॉफ़िटेबल क्लोदिंग बिज़नेस खड़ा करना। और ये है मेरी जर्नी! तो आज का प्रोडक्ट है ये खूबसूरत लहंगा। कौन सा कलर पसंद आया? कमेंट करो! इंस्टाग्राम पर फ़ॉलो करो, और विज़िट करो alvax डॉट इन।'
V = [('A - strong confident male (Madhur)', 'hi-IN-MadhurNeural', HI, '+3%', '-4Hz'), ('B - deeper and slower male (Madhur)', 'hi-IN-MadhurNeural', HI, '+0%', '-12Hz')]
os.makedirs('out', exist_ok=True); F = '.github/fashion/fonts/Poppins-SemiBold.ttf'; parts = []
for i, (label, v, t, r, pt) in enumerate(V, 1):
    mp3 = f'out/voice{i}.mp3'
    try: asyncio.run(edge_tts.Communicate(t, v, rate=r, pitch=pt).save(mp3))
    except Exception as e: print('voice failed', v, e); continue
    seg = f'seg{i}.mp4'; txt = label.replace(' - ', ' ').replace(':', '')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x18121a:s=720x1280:r=30', '-i', mp3, '-vf',
                    f"drawtext=fontfile={F}:text='{txt}':fontcolor=white:fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=18",
                    '-af', 'apad=pad_dur=0.8', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ar', '44100', '-ac', '2', seg], check=True)
    parts.append(seg)
open('list.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'out/voice-test.mp4'], check=True)
print('done', parts)
