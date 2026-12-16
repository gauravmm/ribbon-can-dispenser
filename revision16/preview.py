"""Build a self-contained interactive inspection view of the left pickup stop."""

import base64
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
vendor = here.parent / "studies/lineage/vendor"


def encoded(data):
    return base64.b64encode(data).decode("ascii")


def mesh(name):
    triangles = np.fromfile(here / (name + ".stl"), dtype="3f4,(3,3)f4,u2", offset=84)[
        "f1"
    ]
    local = triangles[
        (triangles[:, :, 0].min(1) < 38)
        & (triangles[:, :, 1].min(1) < -56)
        & (triangles[:, :, 2].min(1) < 40)
    ]
    return encoded(local.astype("<f4").tobytes())


html = (here / "joint-template.html").read_text()
for tag, value in {
    "CORE": encoded((vendor / "three.core.min.js").read_bytes()),
    "MODULE": encoded(
        (vendor / "three.module.min.js")
        .read_text()
        .replace("./three.core.min.js", "three-core")
        .encode()
    ),
    "LICENSE": (vendor / "three-license.txt").read_text(),
    "FRAME": mesh("Front"),
    "INSERT": mesh("StopLeft"),
}.items():
    html = html.replace("@" + tag + "@", value)
(here / "Joint.html").write_text(html)
