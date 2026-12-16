"""Parametric contact geometry for Ribbon. SolidCraft XYZ, SI inside MuJoCo."""

import itertools
from math import atan2, cos, hypot, pi, radians, sin, tan
from types import SimpleNamespace

import numpy as np


def vec(v):
    return " ".join(f"{x:.12g}" for x in v)


def mm(*v):
    return vec(np.array(v) * 0.001)


def lower(p, x):
    if hasattr(p, "RampStart") and x > p.RampStart:
        return p.RampZ + (x - p.RampStart) * tan(p.HeelSlope)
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


def track_split(p, low):
    if not hasattr(p, "SeamAngle"):
        return p.SplitAt
    slope = tan(p.LowerSlope) if low else -tan(p.UpperSlope)
    z0 = lower(p, 0) if low else upper(p, 0)
    return (p.JointBase - z0 * tan(p.SeamAngle)) / (1 + slope * tan(p.SeamAngle))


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
    low, high = track_split(p, True), track_split(p, False)
    modern = hasattr(p, "SeamAngle")
    wall = p.RackDepth - p.EndWall

    def build_side(side):
        half = p.HalfLane + a["width_delta"] / 2
        y = side * (half - p.RailReach / 2)
        dz = a["step"] + side * a["twist"]

        if hasattr(p, "KeyGap"):
            dz = float(np.clip(dz, -p.KeyGap, p.KeyGap))

        def box(label, x, z, l, h, angle=0, web=False, relief=0):
            w = p.SideWall if web else p.RailReach
            cy = side * (half + w / 2) if web else y
            if relief:
                w -= relief
                cy += side * relief / 2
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
        ha = getattr(p, "HeelSlope", p.LowerSlope)
        heel_z = lower(p, heel_x) + p.ReturnRadius / cos(ha)
        tx = heel_x + p.ReturnRadius * sin(ha)
        start = p.FrontCentre + p.CanDia / 2 * tan(p.LowerSlope / 2)
        extra = getattr(p, "StopExtra", 0)
        rail("pickup", -extra, p.BaseRise, start, p.BaseRise, p.BaseRise)
        lip_radius = p.EndWall * 0.42 if modern or hasattr(p, "KeyGap") else 0
        if lip_radius:
            out.append(
                f'<geom name="lipRound_{side}" type="cylinder" size="{mm(lip_radius, p.RailReach / 2)}" pos="{mm(getattr(p, "RimCenter", p.EndWall - lip_radius), y, p.BaseRise + p.LipRise - lip_radius)}" euler="{pi / 2} 0 0"/>'
            )
        if extra:
            # The stop grows toward the door. Keep the original inside radius.
            out.append(
                f'<geom name="lipOutside_{side}" type="cylinder" size="{mm(lip_radius, p.RailReach / 2)}" pos="{mm(lip_radius - extra, y, p.BaseRise + p.LipRise - lip_radius)}" euler="{pi / 2} 0 0"/>'
            )
            box(
                "lipTop",
                (p.EndWall - extra) / 2,
                p.BaseRise + p.LipRise - lip_radius / 2,
                p.EndWall + extra - 2 * lip_radius,
                lip_radius,
            )
        box(
            "lip",
            (p.EndWall - extra) / 2,
            (p.BaseRise + p.LipRise - lip_radius) / 2,
            p.EndWall + extra,
            p.BaseRise + p.LipRise - lip_radius,
        )
        if hasattr(p, "PickupRadius"):
            # Tangent facets, stopping at the beginning of the rounded lip.
            R = p.PickupRadius
            f = lip_radius
            last = np.arccos((R - p.LipRise + f) / (R + f))
            facets = case.get("pickup_facets", 24)
            for j in range(facets):
                angle = last * (j + 0.5) / facets
                box(
                    f"seat{j}",
                    p.FrontCentre - (R + 1) * sin(angle),
                    p.BaseRise + R - (R + 1) * cos(angle),
                    2 * R * tan(last / (2 * facets)),
                    2,
                    -angle,
                )
        lead = getattr(p, "LeadDepth", 0)
        if lead:
            # Shave the receiving edge of the front rail at the inclined joint.
            x = low - p.LeadRun
            rail("lower", start, lower(p, start), x, lower(p, x), 2)
            slope = tan(p.LowerSlope) - lead / p.LeadRun
            extra = lead * tan(p.SeamAngle) / (1 + slope * tan(p.SeamAngle))
            rail(
                "lead",
                x,
                lower(p, x),
                low + extra,
                lower(p, low) - lead + extra * slope,
                2,
            )
        else:
            rail("lower", start, lower(p, start), low, lower(p, low), 2)
        knee = getattr(p, "RampStart", tx)
        rail("return", low, lower(p, low) + dz, knee, lower(p, knee) + dz, 2)
        if knee < tx:
            rail("launch", knee, p.RampZ + dz, tx, lower(p, tx) + dz, 2)
        # Tangent facets around the internal heel. Avoid a convex hull across the turn.
        n = 16
        da = (pi / 2 - ha) / n
        for i in range(n):
            t = ha + (i + 0.5) * da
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
            high,
            upper(p, high),
            p.Divider,
        )
        nose_start = high
        depth = getattr(p, "UpperLead", 0)
        if depth:
            # The shaved receiving edge intersects the inclined split
            # slightly downstream of the original rail surface.
            run = 16
            slope = depth / run - tan(p.UpperSlope)
            start_lead = high + depth * tan(p.SeamAngle) / (
                1 + slope * tan(p.SeamAngle)
            )
            nose_start = high + run
            # Keep the original divider underside. Trim only the top face.
            thickness = p.Divider / cos(p.UpperSlope)
            bottom = high + thickness * tan(p.SeamAngle) / (
                1 - tan(p.UpperSlope) * tan(p.SeamAngle)
            )
            profile = [
                (start_lead, upper(p, high) - depth + (start_lead - high) * slope),
                (nose_start, upper(p, nose_start)),
                (
                    nose_start - p.Divider * sin(p.UpperSlope),
                    upper(p, nose_start) - p.Divider * cos(p.UpperSlope),
                ),
                (bottom, upper(p, bottom) - thickness),
            ]
            vertices = " ".join(
                mm(x, y + offset, z + dz)
                for x, z in profile
                for offset in (-p.RailReach / 2, p.RailReach / 2)
            )
            name = f"upperLead_{side}"
            assets.append(f'<mesh name="{name}" vertex="{vertices}"/>')
            out.append(f'<geom name="{name}" type="mesh" mesh="{name}"/>')
        rail(
            "nose",
            nose_start,
            upper(p, nose_start) + dz,
            nx,
            upper(p, nx) + dz,
            p.Divider,
        )
        if getattr(p, "EntryRise", 0):
            # A tapered bevel on the lip. If one rim drifts outward it rides
            # up the bevel instead of running into a vertical obstruction.
            name = f"bank_{side}"
            crest = getattr(p, "EntryCrest", 89)
            corners = [
                (getattr(p, "EntryStart", 64), 0, 0),
                (crest, p.EntryInset, 0),
                (getattr(p, "EntryEnd", 111), 0, 0),
                (crest, 0, p.EntryRise),
            ]
            if hasattr(p, "EntryCrest"):
                # Back the sloped faces with the solid material of the rail.
                # Identical exterior, avoids a paper-thin collision mesh.
                corners += [(x, inset, -2) for x, inset, _ in corners[:3]]
            vertices = " ".join(
                mm(x, side * (half - inset), upper(p, x) + rise)
                for x, inset, rise in corners
            )
            assets.append(f'<mesh name="{name}" vertex="{vertices}"/>')
            out.append(f'<geom name="{name}" type="mesh" mesh="{name}"/>')
        elif getattr(p, "EntryInset", 0):
            # Low guide on each loading lip. The throat lies between the two
            # frontmost packed stations. The last facet releases the can.
            points = [(42, 0), (75, 0.6), (89, p.EntryInset), (106, 0)]
            for j, ((x0, a0), (x1, a1)) in enumerate(itertools.pairwise(points)):
                name = f"entry{j}_{side}"
                corners = [(x0, -0.2), (x0, a0), (x1, a1), (x1, -0.2)]
                vertices = " ".join(
                    mm(x, side * (half - inset), z)
                    for x, inset in corners
                    for z in (103, p.EntryTop)
                )
                assets.append(f'<mesh name="{name}" vertex="{vertices}"/>')
                out.append(f'<geom name="{name}" type="mesh" mesh="{name}"/>')
        nz = upper(p, nx) - p.Divider / 2 / cos(p.UpperSlope) + dz
        if hasattr(p, "LengthTolerance") and not case.get("legacy_tip", False):
            # A single convex extrusion avoids the unstable nearly parallel
            # cylinder/cylinder contact at the packed eighth can. Keep the flat
            # land, both radii and full rail width. Chord error < 0.001 mm.
            if side == -1:
                offset = (p.Divider / 2 - r) / cos(p.UpperSlope)
                vertices = " ".join(
                    mm(r * cos(angle), edge, sign * (offset + r * sin(angle)))
                    for angle in np.linspace(0, pi, 65)
                    for sign in (-1, 1)
                    for edge in (-p.RailReach / 2, p.RailReach / 2)
                )
                assets.append(f'<mesh name="dividerTip" vertex="{vertices}"/>')
            out.append(
                f'<geom name="dividerTip_{side}" type="mesh" mesh="dividerTip" pos="{mm(nx, y, nz)}"/>'
            )
        elif modern or hasattr(p, "KeyGap"):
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

        def wedge(name, points, shift):
            relief = getattr(p, "BraceRelief", 0) if name.startswith("seam") else 0
            if name.startswith("frontBrace"):
                relief = getattr(p, "PickupRelief", 0)
            if (
                name.startswith("end")
                or name.startswith("seam")
                and name.endswith("_1")
            ):
                relief = getattr(p, "ReturnRelief", relief)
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

        # End guidance at the two bands and braces. Window edges are simplified.
        for label, x, u, shift in [
            ("front", 0, split, 0),
            ("back", split, p.RackDepth, dz),
        ]:
            lo = p.BraceZ - p.BraceRadius
            hi = p.BraceZ + p.BraceRadius
            if label == "front" and getattr(p, "PickupRelief", 0):
                start_pocket = p.EndWall if extra else 0
                if extra:
                    box(
                        "stopCheek",
                        (p.EndWall - extra) / 2,
                        lo / 2,
                        p.EndWall + extra,
                        lo,
                        web=True,
                    )
                center = (128 + start_pocket) / 2
                span = 128 - start_pocket
                box("pickupFoot", center, 7.5, span, 15, web=True)
                box(
                    "pickupWeb",
                    center,
                    (15 + lo) / 2,
                    span,
                    lo - 15,
                    web=True,
                    relief=p.PickupRelief,
                )
                box(label + "base", (128 + u) / 2, lo / 2, u - 128, lo, web=True)
            else:
                box(label + "base", (x + u) / 2, lo / 2 + shift, u - x, lo, web=True)
            x = max(x, p.JawInset)
            if hasattr(p, "FeedRelief"):
                # Square the can in the loading bay, then release both ends.
                relief = p.FeedRelief
                if label == "front":
                    box(
                        "mouthWall",
                        (x + 80) / 2,
                        (hi + p.GuideTop) / 2,
                        80 - x,
                        p.GuideTop - hi,
                        web=True,
                    )
                    points = [(41, 0), (57, p.MouthInset), (73, p.MouthInset), (80, 0)]
                    for j, ((x0, d0), (x1, d1)) in enumerate(
                        itertools.pairwise(points)
                    ):
                        name = f"mouth{j}_{side}"
                        vertices = " ".join(
                            mm(xx, side * (half - dd), z)
                            for xx, dd in [(x0, -0.2), (x0, d0), (x1, d1), (x1, -0.2)]
                            for z in (104, 122)
                        )
                        assets.append(f'<mesh name="{name}" vertex="{vertices}"/>')
                        out.append(f'<geom name="{name}" type="mesh" mesh="{name}"/>')
                    x = 80
                if getattr(p, "FlushSill", 0):
                    # Recessed wall backs a local ledge up to the running
                    # surface. Split the non-convex profile at every break.
                    if label == "front":
                        u = high
                    else:
                        x = high
                    box(
                        label + "top",
                        (x + u) / 2,
                        (hi + p.GuideTop) / 2 + shift,
                        u - x,
                        p.GuideTop - hi,
                        web=True,
                        relief=relief,
                    )

                    def ledge(t):
                        f = min(
                            (t - p.EntryStart) / (p.EntryCrest - p.EntryStart),
                            (p.EntryEnd - t) / (p.EntryEnd - p.EntryCrest),
                        )
                        return upper(p, min(t, p.NoseX)) + p.EntryRise * max(0, f)

                    intervals = [
                        x,
                        *(k for k in (p.EntryCrest, p.EntryEnd, p.NoseX) if x < k < u),
                        u,
                    ]
                    for j, (a0, a1) in enumerate(itertools.pairwise(intervals)):
                        wedge(
                            f"{label}sill{j}",
                            [(a0, hi), (a1, hi), (a1, ledge(a1)), (a0, ledge(a0))],
                            shift,
                        )
                    continue
                sill = getattr(p, "SillTop", 104) if label == "back" else 104
                box(
                    label + "sill",
                    (x + u) / 2,
                    (hi + sill) / 2 + shift,
                    u - x,
                    sill - hi,
                    web=True,
                )
                box(
                    label + "top",
                    (x + u) / 2,
                    (sill + p.GuideTop) / 2 + shift,
                    u - x,
                    p.GuideTop - sill,
                    web=True,
                    relief=relief,
                )
                continue
            box(
                label + "top",
                (x + u) / 2,
                (hi + p.GuideTop) / 2 + shift,
                u - x,
                p.GuideTop - hi,
                web=True,
            )

        if case.get("closed_turnaround"):
            end = p.RackDepth - p.RibbonBend + p.BraceRadius
            box(
                "closed",
                (split + end) / 2,
                p.BraceZ + dz,
                end - split,
                2 * p.BraceRadius,
                web=True,
                relief=getattr(p, "ReturnRelief", 0),
            )

        if hasattr(p, "KeeperHeight"):
            for label, x0, x1, d in [
                ("frontKeeper", p.KeeperStart, split, 0),
                ("rearKeeper", split, p.KeeperEnd, dz),
            ]:
                box(
                    label,
                    (x0 + x1) / 2,
                    p.BraceZ + d,
                    x1 - x0,
                    p.KeeperHeight,
                    web=True,
                )

        # Subdivide each inward semicircle into convex trapezoids, split at the seam.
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
            w = getattr(p, "SeamWaist", p.BraceWaist) / 2
            s0 = split + (p.BraceZ - z0) * tan(getattr(p, "SeamAngle", 0))
            s1 = split + (p.BraceZ - z1) * tan(getattr(p, "SeamAngle", 0))
            for sign in (-1, 1):
                wedge(
                    f"seam{j}_{sign}",
                    [
                        (s0, z0),
                        (split + sign * (w + u), z0),
                        (split + sign * (w + v), z1),
                        (s1, z1),
                    ],
                    dz if sign > 0 else 0,
                )
            x = p.RackDepth - p.RibbonBend + R
            wedge(
                f"end{j}",
                [(x - u, z0), (p.RackDepth, z0), (p.RackDepth, z1), (x - v, z1)],
                dz,
            )

    if modern and hasattr(p, "WebMin"):
        # The raised heel belongs to the narrow supporting lips only.
        # Keep the original v9 approximation reproducible for archived runs.
        def base_web(p, x):
            if hasattr(p, "KeeperHeight") or hasattr(p, "LeadDepth"):
                return p.RampZ + (x - p.RampStart) * tan(p.LowerSlope)
            return lower(p, x)

        for label, func, x0, x1, sx in [
            ("feedWeb", upper, p.FeedCutoff, p.TipCutoff, high),
            ("baseWeb", base_web, p.FloorCutoff, p.HeelCutoff, low),
        ]:
            for j, (x, u) in enumerate(((x0, sx), (sx, x1))):
                angle = atan2(func(p, u) - func(p, x), u - x)
                depth = p.WebDrop + p.WebMin / 2
                shift = a["step"] if j else 0
                cx = (x + u) / 2 + depth * sin(angle)
                cz = (func(p, x) + func(p, u)) / 2 - depth * cos(angle) + shift
                out.append(
                    f'<geom name="{label}{j}" type="box" size="{mm((u - x) / 2 / cos(angle), p.HalfLane - p.RailReach - p.WebBlend, p.WebMin / 2)}" pos="{mm(cx, 0, cz)}" euler="0 {-angle} 0"/>'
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
