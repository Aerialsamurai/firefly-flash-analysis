# firefly-flash-analysis

This turns night videos of flashing fireflies into Excel tables, five graphs and long exposure pictures.
It is for anyone who has filmed fireflies and wants to know when, where and how in step they flash.
It looks at each video first and picks its own settings, because every video differs in brightness, noise and firefly size.

## Try it in 3 steps (Windows)

1. Install Python from <https://www.python.org/downloads/>. Tick "Add Python to PATH" during setup.
2. Download `RUN_ME.bat` from this repository and put it in the folder with your videos.
3. Double-click it.

The first run installs what it needs, so it needs internet. Results go into a `firefly_output` folder next to your videos.

## Mac or Linux

```bash
pip install git+https://github.com/Aerialsamurai/firefly-flash-analysis
firefly run "path/to/your/videos" --plots
```

## What you get

Each video gets its own folder inside `firefly_output`, holding:

- `<video>.xlsx`: the workbook. The "Read me" sheet explains every column.
- `<video>_flashes.csv.gz`: every single detection, for videos too long for Excel.
- `params.json`: the settings used for this video and why each was chosen.
- Five graphs (with `--plots`): flash locations, flash density, flashes over time, gaps between bursts, and flow of flashing.
- `<video>_long_exposure.jpg` (with `--long-exposure`): all flashes stacked into one picture.

There is also `All_videos_summary.xlsx`, with one row per video.

## If the results look wrong

Open `firefly_output/<video>/params.json` and change a value under `"params"`.
Then set `"manual"` to `true` and run again, so your values are used instead of new automatic ones.
If you get too many false flashes (noise, leaves, lights), raise `intensity_thresh`.
If real flashes are missed, lower `intensity_thresh`.
To go back to automatic settings, run again with `--retune`.

## Command options

```
firefly run FOLDER [options]
```

- `--plots`: draw the five graphs.
- `--long-exposure`: also make a long exposure picture for each video.
- `--seconds 20`: use only the first 20 seconds of each video. Good for a quick test.
- `--skip-done`: skip videos that already have a workbook, so you can stop and carry on later.
- `--recursive`: also look in sub-folders.
- `--out DIR`: put the results somewhere else.

Run `firefly run --help` to see the rest.

## Credit and licence

The flash detector follows the method of [pranshu1504/Firefly-Synchronization](https://github.com/pranshu1504/Firefly-Synchronization). This repository has its own re-implementation of it.

MIT licence, see `LICENSE`.
