# Makes candidate studio-room backgrounds (no people) on the CPU with Dreamshaper 8 (CreativeML OpenRAIL-M), for the wearing reels.
import os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers', 'transformers', 'accelerate'], check=True)
import torch
from diffusers import AutoPipelineForText2Image
OUT = 'out'; os.makedirs(OUT, exist_ok=True); torch.set_num_threads(os.cpu_count() or 4)
prompt = ('photo of an empty modern dressing room, no people, beige vertical wooden slat wall panels on the left with warm sunlight '
          'making diagonal light stripes, a tall rectangular floor mirror leaning on a soft grey wall on the right, white vase with pink tulips on a small white shelf, '
          'glossy light grey polished floor, soft warm natural light, minimal, photorealistic, eye level, wide shot, sharp, high detail')
neg = 'people, person, woman, man, text, watermark, blurry, distorted, cartoon, clutter'
pipe = AutoPipelineForText2Image.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None)
for seed in [11, 23, 37]:
    im = pipe(prompt=prompt, negative_prompt=neg, width=576, height=1024, num_inference_steps=26, guidance_scale=6.5, generator=torch.Generator().manual_seed(seed)).images[0]
    im.save(os.path.join(OUT, f'room_{seed}.png')); print('ok', seed, flush=True)
