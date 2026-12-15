"""Parametric contact geometry for Ribbon. SolidCraft XYZ, SI inside MuJoCo."""

from math import atan2, cos, hypot, pi, radians, sin, tan
from types import SimpleNamespace

import numpy as np


def vec(v):
    return " ".join(f"{x:.12g}" for x in v)


def mm(*v):
    return vec(np.array(v) * 0.001)


def lower(p, x):
    return (
        p.BaseRise
        + p.CanDia / 2 * (1 - 1 / cos(p.LowerSlope))
        + (x - p.FrontCentre) * tan(p.LowerSlope)
    )


def upper(p, x):
    return (
        p.TopStart
        - p.CanDia / 2 / cos(p.UpperSlope)
        + (p.NoseX - x) * tan(p.UpperSlope)
    )


def xml(case):
    p = SimpleNamespace(**case["cad"]["params"])
    a = case["rack"]
    dt = case["dt"]
    pitch, roll = map(radians, (a["pitch_deg"], a["roll_deg"]))
    gravity = vec(
        9.81 * np.array([-sin(pitch), -cos(pitch) * sin(roll), -cos(pitch) * cos(roll)])
    )
    out = [
        f'''<mujoco model="Ribbon"><compiler angle="radian"/>
    <option timestep="{dt}" gravity="{gravity}" cone="elliptic" impratio="5" iterations="35" tolerance="1e-8"/>
    <default><geom contype="1" conaffinity="2" condim="6" friction="{a["friction"]} 0.0001 {a["rolling_mm"] * 0.001}" solref="{max(2 * dt, 0.0012)} 1" solimp="0.95 0.99 0.0002"/></default>
    <worldbody>'''
    ]
    assets = []
    split = p.SplitAt
    wall = p.RackDepth - p.EndWall

    def build_side(side):
        half = p.HalfLane + a["width_delta"] / 2
        y = side * (half - p.RailReach / 2)
        dz = a["step"] + side * a["twist"]

        if hasattr(p, "KeyGap"):
            dz = float(np.clip(dz, -p.KeyGap, p.KeyGap))

        def box(label, x, z, l, h, angle=0, web=False):
            w = p.SideWall if web else p.RailReach
            cy = side * (half + w / 2) if web else y
            out.append(
                f'<geom name="{label}_{side}" type="box" size="{mm(l / 2, w / 2, h / 2)}" pos="{mm(x, cy, z)}" euler="0 {-angle} 0" rgba=".84 .78 .68 1"/>'
            )

        def rail(label, x, z, u, v, h):
            angle = atan2(v - z, u - x)
            box(
                label,
                (x + u + h * sin(angle)) / 2,
                (z + v - h * cos(angle)) / 2,
                hypot(u - x, v - z),
                h,
                angle,
            )

        # Thin slabs follow the rail surfaces, including independent rear offsets.
        heel_x = wall - p.ReturnRadius
        heel_z = lower(p, heel_x) + p.ReturnRadius / cos(p.LowerSlope)
        tx = heel_x + p.ReturnRadius * sin(p.LowerSlope)
        start = p.FrontCentre + p.CanDia / 2 * tan(p.LowerSlope / 2)
        rail("pickup", 0, p.BaseRise, start, p.BaseRise, p.BaseRise)
        lip_radius = p.EndWall * 0.42 if hasattr(p, "KeyGap") else 0
        if lip_radius:
            out.append(
                f'<geom name="lipRound_{side}" type="cylinder" size="{mm(lip_radius, p.RailReach / 2)}" pos="{mm(p.EndWall - lip_radius, y, p.BaseRise + p.LipRise - lip_radius)}" euler="{pi / 2} 0 0"/>'
            )
        box(
            "lip",
            p.EndWall / 2,
            (p.BaseRise + p.LipRise - lip_radius) / 2,
            p.EndWall,
            p.BaseRise + p.LipRise - lip_radius,
        )
        rail("lower", start, lower(p, start), split, lower(p, split), 2)
        rail("return", split, lower(p, split) + dz, tx, lower(p, tx) + dz, 2)
        # Tangent facets around the internal heel. Avoid a convex hull across the turn.
        n = 16
        da = (pi / 2 - p.LowerSlope) / n
        for i in range(n):
            t = p.LowerSlope + (i + 0.5) * da
            r = p.ReturnRadius + 1.5
            box(
                f"heel{i}",
                heel_x + r * sin(t),
                heel_z + dz - r * cos(t),
                2 * p.ReturnRadius * tan(da / 2),
                3,
                t,
            )
        fillet = getattr(p, "GuideRound", 0)
        if fillet:
            out.append(
                f'<geom name="stopRound_{side}" type="cylinder" size="{mm(fillet, p.RailReach / 2)}" pos="{mm(wall + fillet, y, p.StopTop + dz - fillet + a["stop_delta"])}" euler="{pi / 2} 0 0"/>'
            )
        box(
            "stop",
            wall + p.EndWall / 2,
            (p.StopTop - fillet + a["stop_delta"] + heel_z) / 2 + dz,
            p.EndWall,
            p.StopTop - fillet + a["stop_delta"] - heel_z,
        )
        r = 0.44 * p.Divider
        nx = p.NoseX - r
        rail(
            "upper",
            p.FeedInset,
            upper(p, p.FeedInset),
            split,
            upper(p, split),
            p.Divider,
        )
        rail("nose", split, upper(p, split) + dz, nx, upper(p, nx) + dz, p.Divider)
        nz = upper(p, nx) - p.Divider / 2 / cos(p.UpperSlope) + dz
        if hasattr(p, "KeyGap"):
            # Two tangent radii on the end of the 5 mm divider.
            for sign in [-1, 1]:
                ztip = nz + sign * (
                    p.Divider / (2 * cos(p.UpperSlope)) - r / cos(p.UpperSlope)
                )
                out.append(
                    f'<geom name="tip{sign}_{side}" type="cylinder" size="{mm(r, p.RailReach / 2)}" pos="{mm(nx, y, ztip)}" euler="{pi / 2} 0 0"/>'
                )
            box("noseFlat", nx + r / 2, nz, r, p.Divider - 2 * r)
        else:
            out.append(
                f'<geom name="tip_{side}" type="cylinder" size="{mm(p.Divider / 2, p.RailReach / 2)}" pos="{mm(nx, y, nz)}" euler="{pi / 2} 0 0"/>'
            )
        # End guidance at the two bands and braces. Window edges are simplified.
        for label, x, u, shift in [
            ("front", 0, split, 0),
            ("back", split, p.RackDepth, dz),
        ]:
            lo = p.BraceZ - p.BraceRadius
            hi = p.BraceZ + p.BraceRadius
            box(label + "base", (x + u) / 2, lo / 2 + shift, u - x, lo, web=True)
            x = max(x, p.JawInset)
            box(
                label + "top",
                (x + u) / 2,
                (hi + p.GuideTop) / 2 + shift,
                u - x,
                p.GuideTop - hi,
                web=True,
            )

        # Subdivide each inward semicircle into convex trapezoids, split at the seam.
        def wedge(name, points, shift):
            relief = getattr(p, "BraceRelief", 0) if name.startswith("seam") else 0
            thickness = p.SideWall - relief
            points = np.array(points)
            center = points.mean(0)
            if side == -1:
                vertices = " ".join(
                    mm(x, t, z)
                    for t in (-thickness / 2, thickness / 2)
                    for x, z in points - center
                )
                assets.append(f'<mesh name="{name}" vertex="{vertices}"/>')
            cy = side * (half + relief + thickness / 2)
            out.append(
                f'<geom name="{name}_{side}" type="mesh" mesh="{name}" pos="{mm(center[0], cy, center[1] + shift)}"/>'
            )

        R = p.BraceRadius
        for j in range(16):
            t0 = pi * (j / 16 - 0.5)
            t1 = t0 + pi / 16
            z0, z1 = p.BraceZ + R * sin(t0), p.BraceZ + R * sin(t1)
            u, v = R * (1 - cos(t0)), R * (1 - cos(t1))
            w = p.BraceWaist / 2
            x = p.BraceAt
            wedge(
                f"frontBrace{j}",
                [(x - w - u, z0), (x + w + u, z0), (x + w + v, z1), (x - w - v, z1)],
                0,
            )
            for sign in (-1, 1):
                wedge(
                    f"seam{j}_{sign}",
                    [
                        (split, z0),
                        (split + sign * (w + u), z0),
                        (split + sign * (w + v), z1),
                        (split, z1),
                    ],
                    dz if sign > 0 else 0,
                )
            x = p.RackDepth - p.RibbonBend + R
            wedge(
                f"end{j}",
                [(x - u, z0), (p.RackDepth, z0), (p.RackDepth, z1), (x - v, z1)],
                dz,
            )

    build_side(-1)
    build_side(1)
    out[0] = out[0].replace(
        "<worldbody>", "<asset>" + "".join(assets) + "</asset><worldbody>"
    )
    for i, c in enumerate(case["cans"]):
        m = c["mass_g"] * 0.001
        r = c["diameter"] * 0.0005
        l = c["length"] * 0.001
        axial = m * r * r * a["inertia_factor"]
        transverse = m * l * l / 12 + axial / 2
        inset = c["end_inset"] * 0.001
        assert 0 <= inset < min(l / 2, 0.009)
        out.append(f'''<body name="can{i}" pos="{i} 0 -1"><freejoint/>
        <inertial pos="0 0 0" mass="{m}" diaginertia="{vec([transverse, axial, transverse])}"/>
        <geom name="shell{i}" contype="2" conaffinity="1" type="cylinder" size="{r} {l / 2 - inset}" euler="{pi / 2} 0 0" rgba=".3 .6 .7 1"/>''')
        # Only mutual barrel contacts use a capsule. Its ends cannot touch the rack.
        out.append(
            f'<geom type="capsule" name="pair{i}" contype="4" conaffinity="4" size="{r} {l / 2 - inset - 0.002}" euler="{pi / 2} 0 0" rgba="0 0 0 0"/>'
        )
        if inset:
            for sign in (-1, 1):
                out.append(
                    f'<geom name="rim{i}_{sign}" contype="2" conaffinity="1" type="cylinder" size="{r * 0.88} {inset / 2}" pos="0 {sign * (l - inset) / 2} 0" euler="{pi / 2} 0 0"/>'
                )
        out.append("</body>")
    return "\n".join(out + ["</worldbody></mujoco>"])
