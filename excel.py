import gzip, os
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from .glossary import SHEETS, COLUMNS, GRAPHS, SETTING_HELP

HEAD = PatternFill("solid", fgColor="2F6F9F"); HF = Font(bold=True, color="FFFFFF")
MAXROWS = 1_000_000


def _desc(sheet, col):
    for c, d in COLUMNS.get(sheet, []):
        if c == col or c.split(" / ")[0] == col: return d
    return None


def _write_df(ws, df, sheet, start=1):
    for j, c in enumerate(df.columns, 1):
        cell = ws.cell(row=start, column=j, value=str(c)); cell.fill = HEAD; cell.font = HF
        d = _desc(sheet, str(c))
        if d: cell.comment = Comment(d, "firefly-flash-analysis", width=320, height=90)
        ws.column_dimensions[get_column_letter(j)].width = max(12, min(26, len(str(c)) + 4))
    for i, row in enumerate(df.itertuples(index=False), start + 1):
        for j, v in enumerate(row, 1):
            if isinstance(v, (np.floating, float)) and not np.isfinite(v): v = None
            elif isinstance(v, np.generic): v = v.item()
            ws.cell(row=i, column=j, value=v)
    ws.freeze_panes = ws.cell(row=start + 1, column=1)


def _grid(ws, M, rows, cols, sheet, rowlab, collab, round_=3):
    ws.cell(row=1, column=1, value=rowlab).fill = HEAD; ws.cell(row=1, column=1).font = HF
    for j, c in enumerate(cols, 2):
        x = ws.cell(row=1, column=j, value=round(float(c), 3)); x.fill = HEAD; x.font = HF
    for i, r in enumerate(rows, 2):
        ws.cell(row=i, column=1, value=round(float(r), 1)).font = Font(bold=True)
        for j in range(len(cols)): ws.cell(row=i, column=j + 2, value=round(float(M[i - 2, j]), round_))
    d = _desc(sheet, "(row label) " + rowlab) or ""
    ws.cell(row=1, column=1).comment = Comment(f"Row labels. {d} Column headers: {collab}. Cell meaning: see 'Read me'.", "firefly-flash-analysis", width=320, height=90)


def _readme(wb):
    ws = wb.active; ws.title = "Read me"
    ws["A1"] = "What is in this workbook"; ws["A1"].font = Font(bold=True, size=14)
    r = 3
    ws.cell(row=r, column=1, value="Sheet").font = Font(bold=True); ws.cell(row=r, column=2, value="What it holds").font = Font(bold=True); r += 1
    for s, d in SHEETS:
        ws.cell(row=r, column=1, value=s); ws.cell(row=r, column=2, value=d); r += 1
    r += 1; ws.cell(row=r, column=1, value="Every column, sheet by sheet").font = Font(bold=True, size=12); r += 1
    for s, cols in COLUMNS.items():
        ws.cell(row=r, column=1, value=s).font = Font(bold=True, color="2F6F9F"); r += 1
        for c, d in cols:
            ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=d); r += 1
        r += 1
    ws.cell(row=r, column=1, value="The five graphs").font = Font(bold=True, size=12); r += 1
    for g, d in GRAPHS:
        ws.cell(row=r, column=1, value=g); ws.cell(row=r, column=2, value=d); r += 1
    ws.column_dimensions["A"].width = 34; ws.column_dimensions["B"].width = 120
    for row in ws.iter_rows():
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")


def summary_row(name, res, A, params, source, secs):
    lit = A["lit"]; br = A["br"]
    return {"video": name, "width_px": res["w"], "height_px": res["h"], "fps": round(res["fps"], 3),
            "seconds_analysed": round(res["n_frames"] / res["fps"], 2), "n_detections": int(len(res["det"])),
            "n_flash_onsets": int(res["onset"].sum()), "mean_lit_per_frame": round(float(lit.mean()), 3),
            "max_lit_per_frame": int(lit.max()) if len(lit) else 0, "n_bursts": int(len(A["pk"])),
            "burst_gap_median_s": round(A["gap_med"], 3) if np.isfinite(A["gap_med"]) else None,
            "big_burst_kind": A["kind"],
            "big_burst_gap_s": round(A["big_gap"], 3) if np.isfinite(A["big_gap"]) else None,
            "rhythm_hz": round(A["rhythm"], 3) if np.isfinite(A["rhythm"]) else None,
            "rhythm_strength": round(A["strength"], 2) if np.isfinite(A["strength"]) else None,
            "frame_brightness_mean": round(float(np.nanmean(br)), 2) if np.isfinite(br).any() else None,
            "frame_brightness_cv": round(float(np.nanstd(br) / (np.nanmean(br) + 1e-9)), 4) if np.isfinite(br).any() else None,
            "params_source": source}


