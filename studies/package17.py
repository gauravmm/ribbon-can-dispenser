"""Build the downloadable v17 prototype from the checked-in CAD and records."""

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "revision17"


def package():
    files = {
        name: SOURCE / name
        for name in (
            "Dispenser.sc",
            "Dispenser.json",
            "geometry.json",
            "README.md",
            "Fit.json",
        )
    }
    for directory in ("print", "gauges", "physics"):
        for path in sorted((SOURCE / directory).glob("*")):
            if path.suffix in (".stl", ".zip", ".csv", ".md", ".json"):
                files[str(path.relative_to(SOURCE))] = path
    files["Joint.html"] = ROOT / "revision16/Joint.html"
    for name in ("ribbon17.json", "first17.json"):
        files[name] = ROOT / "sim" / name

    digest = hashlib.sha256(files["Dispenser.sc"].read_bytes()).hexdigest()
    assert json.loads(files["ribbon17.json"].read_text())["sha256"] == digest
    with zipfile.ZipFile(files["physics/Results.zip"]) as evidence:
        assert json.loads(evidence.read("lock.json"))["sha256"] == digest
        assert evidence.read("Trials.csv") == files["physics/Trials.csv"].read_bytes()
    out = ROOT / "studies/search/v17.zip"
    with zipfile.ZipFile(out, "w") as bundle:
        for name, path in files.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    package()
