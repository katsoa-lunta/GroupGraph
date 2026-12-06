"""Render the README social-graph demo from the committed synthetic fixture.

Run from the repository root after installing the development extras:
    python tools/make_demo_image.py

The layout comes from GroupGraph's own deterministic Fruchterman-Reingold
renderer. Node colors come from our Louvain implementation, node sizes from
our PageRank implementation, and the NMI caption is measured against NetworkX.
No real chat data is read or embedded.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from groupgraph.build import parse_export  # noqa: E402
from groupgraph.community import louvain  # noqa: E402
from groupgraph.metrics import nmi  # noqa: E402
from groupgraph.pagerank import pagerank  # noqa: E402
from groupgraph.render import build_render_data  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "graphs" / "core_small.json"
OUTPUT = ROOT / "docs" / "demo.png"
WIDTH, HEIGHT = 1920, 1280
SCALE = 2
COLORS = ("#55D6BE", "#8DA2FB", "#F9C74F", "#F78C9F", "#B69CFF", "#70C1FF")
PLOT = (110.0, 300.0, 1445.0, 1055.0)


def _box(values):
    return tuple(round(value * SCALE) for value in values)


def _font(size: int, bold: bool = False):
    names = ("segoeuib.ttf", "segoeui.ttf") if bold else ("segoeui.ttf", "segoeuib.ttf")
    candidates = [Path("C:/Windows/Fonts") / name for name in names]
    if bold:
        candidates.extend(
            [
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
            ]
        )
    else:
        candidates.extend(
            [
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
            ]
        )
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size * SCALE)
    return ImageFont.load_default(size=size * SCALE)


def _text(draw, xy, text, font, fill, anchor=None):
    kwargs = {"anchor": anchor} if anchor else {}
    draw.text(_box(xy), text, font=font, fill=fill, **kwargs)


def _rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _networkx_communities(und):
    try:
        import networkx as nx
    except ImportError as exc:
        raise SystemExit("NetworkX is required; install the development extras first.") from exc

    reference = nx.Graph()
    reference.add_nodes_from(und)
    for src, neighbors in und.items():
        for dst, weight in neighbors.items():
            if dst > src:
                reference.add_edge(src, dst, weight=weight)
    sets = nx.community.louvain_communities(reference, weight="weight", seed=42)
    ordered = sorted((sorted(group) for group in sets), key=lambda group: group[0])
    return {node: index for index, group in enumerate(ordered) for node in group}


def _background():
    image = Image.new("RGBA", (WIDTH * SCALE, HEIGHT * SCALE))
    draw = ImageDraw.Draw(image)
    top = (7, 15, 29)
    bottom = (13, 27, 46)
    for y in range(HEIGHT * SCALE):
        ratio = y / (HEIGHT * SCALE - 1)
        color = tuple(round(a + (b - a) * ratio) for a, b in zip(top, bottom)) + (255,)
        draw.line((0, y, WIDTH * SCALE, y), fill=color)

    glow = Image.new("RGBA", image.size)
    gd = ImageDraw.Draw(glow)
    gd.ellipse(_box((-260, -330, 710, 590)), fill=(64, 211, 190, 28))
    gd.ellipse(_box((1330, -250, 2200, 590)), fill=(112, 132, 255, 25))
    gd.ellipse(_box((1180, 850, 2060, 1580)), fill=(249, 199, 79, 12))
    glow = glow.filter(ImageFilter.GaussianBlur(150 * SCALE))
    return Image.alpha_composite(image, glow)


def _project_positions(nodes):
    raw = {node["id"]: (node["x"], node["y"]) for node in nodes}
    min_x = min(x for x, _ in raw.values())
    max_x = max(x for x, _ in raw.values())
    min_y = min(y for _, y in raw.values())
    max_y = max(y for _, y in raw.values())
    left, top, right, bottom = PLOT

    def project(node_id):
        x, y = raw[node_id]
        px = (x - min_x) / (max_x - min_x or 1.0)
        py = (y - min_y) / (max_y - min_y or 1.0)
        return left + px * (right - left), top + py * (bottom - top)

    return {node_id: project(node_id) for node_id in raw}


def _draw_network(image, data, ranks):
    positions = _project_positions(data["nodes"])
    community = {node["id"]: node["layer"] for node in data["nodes"]}

    grid = Image.new("RGBA", image.size)
    grid_draw = ImageDraw.Draw(grid)
    left, top, right, bottom = PLOT
    for x in range(round(left), round(right) + 1, 70):
        for y in range(round(top), round(bottom) + 1, 70):
            grid_draw.ellipse(_box((x - 1, y - 1, x + 1, y + 1)), fill=(130, 151, 177, 18))
    image.alpha_composite(grid)

    edges = Image.new("RGBA", image.size)
    edge_draw = ImageDraw.Draw(edges)
    max_weight = max((edge["weight"] for edge in data["edges"]), default=1.0)
    for edge in data["edges"]:
        src, dst = edge["src"], edge["dst"]
        same = community[src] == community[dst]
        base = _rgb(COLORS[community[src] % len(COLORS)]) if same else (100, 116, 139)
        color = tuple(round(0.65 * c + 0.35 * s) for c, s in zip(base, (100, 116, 139)))
        alpha = 42 if same else 68
        width = max(1, round((0.45 + 0.7 * math.sqrt(edge["weight"] / max_weight)) * SCALE))
        edge_draw.line(
            _box((*positions[src], *positions[dst])),
            fill=color + (alpha,),
            width=width,
        )
    image.alpha_composite(edges)

    ordered = sorted(data["nodes"], key=lambda node: ranks[node["id"]])
    min_rank = ranks[ordered[0]["id"]]
    max_rank = ranks[ordered[-1]["id"]]
    spread = max_rank - min_rank or 1.0
    radii = {
        node["id"]: 6.5 + 15.0 * ((ranks[node["id"]] - min_rank) / spread) ** 0.65
        for node in ordered
    }

    glow = Image.new("RGBA", image.size)
    glow_draw = ImageDraw.Draw(glow)
    for node in ordered:
        x, y = positions[node["id"]]
        radius = radii[node["id"]]
        color = _rgb(COLORS[node["layer"] % len(COLORS)])
        glow_draw.ellipse(
            _box((x - radius - 6, y - radius - 6, x + radius + 6, y + radius + 6)),
            fill=color + (48,),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(5 * SCALE))
    image.alpha_composite(glow)

    draw = ImageDraw.Draw(image)
    for node in ordered:
        x, y = positions[node["id"]]
        radius = radii[node["id"]]
        color = _rgb(COLORS[node["layer"] % len(COLORS)])
        draw.ellipse(
            _box((x - radius, y - radius, x + radius, y + radius)),
            fill=color + (255,),
            outline=(226, 232, 240, 205),
            width=max(1, SCALE),
        )
        draw.ellipse(
            _box((x - radius * 0.45, y - radius * 0.55, x - radius * 0.05, y - radius * 0.15)),
            fill=(255, 255, 255, 85),
        )

    label_font = _font(13, bold=True)
    for node in sorted(data["nodes"], key=lambda item: ranks[item["id"]], reverse=True)[:3]:
        node_id = node["id"]
        x, y = positions[node_id]
        radius = radii[node_id]
        tx = min(x + radius + 9, PLOT[2] - 58)
        ty = max(y - 8, PLOT[1] + 8)
        bounds = draw.textbbox(_box((tx, ty)), node_id, font=label_font)
        pad = 5 * SCALE
        draw.rounded_rectangle(
            (bounds[0] - pad, bounds[1] - pad, bounds[2] + pad, bounds[3] + pad),
            radius=5 * SCALE,
            fill=(7, 15, 29, 220),
        )
        draw.text(_box((tx, ty)), node_id, font=label_font, fill=(226, 232, 240, 255))


def _draw_sidebar(image, data, score):
    draw = ImageDraw.Draw(image)
    x = 1510
    small = _font(13, bold=True)
    body = _font(17)
    heading = _font(20, bold=True)
    muted = (148, 163, 184, 255)
    bright = (226, 232, 240, 255)

    _text(draw, (x, 310), "LOUVAIN COMMUNITIES", small, muted)
    counts = Counter(node["layer"] for node in data["nodes"])
    for index, layer in enumerate(sorted(counts)):
        y = 360 + index * 92
        color = _rgb(COLORS[layer % len(COLORS)])
        draw.ellipse(_box((x, y + 2, x + 18, y + 20)), fill=color + (255,))
        _text(draw, (x + 34, y - 3), f"Community {layer + 1:02d}", heading, bright)
        _text(draw, (x + 34, y + 30), f"{counts[layer]} nodes", body, muted)

    draw.line(_box((x, 635, 1808, 635)), fill=(51, 65, 85, 255), width=SCALE)
    _text(draw, (x, 674), "NODE SIZE / PAGERANK", small, muted)
    draw.ellipse(_box((x + 2, 716, x + 16, 730)), fill=(141, 162, 251, 255))
    draw.ellipse(_box((x + 105, 704, x + 139, 738)), fill=(85, 214, 190, 255))
    _text(draw, (x, 752), "lower", body, muted)
    _text(draw, (x + 101, 752), "higher", body, muted)
    _text(draw, (x, 797), "Top 3 nodes are labeled", _font(14), muted)

    draw.rounded_rectangle(
        _box((1492, 858, 1824, 1042)),
        radius=18 * SCALE,
        fill=(20, 35, 57, 255),
        outline=(51, 65, 85, 255),
        width=SCALE,
    )
    _text(draw, (x, 884), "REFERENCE CHECK", small, muted)
    _text(draw, (x, 920), f"NMI {score:.3f}", _font(34, bold=True), bright)
    _text(draw, (x, 974), "vs NetworkX Louvain", body, muted)
    _text(draw, (x, 1007), "Label-permutation invariant", _font(14), muted)


def make_image(fixture: Path, output: Path):
    graph = parse_export(fixture)
    und = graph.undirected_adj()
    communities = louvain(und)
    reference = _networkx_communities(und)
    score = nmi(communities, reference)
    if score < 0.99:
        raise RuntimeError(f"Louvain cross-check failed: NMI={score:.6f}")
    ranks, _ = pagerank(graph, tol=1e-12)
    data = build_render_data(graph, communities, iterations=120)

    image = _background()
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        _box((64, 245, 1856, 1158)),
        radius=28 * SCALE,
        fill=(13, 26, 44, 235),
        outline=(43, 61, 83, 255),
        width=SCALE,
    )

    _text(
        draw,
        (88, 42),
        "GROUPGRAPH  /  SYNTHETIC FIXTURE",
        _font(14, bold=True),
        (85, 214, 190, 255),
    )
    _text(draw, (84, 79), "GroupGraph", _font(62, bold=True), (241, 245, 249, 255))
    subtitle = (
        f"{data['meta']['node_count']} nodes · {data['meta']['layer_count']} communities · "
        f"Louvain NMI={score:.1f} vs NetworkX"
    )
    _text(draw, (88, 165), subtitle, _font(25), (165, 180, 201, 255))

    draw.rounded_rectangle(
        _box((1550, 80, 1832, 132)),
        radius=26 * SCALE,
        fill=(19, 46, 57, 255),
        outline=(45, 98, 104, 255),
        width=SCALE,
    )
    _text(draw, (1691, 106), "NO CDN · NO CLOUD", _font(15, bold=True), (108, 222, 204, 255), "mm")

    _draw_network(image, data, ranks)
    draw = ImageDraw.Draw(image)
    _text(
        draw,
        (112, 1101),
        "COLOR = Louvain community     SIZE = PageRank     EDGES = weighted interactions",
        _font(14),
        (126, 143, 166, 255),
    )
    _draw_sidebar(image, data, score)

    draw = ImageDraw.Draw(image)
    _text(
        draw,
        (86, 1210),
        "Synthetic data only · fixture seed 20240520 · deterministic FR layout",
        _font(15),
        (126, 143, 166, 255),
    )
    _text(
        draw,
        (1834, 1210),
        "github.com/katsoa-lunta/GroupGraph",
        _font(15),
        (126, 143, 166, 255),
        "ra",
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    final = image.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    final.save(output, format="PNG", optimize=True)
    return data, score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE, help="synthetic export JSON")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="destination PNG")
    args = parser.parse_args()
    data, score = make_image(args.fixture.resolve(), args.output.resolve())
    print(
        f"Wrote {args.output.resolve()} — {data['meta']['node_count']} nodes, "
        f"{data['meta']['edge_count']} undirected edges, NMI={score:.6f}"
    )


if __name__ == "__main__":
    main()
