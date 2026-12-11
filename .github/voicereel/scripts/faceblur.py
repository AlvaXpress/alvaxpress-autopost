# Makes every face a smooth blank (no eyes, no mouth), like a faceless fashion illustration, so wearing reels never show anyone's face.
# Uses OpenCV's YuNet face detector (downloaded once), with the built-in Haar detector as a backup.
import os, sys, glob, urllib.request
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, '..', 'projects', 'yunet.onnx')
def _yunet():
    try:
        if not os.path.exists(MODEL):
            os.makedirs(os.path.dirname(MODEL), exist_ok=True)
            urllib.request.urlretrieve('https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx', MODEL)
        return cv2.FaceDetectorYN.create(MODEL, '', (320, 320), 0.6, 0.3, 50)
    except Exception as e:
        print('YuNet not available, using Haar:', str(e)[:120]); return None
YN = _yunet()
print('OpenCV', getattr(cv2, '__version__', '?'))
try: HAAR = [cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml')]
except Exception as e: HAAR = []; print('Haar not available:', str(e)[:80])
def faces(img):
    h, w = img.shape[:2]; out = []
    if YN is not None:
        YN.setInputSize((w, h)); _, f = YN.detect(img)
        if f is not None: out += [tuple(map(int, r[:4])) for r in f]
    if not out:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        for c in HAAR:
            for (x, y, fw, fh) in c.detectMultiScale(g, 1.1, 6, minSize=(max(24, w // 30), max(24, w // 30))): out.append((x, y, fw, fh))
    return [b for b in out if b[2] > w * 0.025]
def blur(img, boxes):
    if not boxes: return img
    h, w = img.shape[:2]; out = img.astype(np.float32)
    for (x, y, fw, fh) in boxes:
        cx, cy, ax, ay = x + fw / 2, y + fh * 0.56, fw * 0.56, fh * 0.70  # brows to chin, cheek to cheek; hair stays
        x0, y0, x1, y1 = max(0, int(cx - ax * 1.6)), max(0, int(cy - ay * 1.6)), min(w, int(cx + ax * 1.6)), min(h, int(cy + ay * 1.6))
        if x1 - x0 < 8 or y1 - y0 < 8: continue
        crop = out[y0:y1, x0:x1]
        core = img[int(y + fh * 0.45):int(y + fh * 0.8), int(x + fw * 0.2):int(x + fw * 0.8)].reshape(-1, 3)
        skin = np.median(core, axis=0) if core.size else crop.reshape(-1, 3).mean(0)  # the face's own skin tone
        k = max(31, (int(fw) // 2) | 1); shade = cv2.GaussianBlur(crop, (k, k), 0)  # keeps soft light and shadow, no features
        fill = 0.85 * skin + 0.15 * shade
        m = np.zeros((y1 - y0, x1 - x0), np.float32)
        cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(ax), int(ay)), 0, 0, 360, 1.0, -1)
        m = cv2.GaussianBlur(m, (0, 0), max(2, fw / 30))[..., None]
        out[y0:y1, x0:x1] = crop * (1 - m) + fill * m
    return np.clip(out, 0, 255).astype(np.uint8)
def still(src, dst):
    img = cv2.imread(src); b = faces(img); print('faces in photo:', len(b)); cv2.imwrite(dst, blur(img, b), [cv2.IMWRITE_JPEG_QUALITY, 95]); return len(b)
def frames(d):
    fs = sorted(glob.glob(os.path.join(d, 'f_*.jpg'))); last, age, hits = [], 99, 0
    for f in fs:
        img = cv2.imread(f); b = faces(img)
        if b: last, age = b, 0; hits += 1
        else: age += 1
        use = b if b else (last if age <= 45 else [])  # hold the last face position for a moment when a frame misses it
        cv2.imwrite(f, blur(img, use), [cv2.IMWRITE_JPEG_QUALITY, 96])
    print('face found in', hits, 'of', len(fs), 'frames'); return hits, len(fs)
if __name__ == '__main__':
    if sys.argv[1] == 'still': still(sys.argv[2], sys.argv[3])
    else: frames(sys.argv[2])
