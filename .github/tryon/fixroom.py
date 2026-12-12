# Removes the coffee table from the fashion room so the model stands on an open rug (CPU inpainting, Dreamshaper 8, OpenRAIL-M).
import os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers', 'transformers', 'accelerate', 'pillow'], check=True)
import torch
from PIL import Image, ImageDraw, ImageFilter
from diffusers import StableDiffusionInpaintPipeline
OUT = 'out'; os.makedirs(OUT, exist_ok=True); torch.set_num_threads(os.cpu_count() or 4)
room = Image.open('.github/fashion/room.png').convert('RGB').resize((576, 1024))
mask = Image.new('L', room.size, 0); ImageDraw.Draw(mask).rounded_rectangle((180, 748, 420, 1004), 30, fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(4))
pipe = StableDiffusionInpaintPipeline.from_pretrained('Lykon/dreamshaper-8-inpainting', torch_dtype=torch.float32, safety_checker=None)
prompt = 'empty round beige jute rug on herringbone wooden floor, a light grey sofa against the white panelled wall behind, nothing on the rug, photorealistic interior, soft daylight, sharp'
neg = 'table, coffee table, vase, flowers, furniture on the rug, people, text, blurry, distorted'
for seed in [3, 8]:
    im = pipe(prompt=prompt, negative_prompt=neg, image=room, mask_image=mask, width=576, height=1024, num_inference_steps=30, guidance_scale=7, generator=torch.Generator().manual_seed(seed)).images[0]
    im.save(os.path.join(OUT, f'room_fixed_{seed}.png')); print('ok', seed, flush=True)
