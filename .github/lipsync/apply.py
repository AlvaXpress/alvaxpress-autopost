# Free lip-sync for the AI wearing reel (open-source Wav2Lip on GitHub's CPU, no paid service).
# Makes the AI model's mouth follow the voiceover during the wearing clips at the start of the reel.
# Fast: only a small square around the face is lip-synced, then put back into the full 1080x1920 frame.
# usage: python3 apply.py <project dir>   (replaces reel_v1.mp4 only if everything worked; otherwise leaves it)
import json, os, subprocess, sys, shutil
import cv2

proj = os.path.abspath(sys.argv[1]); W2L = os.environ.get('W2L_DIR', '/tmp/w2l')
reel, voice = os.path.join(proj, 'reel_v1.mp4'), os.path.join(proj, 'voice.wav')
work = os.path.join(proj, 'lipsync'); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
def run(*a): subprocess.run(list(a), check=True)
def log(*a): print('[lipsync]', *a, flush=True)

if not os.path.exists(os.path.join(W2L, 'checkpoints/wav2lip_gan.pth')): log('Wav2Lip not installed, skipped'); sys.exit(0)
script = json.load(open(os.path.join(proj, 'script.json'))); tim = json.load(open(os.path.join(proj, 'timings.json')))
S = 0.0  # lip-sync the first wearing scene (the AI model talking to camera), not the end card
for sc, tm in zip(script['scenes'], tim['scenes']):
    if sc.get('type') != 'wear': break
    S = tm['start'] + tm['duration']; break  # the first clip only: the second one zooms in, so the face moves
if S < 1: log('no wearing scene, skipped'); sys.exit(0)
S = round(S - 0.05, 2); log('lip-sync seconds', S)

# 1) find the face once (the AI clip moves only gently), make a generous square around it
seg = os.path.join(work, 'seg.mp4')
run('ffmpeg', '-v', 'error', '-y', '-i', reel, '-t', str(S), '-an', '-vf', 'fps=25', '-c:v', 'libx264', '-crf', '14', seg)
sys.path.insert(0, W2L); import numpy as np, face_detection  # Wav2Lip's own face finder (S3FD): reliable, unlike simple detectors
fa = face_detection.FaceAlignment(face_detection.LandmarksType._2D, flip_input=False, device='cpu')
cap = cv2.VideoCapture(seg); best = None; k = 0.5  # look at half size: faster, same answer
for i in (5, 30, 60):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, fr = cap.read()
    if not ok: break
    small = cv2.resize(fr, None, fx=k, fy=k)
    for d in fa.get_detections_for_batch(np.array([small[..., ::-1]])):
        if d is None: continue
        x1, y1, x2, y2 = [int(v / k) for v in d[:4]]; w, h = x2 - x1, y2 - y1
        if w >= 50 and 120 < x1 + w / 2 < 960 and (best is None or w * h > best[2] * best[3]): best = (x1, y1, w, h)
    if best: break
cap.release()
if best is None: log('no face found, skipped'); sys.exit(0)
x, y, w, h = best; side = int(max(w, h) * 2.6) // 2 * 2; side = min(side, 1080)
cx, cy = x + w // 2, y + int(h * 0.6)
X = max(0, min(1080 - side, cx - side // 2)) // 2 * 2; Y = max(0, min(1920 - side, cy - side // 2)) // 2 * 2
log('face', best, 'crop', side, X, Y)

# 2) lip-sync just that square with the voice of those seconds
crop, v16, out = os.path.join(work, 'crop.mp4'), os.path.join(work, 'v.wav'), os.path.join(work, 'crop_ls.mp4')
run('ffmpeg', '-v', 'error', '-y', '-i', seg, '-vf', f'crop={side}:{side}:{X}:{Y}', '-c:v', 'libx264', '-crf', '14', crop)
run('ffmpeg', '-v', 'error', '-y', '-i', voice, '-t', str(S), '-ar', '16000', '-ac', '1', v16)
os.makedirs(os.path.join(W2L, 'temp'), exist_ok=True)
base = [sys.executable, 'inference.py', '--checkpoint_path', 'checkpoints/wav2lip_gan.pth', '--face', crop, '--audio', v16,
        '--outfile', out, '--pads', '0', '12', '0', '0', '--face_det_batch_size', '8', '--wav2lip_batch_size', '64']
try: subprocess.run(base, cwd=W2L, check=True, timeout=1200)
except subprocess.CalledProcessError:  # the finder lost her face in a few frames (she moves): use a fixed box round the face instead
    bx0, by0 = x - X, y - Y; pad = int(0.15 * max(w, h))
    box = [max(0, by0 - pad), min(side, by0 + h + pad), max(0, bx0 - pad), min(side, bx0 + w + pad)]  # y1 y2 x1 x2
    log('face lost in some frames, trying a fixed face box', box)
    subprocess.run(base + ['--box'] + [str(v) for v in box], cwd=W2L, check=True, timeout=1200)

# 3) put the square back for those seconds, keep the reel's own sound (voice + music)
res = os.path.join(work, 'reel_ls.mp4')
run('ffmpeg', '-v', 'error', '-y', '-i', reel, '-i', out, '-filter_complex',
    f"[1:v]fps=30,setpts=PTS-STARTPTS[l];[0:v][l]overlay={X}:{Y}:eof_action=pass:enable='lt(t,{S})'[v]",
    '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-c:a', 'copy', res)
shutil.move(res, reel); log('done: the model now speaks the voiceover')
