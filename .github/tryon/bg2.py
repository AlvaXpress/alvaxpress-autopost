# Makes candidate studio-room backgrounds (no people) on the CPU with Dreamshaper 8 (CreativeML OpenRAIL-M), for the wearing reels.
import os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers', 'transformers', 'accelerate'], check=True)
import torch
from diffusers import AutoPipelineForText2Image
OUT = 'out'; os.makedirs(OUT, exist_ok=True); torch.set_num_threads(os.cpu_count() or 4)
prompt = ('photo of an empty elegant boutique living room, no people, full room visible down to the floor, large round natural jute rug on light wooden floor in the centre foreground, '
          'tall arched antique gold floor mirror leaning on the left wall, big green palm plant in a white pot on the left, small round marble side table with gold legs on the right, '
          'soft warm grey plain wall, warm natural daylight, soft shadows, interior design magazine, photorealistic, camera at chest height looking slightly down, wide shot, sharp, high detail')
neg = 'people, person, woman, man, text, watermark, blurry, distorted, cartoon, clutter'
pipe = AutoPipelineForText2Image.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None)
for seed in [5, 17, 29, 41]:
    im = pipe(prompt=prompt, negative_prompt=neg, width=576, height=1024, num_inference_steps=26, guidance_scale=6.5, generator=torch.Generator().manual_seed(seed)).images[0]
    im.save(os.path.join(OUT, f'room_{seed}.png')); print('ok', seed, flush=True)
