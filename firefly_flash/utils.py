import glob, os, re

VIDEO_EXT = (".mp4", ".mov", ".mts", ".m4v", ".avi", ".mkv")


def slug(name):
    """File-safe version of a video name (keeps letters, digits, - and _)."""
    keep = "".join(c if (c.isalnum() or c in "-_ ") else "_" for c in name)
    return "_".join(keep.split())


def find_videos(folder_or_files, recursive=False):
    """Accept a folder, a glob pattern, or several of either; return video paths."""
    if isinstance(folder_or_files, (str, os.PathLike)):
        folder_or_files = [folder_or_files]
    out = []
    for item in folder_or_files:
        item = str(item)
        if os.path.isdir(item):
            pat = os.path.join(item, "**", "*") if recursive else os.path.join(item, "*")
            out += [p for p in glob.glob(pat, recursive=recursive) if os.path.isfile(p)]
        elif any(c in item for c in "*?["):
            out += [p for p in glob.glob(item, recursive=recursive) if os.path.isfile(p)]
        elif os.path.isfile(item):
            out.append(item)
    out = [p for p in out
           if p.lower().endswith(VIDEO_EXT)
           and not os.path.basename(p).startswith("._")         # macOS junk files
           and "firefly_output" not in p]
    return sorted(set(out))


def odd(n):
    n = int(round(n))
    return n if n % 2 == 1 else n + 1
