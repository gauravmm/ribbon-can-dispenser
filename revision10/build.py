"""Run the shared turnaround generator from this revision directory."""

from pathlib import Path
import runpy, sys

sys.argv.extend(
    ["--version", Path(__file__).resolve().parent.name.removeprefix("revision")]
)
runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "revision8/build.py"), run_name="__main__"
)
