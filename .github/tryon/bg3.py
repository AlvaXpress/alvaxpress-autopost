# Clean fashion-shoot room: open floor with a round jute rug, NO furniture in the middle (so the model clearly stands on the rug).
import os, subprocess, sys, shutil
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
prompt = ('photo of an empty fashion photoshoot set in an elegant room, no people, wide open empty wooden herringbone floor, a large round natural jute rug lying flat in the centre foreground with nothing on it, '
          'white classic panelled wall, tall arched antique gold floor mirror leaning against the back wall, large green palm plants in white and gold pots on the far left and far right sides, '
          'small crystal chandelier, warm soft daylight from a side window, minimal, no furniture in the centre, photorealistic, eye level, wide shot, sharp, high detail')
neg = 'people, person, table, coffee table, sofa, chair, stool, ottoman, furniture in the centre, text, watermark, blurry, distorted, cartoon, clutter'
try:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'gradio_client', 'pillow'], check=True)
    from PIL import Image
    from gradio_client import Client
    tk = {'token': os.environ['HF_TOKEN']} if os.environ.get('HF_TOKEN') else {}
    for seed in [4, 12]:
        r = Client('black-forest-labs/FLUX.1-schnell', verbose=False, **tk).predict(prompt=prompt + ', ' + 'nothing in the middle of the rug', seed=seed, randomize_seed=False, width=768, height=1344, num_inference_steps=4, api_name='/infer')
        Image.open(r[0] if isinstance(r, (list, tuple)) else r).convert('RGB').save(os.path.join(OUT, f'flux_{seed}.png')); print('flux ok', seed, flush=True)
except Exception as e: print('flux failed', str(e)[:200], flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers', 'transformers', 'accelerate'], check=True)
import torch
from diffusers import AutoPipelineForText2Image
torch.set_num_threads(os.cpu_count() or 4)
pipe = AutoPipelineForText2Image.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None)
for seed in [6, 19]:
    im = pipe(prompt=prompt, negative_prompt=neg, width=576, height=1024, num_inference_steps=24, guidance_scale=7, generator=torch.Generator().manual_seed(seed)).images[0]
    im.save(os.path.join(OUT, f'room3_{seed}.png')); print('ok', seed, flush=True)
