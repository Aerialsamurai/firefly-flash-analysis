"""Find flashes in every frame. Based on the detector in github.com/pranshu1504/Firefly-Synchronization
(grayscale, blur, local adaptive threshold, small-blob filter) with onset linking added."""
import os, time, multiprocessing as mp
import cv2, numpy as np
from scipy.spatial import cKDTree


def static_mask(video, level, n=60, max_frames=None):
    cap = cv2.VideoCapture(str(video)); total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if max_frames: total = min(total, max_frames)
    idx = np.linspace(0, max(total - 1, 0), min(n, max(total, 1))).astype(int); fr = []
    for i in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i)); ok, f = cap.read()
        if ok: fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    cap.release()
    if not fr: return None
    m = (np.quantile(np.stack(fr), 0.1, axis=0) >= level).astype(np.uint8)
    return cv2.erode(cv2.dilate(m, np.ones((9, 9), np.uint8)), np.ones((5, 5), np.uint8)) if m.any() else None


def detect_frame(gray, P, mask=None):
    b = cv2.GaussianBlur(gray, (5, 5), 0)
    th = cv2.adaptiveThreshold(b, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY,
                               int(P["block_size"]), P["brightness_offset"])
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if mask is not None: th[mask > 0] = 0
    cs, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        a = cv2.contourArea(c)
        if P["min_area"] < a < P["max_area"]:
            M = cv2.moments(c)
            if M["m00"] == 0: continue
            x, y = M["m10"] / M["m00"], M["m01"] / M["m00"]
            v = int(b[min(int(y), b.shape[0] - 1), min(int(x), b.shape[1] - 1)])
            if v >= P["intensity_thresh"]: out.append((x, y, a, v))
    return out


def _chunk(args):
    video, f0, f1, P, mask, fps = args
    cap = cv2.VideoCapture(str(video)); cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    rows, bright = [], []
    for fi in range(f0, f1):
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        bright.append((fi, float(g.mean())))
        for x, y, a, v in detect_frame(g, P, mask): rows.append((fi, x, y, a, v))
    cap.release()
    return rows, bright


def run_detection(video, P, max_seconds=None, workers=None, log=print):
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0; total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
    if max_seconds: total = min(total, int(max_seconds * fps))
    mask = static_mask(video, P["static_level"], max_frames=total) if P.get("mask_static") else None
    if workers is None:  # 4K frames are large: keep memory use sensible
        workers = max(1, min(os.cpu_count() or 1, 4 if w * h > 4e6 else 8))
    step = max(60, total // (workers * 6) or 60)
    jobs = [(video, s, min(s + step, total), P, mask, fps) for s in range(0, total, step)]
    t0 = time.time(); rows, bright = [], []
    if workers == 1:
        res = map(_chunk, jobs)
    else:
        pool = mp.get_context("spawn" if os.name == "nt" else "fork").Pool(workers); res = pool.imap(_chunk, jobs)
    done = 0
    for r, b in res:
        rows += r; bright += b; done += 1
        log(f"    detection {done}/{len(jobs)} chunks  ({time.time()-t0:.0f}s)")
    if workers != 1: pool.close()
    det = np.array(rows, float).reshape(-1, 5)
    det = det[np.argsort(det[:, 0], kind="stable")] if len(det) else det
    br = np.array(sorted(bright)).reshape(-1, 2)
    n_frames = int(total)
    onset = mark_onsets(det, P["link_dist"], P["merge_frames"])
    return dict(det=det, onset=onset, bright=br, fps=fps, w=w, h=h, n_frames=n_frames)


def mark_onsets(det, dist, merge):
    """1 where a spot was not already lit within `dist` px during the previous `merge` frames."""
    on = np.ones(len(det), int)
    if not len(det): return on
    fr = det[:, 0].astype(int)
    starts = {f: i for i, f in enumerate(fr)}
    uniq, first = np.unique(fr, return_index=True); ends = np.append(first[1:], len(fr))
    rng = {int(u): (a, b) for u, a, b in zip(uniq, first, ends)}
    for f in uniq:
        a, b = rng[int(f)]
        prev = [rng[k] for k in range(int(f) - merge, int(f)) if k in rng]
        if not prev: continue
        pts = np.vstack([det[pa:pb, 1:3] for pa, pb in prev])
        d, _ = cKDTree(pts).query(det[a:b, 1:3])
        on[a:b] = (d > dist).astype(int)
    return on
