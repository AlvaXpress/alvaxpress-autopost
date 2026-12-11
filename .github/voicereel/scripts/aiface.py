# Gives the catalogue model a new AI face of a person who does not exist (the outfit is never touched):
# finds the face, then repaints only the face oval with an open inpainting model (Dreamshaper 8 inpainting,
# CreativeML OpenRAIL-M licence, commercial use allowed), running on the CPU. usage: aiface.py in.jpg out.jpg [seed]
import os, sys, subprocess
src, dst = sys.argv[1], sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
try:
    import torch, diffusers  # noqa
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers', 'transformers', 'accelerate'], check=True)
import torch, cv2, numpy as np
from PIL import Image
from diffusers import AutoPipelineForInpainting
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import faceblur
img = cv2.imread(src); H, W = img.shape[:2]
fs = sorted(faceblur.faces(img), key=lambda b: -b[2] * b[3])
if not fs: print('no face found'); sys.exit(1)
x, y, fw, fh = fs[0]
# square crop around the head, 512 px for the model
cs = int(max(fw, fh) * 2.6); cx, cy = x + fw // 2, y + int(fh * 0.5)
x0, y0 = max(0, min(W - cs, cx - cs // 2)), max(0, min(H - cs, cy - cs // 2)); cs = min(cs, W - x0, H - y0)
crop = cv2.cvtColor(img[y0:y0 + cs, x0:x0 + cs], cv2.COLOR_BGR2RGB)
m = np.zeros((cs, cs), np.uint8)
cv2.ellipse(m, (cx - x0, int(y + fh * 0.52) - y0), (int(fw * 0.52), int(fh * 0.66)), 0, 0, 360, 255, -1)  # brows to chin; hair, ears, neck and clothes stay
pipe = AutoPipelineForInpainting.from_pretrained('Lykon/dreamshaper-8-inpainting', torch_dtype=torch.float32, safety_checker=None)
REF = os.environ.get('WEAR_FACE_REF', '')
if REF and os.path.exists(REF):  # the brand's own AI model face (IP-Adapter plus-face, Apache 2.0): the same person in every reel
    pipe.load_ip_adapter('h94/IP-Adapter', subfolder='models', weight_name='ip-adapter-plus-face_sd15.bin'); pipe.set_ip_adapter_scale(0.75)
    extra = {'ip_adapter_image': Image.open(REF).convert('RGB')}; print('Using model face', os.path.basename(REF))
else: extra = {}
torch.set_num_threads(os.cpu_count() or 4)
out = pipe(prompt=os.environ.get('WEAR_FACE_PROMPT') or 'photo of a beautiful young Indian woman, natural face, soft gentle smile, clear skin, sharp eyes, looking at the camera, fashion catalogue photo, high detail, realistic',
           negative_prompt='blurry, deformed, cartoon, painting, extra eyes, bad teeth, distorted face, makeup heavy, watermark, text',
           image=Image.fromarray(crop).resize((512, 512), Image.LANCZOS), mask_image=Image.fromarray(m).resize((512, 512)),
           num_inference_steps=28, guidance_scale=6.5, strength=1.0, generator=torch.Generator().manual_seed(seed), **extra).images[0]
new = cv2.cvtColor(np.array(out.resize((cs, cs), Image.LANCZOS)), cv2.COLOR_RGB2BGR)
mf = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), max(2, fw / 25))[..., None]  # soft edge so the new face blends in
img[y0:y0 + cs, x0:x0 + cs] = (img[y0:y0 + cs, x0:x0 + cs] * (1 - mf) + new * mf).astype(np.uint8)
cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, 96]); print('AI face done')
