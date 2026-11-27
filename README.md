# firefly-flash-analysis

Put your firefly videos in a folder, run one command, and get **Excel workbooks** (one per video plus one combined summary), the **five standard graphs**, and optional **long exposure pictures**. The image-processing settings are worked out from each video on its own, because every video looks different (brightness, firefly size, camera noise, lamps in the scene).

Every workbook has a **Read me** sheet and hover-over notes on every column heading that explain what each number means in plain words.

The flash detector (grayscale, blur, local adaptive threshold, small-blob filter) follows the approach of [pranshu1504/Firefly-Synchronization](https://github.com/pranshu1504/Firefly-Synchronization). Check that project's licence before reusing its code directly; this repository contains its own re-implementation of the method.

---

## What you get

For a video called `Anaikundhi_01.mp4` you get a folder `firefly_output/Anaikundhi_01/`:

| File | What it is |
|---|---|
| `Anaikundhi_01.xlsx` | The workbook (sheets below) |
| `Anaikundhi_01_flashes.csv.gz` | Every single detection (open with Excel after unzipping, or pandas). Always written, because long videos exceed Excel's row limit |
| `params.json` | The settings chosen for this video and why. Edit it to tweak (see "Changing the settings") |
| `Anaikundhi_01_1_locations.png` ... `_5_flow.png` | The five graphs (with `--plots`) |
| `Anaikundhi_01_long_exposure.jpg` | Long exposure picture (with `--long-exposure`) |

plus `firefly_output/All_videos_summary.xlsx`, listing every video with its numbers and the settings used.

Workbook sheets: **Read me** (explains everything), **Summary**, **Settings** (each value with the reason it was chosen), **Bursts**, **Per frame**, **Density**, **Locations**, **Flow x**, **Flow y**, **Flashes**.

## The five graphs

1. Flash locations: every flash as a dot where it happened.
2. Flash density: a heat map of the same flashes.
3. Flashes over time: fireflies lit per moment (first 15 s), bursts marked.
4. Gap between bursts: how long from one burst to the next (steady rhythm = one tall bar).
5. Flow of flashing: upright stripes mean the scene flashes together, tilted stripes mean a wave sweeping across.

---

## Quick start (Windows, nothing to type)

1. Install Python from <https://www.python.org/downloads/> (tick **Add Python to PATH**).
2. Download `RUN_ME.bat` from this repository and put it **in the folder with your videos**.
3. Double-click it. The first time it installs what it needs. Results appear in `firefly_output` next to your videos.

## Quick start (any computer, one command)

```bash
pip install git+https://github.com/Aerialsamurai/firefly-flash-analysis
firefly run "path/to/folder/of/videos" --plots
```

(`python -m firefly_flash run ...` works too.) Add `--long-exposure` for long exposure pictures.

## Single-file mode

Copy `run_here.py` into your video folder and run `python run_here.py` (or double-click). Extra options can follow, for example `python run_here.py --long-exposure`.

---

## Options

```bash
firefly run FOLDER_OR_FILES [options]
  --plots              draw the five graphs
  --long-exposure      also make a long exposure picture per video
  --le-seconds 60      how many seconds of video the long exposure uses
  --seconds 30         use only the first N seconds of each video (good for a quick test)
  --recursive          also look inside sub-folders
  --skip-done          skip videos that already have a workbook (lets you resume)
  --out DIR            put results somewhere else
  --workers 4          processes to use (4K video uses a lot of memory; default is chosen for you)
  --tune-only          just choose and save settings, so you can look at them first
  --retune             ignore a saved params.json and choose again
  --set intensity_thresh=70 min_area=4   override single settings

firefly plots firefly_output/Name/Name.xlsx        # redraw the five graphs from a workbook only (no video needed)
firefly longexposure FOLDER --seconds 60 --strength 1.5   # long exposure pictures only
```

Tip: try `--seconds 20` on a new location first, check the numbers, then run the full videos.

## How the settings are chosen

For each video the program looks at about 40 frames spread through it and measures: the background brightness and camera noise, the size of the bright spots (to set the smallest and largest spot that counts as a firefly and the size of the patch each pixel is compared with), how bright real flashes are compared with noise (to set the brightness threshold), and whether some pixels are always lit (lamps, stars, LEDs) so they can be blanked out. The Settings sheet and `params.json` list every value with its reason.

## Changing the settings (tweaking the pipeline)

1. Run once, or `firefly run FOLDER --tune-only`.
2. Open `firefly_output/<video>/params.json`. Change a value under `"params"` and set `"manual": true`.
3. Run again. Your values are used, and the workbook says `params_source = manual`.

Rules of thumb: too many false flashes (noise, wind-blown leaves) → raise `intensity_thresh` or `min_area`. Fireflies missed → lower `intensity_thresh`, or lower `brightness_offset` magnitude (for example -2 instead of -4). A big glare counted as a firefly → lower `max_area`.

## Reading the numbers carefully

* `rhythm_strength` and `frame_brightness_cv`: if the whole picture brightness wobbles (camera flicker), a rhythm can be fake. Check both before trusting a rhythm.
* The detector only sees what the camera recorded. Video compression can smear very short flashes.
* `n_detections` counts a firefly again in every frame it stays lit; `n_flash_onsets` counts separate flashes.

## Requirements

Python 3.9 or newer. Installs numpy, scipy, pandas, opencv, matplotlib, openpyxl automatically. No GPU needed. Speed is roughly 20 to 30 frames per second for 4K video per core-pair, so a 10 minute 4K clip takes a while; use `--seconds` to test first.

## Tests

```bash
pip install pytest && pytest -q
```

This makes a small fake video with a known rhythm (1.6 s) and checks the program finds it.

## Credit and licence

MIT licence (see `LICENSE`). Method credit: [pranshu1504/Firefly-Synchronization](https://github.com/pranshu1504/Firefly-Synchronization). Developed for firefly flash studies at five Western Ghats sites at BITS Pilani, Hyderabad.
