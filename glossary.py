"""Plain-language descriptions of every sheet and column. Written into the 'Read me' sheet of
every workbook and into the cell comments of every header, so nobody has to guess."""

SHEETS = [
    ("Read me", "This sheet. Explains every other sheet and every column."),
    ("Summary", "One-line answers for this video: how long, how many flashes, how many bursts, how steady the rhythm is."),
    ("Settings", "The image-processing settings used for this video, and the plain reason each value was chosen. "
                 "To change one, edit params.json next to this workbook (see the README) and run again."),
    ("Bursts", "Every burst found: a moment when many fireflies were lit at the same time (a peak in 'Per frame')."),
    ("Per frame", "One row per video frame: how many fireflies were lit, and how bright the whole picture was."),
    ("Density", "The picture cut into a grid of squares; each number is how many flashes happened in that square. Used for graph 2."),
    ("Locations", "A random sample (at most 50,000) of flash positions. Used for graph 1."),
    ("Flow x", "Flashing across the picture left to right over time (busiest 5 seconds). Used for graph 5, left."),
    ("Flow y", "Flashing across the picture top to bottom over time (busiest 5 seconds). Used for graph 5, right."),
    ("Flashes", "Every detection: one row per firefly per frame it was seen. Can be very long; if the video has "
                "more than about 1,000,000 rows this sheet is left out and the .csv.gz file next to the workbook holds them."),
]

COLUMNS = {
    "Summary": [
        ("video", "File name of the video."),
        ("width_px / height_px", "Picture size in pixels."),
        ("fps", "Frames per second. One frame lasts 1/fps seconds, so this is the finest timing the video allows."),
        ("seconds_analysed", "How many seconds of the video were processed."),
        ("n_detections", "Total bright spots found, counting a firefly again in every frame it stays lit. This is the 'flashes found' number."),
        ("n_flash_onsets", "Number of separate flashes: a spot only counts when it was not already lit nearby a moment earlier."),
        ("mean_lit_per_frame", "Average number of fireflies lit in one frame ('fireflies lit at a time')."),
        ("max_lit_per_frame", "The most fireflies lit in a single frame."),
        ("n_bursts", "How many bursts (peaks of 'lit per frame') were found."),
        ("burst_gap_median_s", "Typical time between one burst and the next, in seconds. Steady rhythm = this is the same for most bursts."),
        ("big_burst_kind", "'two sizes' if there are small bursts inside bigger bursts, 'one size' if all bursts look alike, "
                           "'too few' if there were not enough bursts to tell."),
        ("big_burst_gap_s", "Typical time between the big bursts, when 'two sizes'. Otherwise empty."),
        ("rhythm_hz", "Strongest repeating rhythm of the whole swarm, in flashes per second (found with a Fourier transform of 'lit per frame')."),
        ("rhythm_strength", "How much that rhythm stands out from the background. Near 1 means no clear rhythm; 5 or more is a clear rhythm."),
        ("frame_brightness_mean", "Average brightness of the whole picture, 0 (black) to 255 (white). Dark videos work best."),
        ("frame_brightness_cv", "How much the whole-picture brightness wobbles (std divided by mean). A big value can mean camera flicker, "
                                "which can fake a rhythm. Check it before trusting the rhythm."),
        ("params_source", "'auto' if the settings were worked out from this video, 'manual' if you supplied them."),
    ],
    "Settings": [
        ("setting", "Name of the setting."),
        ("value", "Value used for this video."),
        ("what it does", "What the setting controls, in plain words."),
        ("why this value", "How the value was chosen for this video."),
    ],
    "Bursts": [
        ("burst", "Burst number in time order."),
        ("time_s", "When the burst peaked, in seconds from the start of the video."),
        ("height", "Smoothed number of fireflies lit at the peak."),
        ("width_s", "How long the burst lasts, measured halfway down from the peak."),
        ("gap_from_previous_s", "Seconds since the previous burst (empty for the first)."),
        ("is_big", "TRUE for the big bursts when the video has two sizes of burst."),
    ],
    "Per frame": [
        ("frame", "Frame number (0 is the first frame)."),
        ("time_s", "Time of this frame in seconds."),
        ("lit", "Number of fireflies lit in this frame."),
        ("lit_smoothed", "Same, lightly smoothed so the rhythm is easy to see. Bursts are the peaks of this."),
        ("new_flashes", "Fireflies that started to flash in this frame (onsets)."),
        ("frame_brightness", "Average brightness of the whole picture, 0 to 255."),
    ],
    "Density": [
        ("(row label) y_px", "Top edge of the grid row, in pixels from the top of the picture."),
        ("(column headers) x_px", "Left edge of the grid column, in pixels from the left of the picture."),
        ("cells", "Number of flashes inside that square of the picture."),
    ],
    "Locations": [
        ("x", "Position across the picture in pixels (0 = left edge)."),
        ("y", "Position down the picture in pixels (0 = top edge)."),
    ],
    "Flow x": [
        ("(row label) x_px", "Centre of the vertical strip, in pixels from the left."),
        ("(column headers) time_s", "Time in seconds from the start of the busiest 5-second stretch."),
        ("cells", "How many fireflies were lit in that strip at that moment, divided by the strip's own average. "
                  "Upright stripes = the whole scene flashes together; tilted stripes = a wave moving across."),
    ],
    "Flow y": [
        ("(row label) y_px", "Centre of the horizontal band, in pixels from the top."),
        ("(column headers) time_s", "Time in seconds from the start of the busiest 5-second stretch."),
        ("cells", "Same as Flow x, for bands instead of strips."),
    ],
    "Flashes": [
        ("frame", "Frame number."),
        ("time_s", "Time in seconds."),
        ("x", "Position across the picture in pixels."),
        ("y", "Position down the picture in pixels."),
        ("area_px", "Size of the bright spot in pixels."),
        ("brightness", "Brightness of the spot centre, 0 to 255."),
        ("is_new_flash", "1 if this is the start of a flash (not already lit nearby a moment earlier), 0 if it is a continuation."),
    ],
}

