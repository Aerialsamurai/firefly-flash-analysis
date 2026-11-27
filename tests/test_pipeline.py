import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from tests.make_synthetic import make
from firefly_flash.cli import main


def test_end_to_end():
    d = tempfile.mkdtemp(); make(os.path.join(d, "fake.mp4"), seconds=12)
    assert main(["run", d, "--plots", "--long-exposure", "--le-seconds", "5"]) == 0
    x = os.path.join(d, "firefly_output", "fake", "fake.xlsx")
    s = dict(pd.read_excel(x, sheet_name="Summary")[["measure", "value"]].values)
    assert s["n_bursts"] >= 6 and abs(s["burst_gap_median_s"] - 1.6) < 0.15
    for n in range(1, 6): assert any(f.endswith(f"_{n}_" + t) for f in os.listdir(os.path.dirname(x)) for t in ["locations.png", "density.png", "over_time.png", "burst_gaps.png", "flow.png"][n-1:n])
