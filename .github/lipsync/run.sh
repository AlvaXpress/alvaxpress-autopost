#!/usr/bin/env bash
# Free lip-sync test: the AI model in the latest preview reel says one Hindi line (Wav2Lip, CPU). Writes /tmp/ls.
set -e
mkdir -p /tmp/ls && cd /tmp/ls
curl -fsSL -o src.mp4 https://raw.githubusercontent.com/AlvaXpress/alvaxpress-autopost/reel-preview/reel.mp4
TEXT="${SAY:-Hi! Ye dekho, ye printed saree. Wedding season ke liye ekdum perfect. Abhi alvax dot in par shop karo.}"
python -m edge_tts --voice hi-IN-SwaraNeural --rate=+8% --text "$TEXT" --write-media voice.mp3
ffmpeg -v error -y -i voice.mp3 -ar 16000 -ac 1 voice.wav
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 voice.wav); echo "voice seconds $DUR"
# the face part of the reel, as long as the voice, 25 fps (what Wav2Lip expects)
ffmpeg -v error -y -i src.mp4 -t "$(python -c "print($DUR+0.3)")" -an -vf fps=25 -c:v libx264 -crf 16 in.mp4
cd /tmp/w2l
START=$(date +%s)
python inference.py --checkpoint_path checkpoints/wav2lip_gan.pth --face /tmp/ls/in.mp4 --audio /tmp/ls/voice.wav \
  --outfile /tmp/ls/lipsync.mp4 --pads 0 15 0 0 --face_det_batch_size 4 --wav2lip_batch_size 64 2>&1 | grep -v "it/s\]" | tail -20
echo "seconds taken $(( $(date +%s) - START ))" | tee /tmp/ls/time.txt
cd /tmp/ls
for t in 1 3 5; do ffmpeg -v error -y -ss $t -i lipsync.mp4 -frames:v 1 -vf "crop=iw/2:ih/4:iw/4:ih/8,scale=360:-1" c$t.jpg; done
ffmpeg -v error -y -i c1.jpg -i c3.jpg -i c5.jpg -filter_complex hstack=3 sheet.jpg
