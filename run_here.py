"""Single-file mode: copy this file into the folder that holds your videos and run it
(double-click, or `python run_here.py`). Add --long-exposure to also make long exposure pictures."""
import os, subprocess, sys
REPO = "https://github.com/Aerialsamurai/firefly-flash-analysis/archive/refs/heads/main.zip"  # zip: no git needed
try:
    import firefly_flash  # noqa
except ImportError:
    print("First run: installing (one time, needs internet)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", REPO])
from firefly_flash.cli import main
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(main(["run", here, "--plots", "--skip-done"] + sys.argv[1:]))
