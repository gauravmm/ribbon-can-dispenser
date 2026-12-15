import struct, collections, sys
from pathlib import Path


def audit(file):
    data = Path(file).read_bytes()
    triangles = [
        (t[3:6], t[6:9], t[9:12]) for t in struct.iter_unpack("<12fH", data[84:])
    ]
    edges = collections.Counter(
        tuple(sorted((t[j], t[j - 1]))) for t in triangles for j in range(3)
    )
    points = set(v for t in triangles for v in t)
    bbox = [(min(x), max(x)) for x in zip(*points)]
    area = 0
    for a, b, c in triangles:
        if max(a[2], b[2], c[2]) < 0.001:
            area += (
                abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
            )
    print(
        file,
        [(round(x, 2), round(y, 2)) for x, y in bbox],
        "dims",
        [round(y - x, 2) for x, y in bbox],
        "bed area",
        round(area),
        collections.Counter(edges.values()),
    )
    assert set(edges.values()) == {2}
    assert abs(bbox[2][0]) < 0.001 and area > 3000
    assert all(y - x <= k for (x, y), k in zip(bbox, [305, 320, 325]))


if __name__ == "__main__":
    for f in ["Front", "Turnaround"]:
        audit(Path(sys.argv[1] if len(sys.argv) > 1 else "print") / (f + ".stl"))
