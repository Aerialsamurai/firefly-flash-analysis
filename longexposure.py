"""Long exposure picture: every pixel keeps its brightest moment, drawn in warm yellow."""
import cv2, numpy as np


def long_exposure(video, out_jpg, seconds=60, stride=1, max_seconds=None, auto=True, strength=None):
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n = int(min(seconds, max_seconds or seconds) * fps)
    M = None; base = None; k = 0
    while k < n:
        ok, f = cap.read()
        if not ok: break
        if k % stride == 0:
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            if M is None: M = g.copy(); base = f.astype(np.float32)
            else: np.maximum(M, g, out=M); base += f
        k += 1
    cap.release()
    if M is None: raise RuntimeError("no frames")
    scene = (base / max(k // stride, 1)).astype(np.float32)
    m = M.astype(np.float32); bg = cv2.GaussianBlur(m, (0, 0), 25)
    d = m - bg
    # adapt to this video: how strong the brightest 0.05% of pixels are decides the contrast range
    hi = float(np.percentile(d, 99.95)) if auto else 70.0
    lo = float(np.percentile(d, 97)) if auto else 8.0
    lo = max(lo, 4.0); hi = max(hi, lo + 20)
    if strength: hi = hi / strength
    mask = np.clip((d - lo) / (hi - lo), 0, 1)
    glow = np.clip(cv2.GaussianBlur(mask, (0, 0), 9) * 0.55 + cv2.GaussianBlur(mask, (0, 0), 3) * 0.5, 0, 1)
    core = np.clip((mask - 0.75) * 4, 0, 1)
    warm = np.array([60, 185, 255], np.float32)
    img = scene * 0.25 + glow[..., None] * warm
    img = img + core[..., None] * np.array([190, 235, 255], np.float32) * 0.6
    cv2.imwrite(str(out_jpg), np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    return dict(frames_used=k, contrast_low=lo, contrast_high=hi)
