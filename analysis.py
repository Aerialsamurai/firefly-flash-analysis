import numpy as np
from scipy import signal, ndimage, stats


def gsmooth(x, sigma): return ndimage.gaussian_filter1d(np.asarray(x, float), max(sigma, 1e-6))


def per_frame(res):
    n = res["n_frames"]; det = res["det"]
    lit = np.bincount(det[:, 0].astype(int), minlength=n)[:n] if len(det) else np.zeros(n, int)
    new = np.bincount(det[res["onset"] == 1, 0].astype(int), minlength=n)[:n] if len(det) else np.zeros(n, int)
    br = np.full(n, np.nan)
    for f, v in res["bright"]:
        if int(f) < n: br[int(f)] = v
    return lit, new, br


def spectrum(lit, fps):
    if len(lit) < 32 or lit.std() == 0: return np.nan, np.nan
    f, p = signal.welch(lit - lit.mean(), fs=fps, nperseg=min(len(lit), int(fps * 20)))
    band = (f >= 0.2) & (f <= 8)
    if not band.any(): return np.nan, np.nan
    i = np.argmax(p[band]); return float(f[band][i]), float(p[band][i] / (np.median(p[band]) + 1e-12))


def bursts(lit, fps, period_hint=None, smooth_s=0.08, min_sep_s=0.15, prom=1.5):
    if period_hint and np.isfinite(period_hint):
        min_sep_s = max(min_sep_s, 0.55 * period_hint); smooth_s = max(smooth_s, 0.05 * period_hint)
    sig = gsmooth(lit, smooth_s * fps)
    mad = stats.median_abs_deviation(sig) or 1e-9
    pk, pr = signal.find_peaks(sig, prominence=prom * mad, distance=max(1, int(min_sep_s * fps)))
    if len(pk):
        w = signal.peak_widths(sig, pk, rel_height=0.5)[0] / fps
    else:
        w = np.array([])
    return sig, pk, w


def big_bursts(heights):
    """Split bursts into small/big if heights fall into two clearly separate groups."""
    h = np.asarray(heights, float)
    if len(h) < 6: return np.zeros(len(h), bool), "too few"
    thr = np.median(h); lo, hi = h[h <= thr], h[h > thr]
    for _ in range(20):
        lo, hi = h[h <= thr], h[h > thr]
        if len(lo) == 0 or len(hi) == 0: break
        thr = (lo.mean() + hi.mean()) / 2
    lo, hi = h[h <= thr], h[h > thr]
    if len(lo) < 3 or len(hi) < 3: return np.zeros(len(h), bool), "one size"
    sep = (hi.mean() - lo.mean()) / np.sqrt((lo.var() + hi.var()) / 2 + 1e-9)
    if sep >= 2.5 and len(hi) < len(lo) * 1.2: return h > thr, "two sizes"
    return np.zeros(len(h), bool), "one size"


def density_grid(det, w, h, bins=55):
    H, xe, ye = np.histogram2d(det[:, 1], det[:, 2], bins=[bins, max(1, int(round(bins * h / w)))],
                               range=[[0, w], [0, h]])
    return H.T.astype(int), xe[:-1], ye[:-1]


def flow(lit_det, fps, w, h, window_s=5, n=44):
    """Counts of lit fireflies per (strip, time slice) in the busiest `window_s` seconds."""
    det = lit_det
    if not len(det): return None
    t = det[:, 0] / fps; tmax = t.max()
    win = min(window_s, max(tmax, 1)); edges = np.arange(0, tmax + 1, 1.0)
    cnt, _ = np.histogram(t, bins=np.arange(0, tmax + win, 1.0) if tmax > win else [0, tmax + 1])
    k = int(win)
    if len(cnt) > k and k >= 1:
        cs = np.convolve(cnt, np.ones(k), "valid"); t0 = float(np.argmax(cs))
    else: t0 = 0.0
    sel = (t >= t0) & (t < t0 + win); d = det[sel]; tt = t[sel] - t0
    tb = np.linspace(0, win, n + 1)
    out = {}
    for key, col, size in (("x", 1, w), ("y", 2, h)):
        sb = np.linspace(0, size, n + 1)
        H, _, _ = np.histogram2d(d[:, col], tt, bins=[sb, tb])
        out[key] = (H, (sb[:-1] + sb[1:]) / 2, (tb[:-1] + tb[1:]) / 2)
    out["t0"] = t0; out["win"] = win
    return out


def analyse(res, params):
    fps, w, h = res["fps"], res["w"], res["h"]
    lit, new, br = per_frame(res)
    rhythm, strength = spectrum(lit, fps)
    period = 1 / rhythm if rhythm and np.isfinite(rhythm) and strength >= 5 else None
    sig, pk, wid = bursts(lit, fps, period)
    t = pk / fps; heights = sig[pk] if len(pk) else np.array([])
    isbig, kind = big_bursts(heights)
    gaps = np.diff(t) if len(t) > 1 else np.array([])
    gap_med = float(np.median(gaps)) if len(gaps) else np.nan
    big_gap = float(np.median(np.diff(t[isbig]))) if kind == "two sizes" and isbig.sum() > 1 else np.nan
    return dict(lit=lit, new=new, br=br, sig=sig, pk=pk, bt=t, bh=heights, bw=wid, isbig=isbig, kind=kind,
                gaps=gaps, gap_med=gap_med, big_gap=big_gap, rhythm=rhythm, strength=strength,
                density=density_grid(res["det"], w, h), flow=flow(res["det"], fps, w, h))
