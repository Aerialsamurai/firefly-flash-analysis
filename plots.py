"""Draw the five graphs from a per-video workbook (no video needed)."""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from scipy import ndimage

INK, MUT, ACC, ACC2, BIG = "#1f2933", "#7b8794", "#2f6f9f", "#c1672d", "#6b3fa0"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": MUT, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUT, "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False})


def _kv(x, sheet="Summary"):
    d = pd.read_excel(x, sheet_name=sheet); return dict(zip(d["measure"], d["value"]))


def _grid(x, sheet):
    d = pd.read_excel(x, sheet_name=sheet, index_col=0); return d.values.astype(float), d.index.values.astype(float), d.columns.values.astype(float)


def make_plots(xlsx, outdir=None, dpi=150, tag=None):
    xlsx = str(xlsx); outdir = outdir or os.path.dirname(xlsx) or "."; os.makedirs(outdir, exist_ok=True)
    S = _kv(xlsx); from .utils import slug; tag = tag or slug(os.path.splitext(os.path.basename(S["video"]))[0])
    W, Hh = S["width_px"], S["height_px"]; out = []
    loc = pd.read_excel(xlsx, sheet_name="Locations")
    # 1 locations
    f, ax = plt.subplots(figsize=(7, 7 * Hh / W + 0.6))
    ax.scatter(loc.x, loc.y, s=1.2, c=ACC, alpha=0.35, linewidths=0); ax.set_xlim(0, W); ax.set_ylim(Hh, 0)
    ax.set_aspect("equal"); ax.set_title("1. Where the flashes happened"); ax.set_xlabel("x (pixels)"); ax.set_ylabel("y (pixels)")
    out.append(_save(f, outdir, tag, "1_locations", dpi))
    # 2 density
    D, ys, xs = _grid(xlsx, "Density"); D = np.where(D <= 0, np.nan, D)
    f, ax = plt.subplots(figsize=(7, 7 * Hh / W + 0.6))
    im = ax.imshow(D, extent=[0, W, Hh, 0], cmap="magma", norm=LogNorm(vmin=1, vmax=np.nanmax(D) if np.isfinite(D).any() else 2), aspect="equal")
    ax.set_title("2. Flash density"); plt.colorbar(im, ax=ax, label="flashes per square", shrink=0.8)
    out.append(_save(f, outdir, tag, "2_density", dpi))
    # 3 over time
    pf = pd.read_excel(xlsx, sheet_name="Per frame"); bu = pd.read_excel(xlsx, sheet_name="Bursts")
    m = pf.time_s <= 15
    f, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(pf.time_s[m], pf.lit[m], color=MUT, lw=0.7, alpha=0.8, label="each frame")
    ax.plot(pf.time_s[m], pf.lit_smoothed[m], color=ACC, lw=1.8, label="smoothed")
    b = bu[bu.time_s <= 15]
    if len(b):
        yy = np.interp(b.time_s, pf.time_s, pf.lit_smoothed)
        ax.scatter(b.time_s, yy * 1.05 + 0.5, marker="v", color=ACC2, s=40, label="bursts", zorder=3)
    ax.set_xlabel("time (s)"); ax.set_ylabel("fireflies lit"); ax.set_title("3. Flashes over time (first 15 s)"); ax.legend(frameon=False, ncol=3)
    out.append(_save(f, outdir, tag, "3_over_time", dpi))
    # 4 gaps
    g = bu.gap_from_previous_s.dropna().values
    f, ax = plt.subplots(figsize=(6.5, 4))
    if len(g):
        ax.hist(g, bins=min(30, max(5, len(g) // 2)), color=ACC, alpha=0.85)
        ax.axvline(np.median(g), color=ACC2, lw=2, label=f"median {np.median(g):.2f} s")
        gb = bu[bu.is_big == True].time_s.diff().dropna().values
        if str(S.get("big_burst_kind")) == "two sizes" and len(gb):
            ax.axvline(np.median(gb), color=BIG, lw=2, ls="--", label=f"between big bursts {np.median(gb):.2f} s")
        ax.legend(frameon=False)
    else:
        ax.text(0.5, 0.5, "fewer than 2 bursts found", ha="center", transform=ax.transAxes)
    ax.set_xlabel("seconds from one burst to the next"); ax.set_ylabel("count"); ax.set_title("4. Gap between bursts")
    out.append(_save(f, outdir, tag, "4_burst_gaps", dpi))
    # 5 flow
    try:
        X, sx, tx = _grid(xlsx, "Flow x"); Y, sy, ty = _grid(xlsx, "Flow y")
        f, axs = plt.subplots(1, 2, figsize=(11, 4.2))
        for ax, M, t, s, lab in ((axs[0], X, tx, sx, "x position (pixels)"), (axs[1], Y, ty, sy, "y position (pixels)")):
            M = ndimage.gaussian_filter(M, (0.9, 1.6))
            ax.imshow(M, aspect="auto", cmap="inferno", extent=[t[0], t[-1], s[-1], s[0]]); ax.set_xlabel("time (s)"); ax.set_ylabel(lab)
        axs[0].set_title("left to right"); axs[1].set_title("top to bottom"); f.suptitle("5. Flow of flashing (busiest 5 s)")
        out.append(_save(f, outdir, tag, "5_flow", dpi))
    except Exception as e:
        print("   graph 5 skipped:", e)
    return out


def _save(f, outdir, tag, name, dpi):
    p = os.path.join(outdir, f"{tag}_{name}.png"); f.tight_layout(); f.savefig(p, dpi=dpi); plt.close(f); return p