GRAPHS = [
    ("Graph 1, Flash locations", "Every flash drawn as a dot where it happened. It should look like the scene (a tree, a hillside)."),
    ("Graph 2, Flash density", "The same flashes as a heat map. Bright squares are where flashing was most common."),
    ("Graph 3, Flashes over time", "Fireflies lit at each moment (first 15 s). Orange triangles mark bursts. Up-and-down waves mean they flash together."),
    ("Graph 4, Gap between bursts", "How much time passes from one burst to the next. One tall bar means a steady rhythm."),
    ("Graph 5, Flow of flashing", "Upright stripes: the whole scene flashes at once. Tilted stripes: flashing sweeps across the picture (a wave)."),
]

SETTING_HELP = {
    "min_area": "Smallest bright spot (pixels) that counts as a firefly. Smaller specks are treated as camera noise.",
    "max_area": "Largest bright spot (pixels) that counts as a firefly. Bigger things (lamps, flares) are ignored.",
    "intensity_thresh": "How bright (0 to 255) the middle of a spot must be to count as a flash.",
    "brightness_offset": "How much brighter than its surroundings a pixel must be (negative number; -2 means 2 levels brighter).",
    "block_size": "Size (pixels, odd) of the patch of sky each pixel is compared with. Comparing locally copes with a sky that is brighter near the horizon.",
    "link_dist": "A spot within this many pixels of a spot seen a moment earlier is the same flash continuing, not a new flash.",
    "merge_frames": "How many frames back to look when deciding if a spot is the same flash continuing (2 frames is about 83 ms at 24 fps).",
    "mask_static": "Blank out lights that stay on (stars, lamps, indicator LEDs) so they are not counted.",
}
