"""Regenerate history only where the old pose log and events reproduce exactly."""

import argparse
import tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
from run import worker


def restore(path):
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        tmp = Path(tmp)
        worker((json.loads((path / "case.json").read_text()), tmp))
        for file in ["trace.json", "model.xml", "result.json", "events.json"]:
            if (tmp / file).read_bytes() != (path / file).read_bytes():
                raise ValueError(f"Reproduction mismatch {path}/{file}")
        (tmp / "history.npz").replace(path / "history.npz")
    return str(path)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--jobs", type=int, default=6)
    args = p.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        for path in pool.map(
            restore,
            sorted(
                f.parent
                for f in args.root.glob("*/*/case.json")
                if not (f.parent / "history.npz").exists()
            ),
        ):
            print(path, flush=True)
