# Hides faces (eyes and mouth) with a soft, heavy blur, so wearing reels never show anyone's face.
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
HAAR = [cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml')]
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
    h, w = img.shape[:2]; k = max(31, (w // 12) | 1); soft = cv2.GaussianBlur(img, (k, k), 0); soft = cv2.GaussianBlur(soft, (k, k), 0)
    m = np.zeros((h, w), np.float32)
    for (x, y, fw, fh) in boxes:  # a generous oval: forehead to chin, ear to ear, so no eye or mouth shows
        cx, cy = x + fw / 2, y + fh * 0.45
        cv2.ellipse(m, (int(cx), int(cy)), (int(fw * 0.85), int(fh * 1.05)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(3, w / 150))[..., None]
    return (img * (1 - m) + soft * m).astype(np.uint8)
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
