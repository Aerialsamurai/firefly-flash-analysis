"""Work out image-processing settings for one video by looking at a sample of its frames."""
import cv2, numpy as np
from scipy import ndimage
from .utils import odd
from .glossary import SETTING_HELP

DEFAULTS = dict(min_area=2, max_area=150, intensity_thresh=50, brightness_offset=-2, block_size=21,
                link_dist=12, merge_frames=2, mask_static=True, static_level=60)


def probe(video, n=40, max_seconds=None):
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if max_seconds: total = min(total, int(max_seconds * fps))
    idx = np.linspace(0, max(total - 1, 0), min(n, max(total, 1))).astype(int)
    frames = []
    for i in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i)); ok, f = cap.read()
        if ok: frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    cap.release()
    return dict(frames=frames, fps=fps, total=total, w=w, h=h)


def auto_tune(video, max_seconds=None):
    """Return (params, reasons). Every value has a plain reason, which goes into the Settings sheet."""
    p = dict(DEFAULTS); why = {}
    pr = probe(video, max_seconds=max_seconds)
    fr = pr["frames"]
    if not fr:
        return p, {k: "default (could not read frames)" for k in p}, pr
    # scene noise and background from the frames
    bg = float(np.median([np.median(f) for f in fr]))
    noise_l, areas, peaks = [], [], []
    for f in fr:
        g = cv2.GaussianBlur(f, (5, 5), 0).astype(np.float32)
        loc = cv2.blur(g, (31, 31))
        d = g - loc
        noise_l.append(1.4826 * np.median(np.abs(d - np.median(d))))
    noise = max(float(np.median(noise_l)), 0.5)
    thr = max(6.0, 5 * noise)                       # a pixel this far above its surroundings is "probably a flash"
    for f in fr:
        g = cv2.GaussianBlur(f, (5, 5), 0).astype(np.float32)
        d = g - cv2.blur(g, (31, 31))
        m = (d > thr).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        a = st[1:, cv2.CC_STAT_AREA]
        keep = np.nonzero((a >= 2) & (a <= 3000))[0] + 1
        if len(keep):  # brightest pixel of every kept spot in one pass, not one full-frame scan per spot
            areas.extend(st[keep, cv2.CC_STAT_AREA].tolist())
            peaks.extend(np.atleast_1d(ndimage.maximum(g, lab, keep)).tolist())
    areas = np.array(areas); peaks = np.array(peaks)
    if len(areas) >= 30:
        a_med = float(np.median(areas))
        p["min_area"] = max(2, int(np.percentile(areas, 5) * 0.7))
        p["max_area"] = int(min(max(np.percentile(areas, 98) * 1.5, 40), 800))
        why["min_area"] = f"5th percentile of {len(areas)} candidate spots seen in {len(fr)} sampled frames, a little lower"
        why["max_area"] = f"98th percentile of candidate spot sizes, x1.5 (median spot is {a_med:.0f} px)"
        # intensity: Otsu split of candidate peak brightness, kept between sensible limits
        pk = np.clip(peaks, 0, 255).astype(np.uint8).reshape(-1, 1)
        otsu, _ = cv2.threshold(pk, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        lo = bg + 6 * noise
        p["intensity_thresh"] = int(np.clip(min(otsu, np.percentile(peaks, 60)), max(lo, 25), 140))
        why["intensity_thresh"] = (f"Otsu split of candidate brightness (dim noise vs real flashes), at least background "
                                   f"{bg:.0f} + 6 x noise {noise:.1f}")
        p["block_size"] = int(np.clip(odd(6 * np.sqrt(a_med)), 15, 51))
        why["block_size"] = f"about 6 x the width of a typical firefly (median spot {a_med:.0f} px)"
    else:
        p["intensity_thresh"] = int(np.clip(bg + 6 * noise, 25, 100))
        why["min_area"] = why["max_area"] = why["block_size"] = "default, too few candidate spots in the sample to measure"
        why["intensity_thresh"] = f"few flashes in the sample; background {bg:.0f} + 6 x noise {noise:.1f}"
    p["brightness_offset"] = -int(np.clip(round(noise * 1.2), 2, 6))
    why["brightness_offset"] = f"1.2 x measured pixel noise ({noise:.1f}), between 2 and 6"
    # link distance scales with picture size and speed of movement: 0.3% of the width, min 6 px
    p["link_dist"] = int(max(6, round(0.003 * pr["w"])))
    why["link_dist"] = f"0.3% of the picture width ({pr['w']} px)"
    p["merge_frames"] = 2 if pr["fps"] <= 35 else 3 if pr["fps"] <= 70 else 5
    why["merge_frames"] = f"about 80 ms at {pr['fps']:.2f} fps"
    # static lights: only mask if some pixels are persistently bright
    stack = np.stack(fr); q = np.quantile(stack, 0.1, axis=0)
    level = int(max(60, min(200, bg + 8 * noise + 20)))
    p["static_level"] = level
    n_static = int((q >= level).sum())
    p["mask_static"] = bool(n_static > 0)
    why["mask_static"] = f"{n_static} pixels stayed brighter than {level} in 90% of the sampled frames (lamps/stars/LEDs)" if n_static else "no always-lit pixels found"
    why["static_level"] = "brightness above which an always-lit pixel is treated as a static light"
    why["link_dist"] += "; " + SETTING_HELP["link_dist"][:0]
    return p, why, pr
