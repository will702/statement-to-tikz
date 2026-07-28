"""Deterministic TikZ emission from a SolvedScene."""

from __future__ import annotations

import math

from statement_to_tikz.ir import CircleDef, SolvedScene


def _fmt(x: float) -> str:
    return f"{x:.4f}".rstrip("0").rstrip(".")


def _coord(scene: SolvedScene, name: str) -> str:
    x, y = scene.coordinates[name]
    return f"({_fmt(x)},{_fmt(y)})"


def _circle_center_radius(
    scene: SolvedScene, circle: CircleDef
) -> tuple[tuple[float, float], float] | None:
    coords = scene.coordinates
    if circle.center is not None and circle.center in coords:
        cx, cy = coords[circle.center]
        if circle.radius is not None:
            return (cx, cy), float(circle.radius)
        if circle.through:
            for p in circle.through:
                if p in coords:
                    px, py = coords[p]
                    return (cx, cy), math.hypot(px - cx, py - cy)
        # radius from any drawn point on circle constraints — try segments' points
        return (cx, cy), 1.0

    if circle.through and len(circle.through) >= 3:
        a, b, c = circle.through[:3]
        if not all(p in coords for p in (a, b, c)):
            return None
        ax, ay = coords[a]
        bx, by = coords[b]
        cx, cy = coords[c]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-12:
            return None
        ux = (
            (ax**2 + ay**2) * (by - cy)
            + (bx**2 + by**2) * (cy - ay)
            + (cx**2 + cy**2) * (ay - by)
        ) / d
        uy = (
            (ax**2 + ay**2) * (cx - bx)
            + (bx**2 + by**2) * (ax - cx)
            + (cx**2 + cy**2) * (bx - ax)
        ) / d
        r = math.hypot(ax - ux, ay - uy)
        return (ux, uy), r
    return None


def emit_tikzpicture(scene: SolvedScene) -> str:
    """Return the body of a tikzpicture (no document wrapper)."""
    ir = scene.ir
    lines: list[str] = []
    lines.append("% mode: " + scene.mode.value)
    lines.append(f"% max_residual: {scene.max_residual:.6g}")
    lines.append(r"\begin{tikzpicture}[scale=1, every node/.style={font=\small}]")

    # Coordinates
    for name, (x, y) in sorted(scene.coordinates.items()):
        lines.append(rf"  \coordinate ({name}) at ({_fmt(x)},{_fmt(y)});")

    # Circles first (background)
    for circ in ir.circles:
        if not circ.draw:
            continue
        cr = _circle_center_radius(scene, circ)
        if cr is None:
            continue
        (cx, cy), r = cr
        lines.append(
            rf"  \draw ({_fmt(cx)},{_fmt(cy)}) circle[radius={_fmt(r)}];"
        )

    # Infinite-ish lines
    for ln in ir.lines:
        if not ln.draw:
            continue
        if ln.a not in scene.coordinates or ln.b not in scene.coordinates:
            continue
        ax, ay = scene.coordinates[ln.a]
        bx, by = scene.coordinates[ln.b]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L, dy / L
        ext = 1.5
        x1, y1 = ax - ext * ux, ay - ext * uy
        x2, y2 = bx + ext * ux, by + ext * uy
        lines.append(
            rf"  \draw[thin] ({_fmt(x1)},{_fmt(y1)}) -- ({_fmt(x2)},{_fmt(y2)});"
        )

    # Segments
    for seg in ir.segments:
        if not seg.draw:
            continue
        if seg.a not in scene.coordinates or seg.b not in scene.coordinates:
            continue
        lines.append(rf"  \draw ({seg.a}) -- ({seg.b});")

    # Angle marks
    for mark in ir.angle_marks:
        if not all(p in scene.coordinates for p in (mark.vertex, mark.a, mark.b)):
            continue
        if mark.right_angle:
            lines.append(
                rf"  \draw ({mark.vertex}) -- ($({mark.vertex})!0.25!({mark.a})$) "
                rf"-- ($($({mark.vertex})!0.25!({mark.a})$)!0.5!($({mark.vertex})!0.25!({mark.b})$)$) "
                rf"-- ($({mark.vertex})!0.25!({mark.b})$) -- cycle;"
            )
        else:
            lines.append(
                rf"  \draw pic[draw, angle radius=0.35cm] "
                rf"{{angle = {mark.a}--{mark.vertex}--{mark.b}}};"
            )
            if mark.label:
                lines.append(
                    rf"  \node at ($({mark.vertex})!0.55!($({mark.a})!0.5!({mark.b})$)$) "
                    rf"{{{mark.label}}};"
                )

    # Point dots + labels
    for lb in ir.labels:
        if lb.point not in scene.coordinates:
            continue
        text = lb.text if lb.text is not None else lb.point
        lines.append(rf"  \fill ({lb.point}) circle[radius=1.2pt];")
        lines.append(
            rf"  \node[{lb.position}] at ({lb.point}) {{{text}}};"
        )

    # Ensure unlabeled points still get a dot
    labeled = {lb.point for lb in ir.labels}
    for name in scene.coordinates:
        if name not in labeled:
            lines.append(rf"  \fill ({name}) circle[radius=1.2pt];")
            lines.append(rf"  \node[above right] at ({name}) {{{name}}};")

    lines.append(r"\end{tikzpicture}")
    return "\n".join(lines)


def emit_standalone_tex(scene: SolvedScene) -> str:
    body = emit_tikzpicture(scene)
    return "\n".join(
        [
            r"\documentclass[11pt]{article}",
            r"\usepackage[margin=1cm]{geometry}",
            r"\usepackage{tikz}",
            r"\usetikzlibrary{calc,angles,quotes}",
            r"\pagestyle{empty}",
            r"\begin{document}",
            r"\begin{center}",
            body,
            r"\end{center}",
            r"\end{document}",
            "",
        ]
    )
