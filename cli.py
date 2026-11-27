import argparse, json, os, sys, time, traceback
import numpy as np
from . import __version__
from .utils import find_videos, slug


def _outdir(root, video): return os.path.join(root, slug(os.path.splitext(os.path.basename(video))[0]))


def process_one(video, root, args, log=print):
    from .params import auto_tune, DEFAULTS
    from .detect import run_detection
    from .analysis import analyse
    from .excel import write_video_workbook, summary_row
    name = os.path.splitext(os.path.basename(video))[0]; od = _outdir(root, video); os.makedirs(od, exist_ok=True)
    pj = os.path.join(od, "params.json"); source = "auto"
    log(f"[{name}] looking at the video to choose settings...")
    P, why, pr = auto_tune(video, max_seconds=args.seconds)
    if os.path.exists(pj) and not args.retune:
        with open(pj) as f: saved = json.load(f)
        if saved.get("locked", False) or saved.get("manual", False):
            over = {k: v for k, v in saved.get("params", {}).items() if k in P}
            for k, v in over.items(): P[k] = v; why[k] = "set by you in params.json"
            source = "manual"
    if args.set:
        for kv in args.set:
            k, v = kv.split("="); P[k] = type(P[k])(json.loads(v)) if not isinstance(P[k], bool) else v.lower() in "true1yes"; why[k] = "set on the command line"; source = "manual"
    with open(pj, "w") as f:
        json.dump({"_note": "To change settings: edit values in 'params', set 'manual' to true, then run again. Delete 'manual' or use --retune to go back to auto.",
                   "manual": source == "manual", "params": P, "why": why}, f, indent=2)
    log(f"[{name}] settings: " + ", ".join(f"{k}={v}" for k, v in P.items() if k != "static_level"))
    if args.tune_only: return None
    res = run_detection(video, P, max_seconds=args.seconds, workers=args.workers, log=lambda s: log("   " + s.strip()))
    A = analyse(res, P)
    xl = os.path.join(od, f"{slug(name)}.xlsx")
    srow = write_video_workbook(xl, os.path.basename(video), res, A, P, why, source)
    log(f"[{name}] {srow['n_detections']:,} detections, {srow['n_bursts']} bursts, gap {srow['burst_gap_median_s']} s -> {xl}")
    if args.plots:
        from .plots import make_plots
        make_plots(xl, od)
    if args.long_exposure:
        from .longexposure import long_exposure
        info = long_exposure(video, os.path.join(od, f"{slug(name)}_long_exposure.jpg"), seconds=args.le_seconds, max_seconds=args.seconds)
        log(f"[{name}] long exposure from {info['frames_used']} frames")
    return srow, P, why, source


def cmd_run(a):
    vids = find_videos(a.path, a.recursive)
    if not vids: print("No videos found in", a.path, "(looking for", ".mp4 .mov .mts .m4v .avi .mkv)"); return 1
    root = a.out or os.path.join(os.path.abspath(a.path[0]) if os.path.isdir(a.path[0]) else os.path.dirname(os.path.abspath(a.path[0])), "firefly_output")
    os.makedirs(root, exist_ok=True); rows, srows = [], []
    print(f"Found {len(vids)} video(s). Results go to: {root}")
    for i, v in enumerate(vids, 1):
        name = os.path.basename(v); od = _outdir(root, v)
        if a.skip_done and os.path.exists(os.path.join(od, f"{slug(os.path.splitext(name)[0])}.xlsx")):
            print(f"({i}/{len(vids)}) {name}: already done, skipping (remove --skip-done to redo)"); continue
        print(f"({i}/{len(vids)}) {name}")
        try:
            r = process_one(v, root, a)
            if r:
                srow, P, why, src = r; rows.append(srow)
                srows.append({"video": name, **{k: P[k] for k in P}, "params_source": src})
        except Exception:
            print("   FAILED:", name); traceback.print_exc()
    if rows:
        from .excel import write_combined
        cp = os.path.join(root, "All_videos_summary.xlsx"); write_combined(cp, rows, srows); print("Combined summary:", cp)
    print("Done."); return 0


def cmd_plots(a):
    from .plots import make_plots
    for x in a.workbook:
        for p in make_plots(x, a.out, tag=None): print("wrote", p)
    return 0


def cmd_le(a):
    from .longexposure import long_exposure
    vids = find_videos(a.path, a.recursive); root = a.out or "."; os.makedirs(root, exist_ok=True)
    for v in vids:
        o = os.path.join(root, slug(os.path.splitext(os.path.basename(v))[0]) + "_long_exposure.jpg")
        info = long_exposure(v, o, seconds=a.seconds, strength=a.strength); print("wrote", o, info)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="firefly", description="Firefly flash videos -> Excel, graphs, long exposures")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="process every video in a folder (or the given files)")
    r.add_argument("path", nargs="+"); r.add_argument("--out"); r.add_argument("--recursive", action="store_true")
    r.add_argument("--seconds", type=float, help="only use the first N seconds of each video (quick test)")
    r.add_argument("--workers", type=int); r.add_argument("--plots", action="store_true", help="also draw the 5 graphs")
    r.add_argument("--long-exposure", action="store_true", help="also make a long exposure picture")
    r.add_argument("--le-seconds", type=float, default=60); r.add_argument("--retune", action="store_true", help="ignore saved params.json")
    r.add_argument("--tune-only", action="store_true", help="only choose and save settings, do not process")
    r.add_argument("--skip-done", action="store_true"); r.add_argument("--set", nargs="*", metavar="NAME=VALUE", help="override a setting, e.g. --set intensity_thresh=70")
    r.set_defaults(f=cmd_run)
    p = sub.add_parser("plots", help="draw the 5 graphs from workbook(s) made by 'run'")
    p.add_argument("workbook", nargs="+"); p.add_argument("--out"); p.set_defaults(f=cmd_plots)
    l = sub.add_parser("longexposure", help="long exposure pictures only")
    l.add_argument("path", nargs="+"); l.add_argument("--out"); l.add_argument("--recursive", action="store_true")
    l.add_argument("--seconds", type=float, default=60); l.add_argument("--strength", type=float, help="more than 1 = brighter trails")
    l.set_defaults(f=cmd_le)
    a = ap.parse_args(argv); return a.f(a)


if __name__ == "__main__": sys.exit(main())
