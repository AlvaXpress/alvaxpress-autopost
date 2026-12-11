# Makes candidate studio-room backgrounds (no people) with the free FLUX.1-schnell Space, for the wearing reels.
import os, shutil
from gradio_client import Client
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
prompt = ('empty modern dressing room interior, no people, a wall of beige vertical wooden slat panels on the left with warm sunlight '
          'streaming through making diagonal light stripes, a tall rectangular floor mirror leaning on a soft grey wall on the right, '
          'a small white shelf with a white vase of pink tulips, glossy light grey polished floor, soft warm natural light, '
          'clean minimal aesthetic, photorealistic, eye level camera, full height of the room visible, 8k, sharp')
c = Client('black-forest-labs/FLUX.1-schnell', verbose=False, **TK)
for seed in [11, 23, 37]:
    try:
        r = c.predict(prompt=prompt, seed=seed, randomize_seed=False, width=768, height=1344, num_inference_steps=4, api_name='/infer')
        src = r[0] if isinstance(r, (list, tuple)) else r; src = src.get('path') if isinstance(src, dict) else src
        shutil.copy(src, os.path.join(OUT, f'room_{seed}.png')); print('ok', seed, flush=True)
    except Exception as e: print('failed', seed, str(e)[:200], flush=True)