def write_video_workbook(path, name, res, A, params, why, source, tune_seconds=None):
    fps = res["fps"]; wb = Workbook(); _readme(wb)
    srow = summary_row(name, res, A, params, source, tune_seconds)
    ws = wb.create_sheet("Summary")
    _write_df(ws, pd.DataFrame({"measure": list(srow), "value": list(srow.values())}), "Summary")
    ws.cell(row=1, column=1).comment = None
    for i, (c, d) in enumerate(COLUMNS["Summary"], 2):
        pass
    ws.cell(row=1, column=3, value="meaning").fill = HEAD; ws.cell(row=1, column=3).font = HF
    meaning = {c.split(" / ")[0]: d for c, d in COLUMNS["Summary"]}
    meaning.update({"width_px": "Picture width in pixels.", "height_px": "Picture height in pixels."})
    for i, k in enumerate(srow, 2): ws.cell(row=i, column=3, value=meaning.get(k, ""))
    ws.column_dimensions["A"].width = 26; ws.column_dimensions["B"].width = 22; ws.column_dimensions["C"].width = 110
    ws = wb.create_sheet("Settings")
    rows = [(k, params[k], SETTING_HELP.get(k, ""), why.get(k, "set by you" if source == "manual" else "default")) for k in params]
    _write_df(ws, pd.DataFrame(rows, columns=["setting", "value", "what it does", "why this value"]), "Settings")
    ws.column_dimensions["C"].width = 70; ws.column_dimensions["D"].width = 70
    ws = wb.create_sheet("Bursts")
    gp = np.r_[np.nan, A["gaps"]] if len(A["bt"]) else np.array([])
    _write_df(ws, pd.DataFrame({"burst": np.arange(1, len(A["bt"]) + 1), "time_s": A["bt"].round(3), "height": np.round(A["bh"], 3),
                                "width_s": np.round(A["bw"], 3), "gap_from_previous_s": np.round(gp, 3), "is_big": A["isbig"]}), "Bursts")
    ws = wb.create_sheet("Per frame")
    n = len(A["lit"]); fr = np.arange(n)
    _write_df(ws, pd.DataFrame({"frame": fr, "time_s": (fr / fps).round(4), "lit": A["lit"], "lit_smoothed": A["sig"].round(3),
                                "new_flashes": A["new"], "frame_brightness": np.round(A["br"], 2)}), "Per frame")
    H, xs, ys = A["density"]; ws = wb.create_sheet("Density"); _grid(ws, H, ys, xs, "Density", "y_px", "x_px", 0)
    det = res["det"]
    ws = wb.create_sheet("Locations")
    rng = np.random.default_rng(0); idx = rng.choice(len(det), min(len(det), 50000), replace=False) if len(det) else []
    _write_df(ws, pd.DataFrame({"x": det[idx, 1].round(1), "y": det[idx, 2].round(1)}) if len(det) else pd.DataFrame({"x": [], "y": []}), "Locations")
    fl = A["flow"]
    for key, nm, lab in (("x", "Flow x", "x_px"), ("y", "Flow y", "y_px")):
        ws = wb.create_sheet(nm)
        if fl:
            M, sc, tc = fl[key]
            M = M / (M.mean(axis=1, keepdims=True) + 1e-9)
            _grid(ws, M, sc, tc, nm, lab, "time_s"); ws["A1"].value = lab
    flashes = pd.DataFrame({"frame": det[:, 0].astype(int), "time_s": (det[:, 0] / fps).round(4), "x": det[:, 1].round(1),
                            "y": det[:, 2].round(1), "area_px": det[:, 3].round(1), "brightness": det[:, 4].astype(int),
                            "is_new_flash": res["onset"]})
    csv = os.path.splitext(path)[0] + "_flashes.csv.gz"
    flashes.to_csv(csv, index=False, compression="gzip")
    ws = wb.create_sheet("Flashes")
    if len(flashes) <= MAXROWS:
        _write_df(ws, flashes, "Flashes")
    else:
        ws["A1"] = f"{len(flashes):,} detections: too many for one Excel sheet (limit 1,048,576 rows). They are in {os.path.basename(csv)} next to this file."
    wb.save(path)
    return srow


def write_combined(path, rows, settings_rows):
    wb = Workbook(); _readme(wb)
    ws = wb.create_sheet("All videos"); _write_df(ws, pd.DataFrame(rows), "Summary")
    ws = wb.create_sheet("All settings"); _write_df(ws, pd.DataFrame(settings_rows), "Settings")
    wb.save(path)
