import math

from geometry import Segment, Vector, make_rotation, make_scale

# ---------------------------------------------------------- text report


def text_report(structure):
    nodes = [node_text(structure, node) for node in structure.nodes]
    bars = [bar_text(bar) for bar in structure.bars]
    return "\n".join(nodes + ["-" * 42, "\n"] + bars)


def node_text(structure, node):
    lines = [
        f"NODE {node.id}",
        f"\toriginal position: {node.position.fmt(4)}",
        f"\tdisplacement: {node.disp.fmt(4)}",
        f"\tdisplaced position: {node.displaced_pos().fmt(4)}",
    ]
    if node.is_constrained:
        lines.append(f"\treaction: {structure.reaction(node).fmt(4)}")
    return "\n".join(lines) + "\n"


def bar_text(bar):
    kind = "⊕ TENSION" if bar.stress >= 0 else "⊖ COMPRESSION"
    return "\n".join([
        f"BAR {bar.id} ({bar.start.id} ➜ {bar.end.id}) : {kind}",
        f"\tΔl (elongation) = {round(bar.elongation, 4)}",
        f"\tϵ  (strain)     = {bar.strain:.3e}",
        f"\tσ  (stress)     = {round(bar.stress, 4)}\n",
    ])


# ---------------------------------------------------------- SVG diagram

MARGIN, NODE_RADIUS, STROKE, ARROW = 170, 5, 4, 14
FONT, FONT_SIZE = "sans-serif", 14
COLORS = {
    "node": "#354595",
    "back": "#FFFFFF",
    "tension": "#005005",
    "compression": "#BB2727",
    "original": "#D5DBF8",
    "load": "#FFC046",
    "reaction": "#4A0072",
}
X_AXIS = Vector(1, 0)


def svg_diagram(structure, args):
    bars = structure.bars
    original = [] if args.no_draw_original else [
        bar_line(bar.original_geometry, COLORS["original"], bar) for bar in bars
    ]
    final = [bar_line(bar.final_geometry(args.disp_scale), bar_color(bar), bar) for bar in bars]
    stresses = [bar_stress(bar, args.disp_scale) for bar in bars]
    nodes = [node_svg(node, args.disp_scale) for node in structure.nodes]
    reactions = [
        vector_svg(node.displaced_pos(args.disp_scale), structure.reaction(node),
                   COLORS["reaction"], args.load_scale)
        for node in structure.nodes if node.is_constrained
    ]
    loads = [
        group([vector_svg(node.displaced_pos(args.disp_scale), load, COLORS["load"],
                          args.load_scale) for load in node.loads])
        for node in structure.nodes if node.loads
    ]
    # Later elements are drawn on top of earlier ones
    content = "\n\t".join(original + final + stresses + nodes + reactions + loads)
    x, y, w, h = view_box(structure, args.scale)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1"\n'
        f'     width="{w}"\n'
        f'     height="{h}"\n'
        f'     viewBox="{x} {y} {w} {h}"\n'
        '     transform="matrix(1 0 0 -1 0 0)">\n'  # flip y so it points up
        f"    {content}\n"
        "</svg>"
    )


def view_box(structure, scale):
    points = [node.displaced_pos(scale) for node in structure.nodes]
    min_x, max_x = min(p.x for p in points), max(p.x for p in points)
    min_y, max_y = min(p.y for p in points), max(p.y for p in points)
    # NOTE: `max_y - min_x` (not min_y) reproduces a bug in the original book
    # code, kept so the output is identical. The correct value is max_y - min_y.
    width, height = max_x - min_x, max_y - min_x
    return min_x - MARGIN, min_y - MARGIN, 2 * MARGIN + width, 2 * MARGIN + height


def bar_color(bar):
    return COLORS["tension"] if bar.stress >= 0 else COLORS["compression"]


def bar_line(segment, color, bar):
    width = math.sqrt(bar.section)
    return line(segment, f'stroke="{color}" stroke-width="{width}"')


def bar_stress(bar, disp_scale):
    geometry = bar.final_geometry(disp_scale)
    position = geometry.middle.displaced(geometry.normal_versor, 10)
    angle = geometry.direction_versor.angle_to(X_AXIS)
    return caption(f"σ = {round(bar.stress, 4)}", position, angle, bar_color(bar))


def node_svg(node, disp_scale):
    pos = node.displaced_pos(disp_scale)
    circle = (
        f'<circle cx="{pos.x}" cy="{pos.y}" r="{NODE_RADIUS}" stroke-width="{STROKE}" '
        f'stroke="{COLORS["node"]}" fill="{COLORS["back"]}"/>'
    )
    label_pos = pos.displaced(Vector(NODE_RADIUS, NODE_RADIUS))
    return group([circle, caption(f"{node.id}", label_pos, 0, COLORS["node"])])


def vector_svg(position, vector, color, scale):
    # Arrow ending at `position`, with a label showing the vector's value
    segment = Segment(position.displaced(vector, -scale), position)
    label_pos = segment.start.displaced(segment.normal_versor, 10)
    attrs = f'stroke="{color}" stroke-width="{STROKE}" fill="none"'
    return group([
        arrow(segment, attrs),
        caption(vector.fmt(2), label_pos, vector.angle_to(X_AXIS), color),
    ])


# ------------------------------------------------------- SVG primitives


def line(seg, attrs=""):
    return f'<line x1="{seg.start.x}" y1="{seg.start.y}" x2="{seg.end.x}" y2="{seg.end.y}" {attrs}/>'


def group(items, attrs=""):
    content = "\n\t".join(items)
    return f"<g {attrs}>\n    {content}\n</g>"


def arrow(seg, attrs):
    direction = seg.direction_vector
    back = direction.opposite().with_length(ARROW)
    side = direction.perpendicular().with_length(ARROW / 2.0)
    head = [seg.end.displaced(back + side), seg.end, seg.end.displaced(back + side.opposite())]
    points = " ".join(f"{p.x},{p.y}" for p in head)
    return group([line(seg), f'<polyline points="{points}" />'], attrs)


def caption(text, pos, angle, color):
    # Rotate the text, then flip it back upright (the whole image is y-flipped)
    transform = make_rotation(angle, pos).then(make_scale(1, -1, pos))
    attrs = (
        f'fill="{color}" transform="matrix({transform})" '
        f'font-family="{FONT}" font-size="{FONT_SIZE}px"'
    )
    return f'<text x="{pos.x}" y="{pos.y}" dx="0" dy="0" {attrs}>\n    {text}\n</text>'
