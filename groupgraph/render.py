"""本地化渲染：自包含 HTML（内联 SVG + 内嵌 JSON，无任何 CDN 依赖）。

力导向布局为自研 Fruchterman–Reingold，种子固定、完全确定性——
快照测试需要逐字节可复现。斥力是 O(N^2)，测试图（百节点级）足够快；
大图的"首帧"耗时在 tools/benchmark.py 里用较少迭代轮数换速度
（文档说明，不参与对拍与快照）。
"""

from __future__ import annotations

import html
import json
import math
import random

from .model import Graph

DEFAULT_SEED = 7
DEFAULT_ITERATIONS = 40
_APPROX_THRESHOLD = 2000
PALETTE = [
    "#E63946",
    "#F1A208",
    "#2A9D8F",
    "#4361EE",
    "#B5179E",
    "#7209B7",
    "#3A606E",
    "#808000",
    "#D00000",
    "#FFBA08",
    "#6A4C93",
    "#1982C4",
]

_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<style>
body { background: #0f1620; color: #cfd8e3; font-family: "Segoe UI", sans-serif; margin: 24px; }
h1 { font-size: 18px; }
.meta { color: #8fa2b8; font-size: 12px; }
.legend { margin: 8px 0 12px; }
.chip { display: inline-block; padding: 2px 8px; margin-right: 6px; border-radius: 10px;
        font-size: 12px; color: #0f1620; font-weight: 600; }
svg { background: #141d29; border: 1px solid #2a3a4a; width: 960px; height: 720px; }
.lbl { fill: #cfd8e3; font-size: 8px; pointer-events: none; }
</style>
</head>
<body>
<h1>__TITLE__</h1>
<p class="meta">__META__</p>
<div class="legend">__LEGEND__</div>
<svg viewBox="0 0 960 720" xmlns="http://www.w3.org/2000/svg">__SVG__</svg>
<script id="gg-data" type="application/json">__PAYLOAD__</script>
</body>
</html>
"""


def layout_fr(
    und: dict[str, dict[str, float]],
    seed: int = DEFAULT_SEED,
    iterations: int = DEFAULT_ITERATIONS,
    width: float = 960.0,
    height: float = 720.0,
) -> dict[str, tuple[float, float]]:
    """Fruchterman–Reingold 布局。随机数种子固定，结果完全确定性。

    numpy 可用时走向量化路径（大图性能底线靠它）；不可用时回退
    纯 Python。两条路径各自确定性，但不要求跨路径逐字节一致——
    快照测试只断言结构（计数 / 分层 / 配色），不钉死坐标值。
    """
    nodes = sorted(und)
    n = len(nodes)
    if n == 0:
        return {}
    edges = [(u, v) for u in nodes for v in und[u] if v > u]
    try:
        import numpy  # noqa: F401  仅探测可用性，实际调用在 _layout_fr_numpy 内

        pos = _layout_fr_numpy(nodes, edges, seed, iterations, width, height)
    except ImportError:
        pos = _layout_fr_pure(nodes, edges, seed, iterations, width, height)
    # 统一转回 Python float：numpy float32 不可 JSON 序列化，且会污染快照
    return {u: (round(float(p[0]), 2), round(float(p[1]), 2)) for u, p in pos.items()}


def _layout_fr_pure(nodes, edges, seed, iterations, width, height):
    rng = random.Random(seed)
    n = len(nodes)
    pos = {u: [rng.uniform(0, width), rng.uniform(0, height)] for u in nodes}
    k = math.sqrt(width * height / n)
    kk = k * k
    temp = width / 10.0
    for _ in range(iterations):
        disp = {u: [0.0, 0.0] for u in nodes}
        for i in range(n):
            ui = nodes[i]
            for j in range(i + 1, n):
                uj = nodes[j]
                dx = pos[ui][0] - pos[uj][0]
                dy = pos[ui][1] - pos[uj][1]
                d2 = dx * dx + dy * dy or 1e-12
                f = kk / d2
                disp[ui][0] += dx * f
                disp[ui][1] += dy * f
                disp[uj][0] -= dx * f
                disp[uj][1] -= dy * f
        for u, v in edges:
            dx = pos[u][0] - pos[v][0]
            dy = pos[u][1] - pos[v][1]
            dist = math.sqrt(dx * dx + dy * dy) or 1e-12
            f = dist / k
            disp[u][0] -= dx * f
            disp[u][1] -= dy * f
            disp[v][0] += dx * f
            disp[v][1] += dy * f
        for u in nodes:
            d = math.hypot(disp[u][0], disp[u][1]) or 1e-12
            step = min(d, temp) / d
            pos[u][0] = min(width, max(0.0, pos[u][0] + disp[u][0] * step))
            pos[u][1] = min(height, max(0.0, pos[u][1] + disp[u][1] * step))
        temp *= 0.95
    return pos


def _layout_fr_numpy(nodes, edges, seed, iterations, width, height):
    """向量化 FR：斥力按行块广播计算。

    用 float32 元素级运算而非 einsum 高维张量：同样语义下省一半
    内存带宽。节点数超过 _APPROX_THRESHOLD 时，远场斥力改用网格
    质心近似（Barnes-Hut 思路的轻量化版本）：精度换速度，大图
    首帧才能守住 < 3s 的性能底线；小图仍走精确路径。
    """
    import numpy

    n = len(nodes)
    rng = numpy.random.RandomState(seed)
    pos = rng.uniform(0.0, [width, height], size=(n, 2)).astype(numpy.float32)
    k = math.sqrt(width * height / n)
    kk = numpy.float32(k * k)
    index = {u: i for i, u in enumerate(nodes)}
    ei = numpy.array([[index[u], index[v]] for u, v in edges], dtype=numpy.int64)
    temp = width / 10.0
    approx = n > _APPROX_THRESHOLD
    grid_g = max(1, math.isqrt(n // 16)) if approx else 0
    for _ in range(iterations):
        if approx:
            disp = _repulsion_grid(pos, kk, grid_g, width, height)
        else:
            disp = _repulsion_exact(pos, kk)
        if len(ei):
            du = pos[ei[:, 0]] - pos[ei[:, 1]]
            dist = numpy.sqrt(numpy.einsum("ij,ij->i", du, du)) + 1e-12
            g = du * (dist / k)[:, None]
            # bincount 是 C 层 scatter：比 add.at 在 20 万边量级快数倍
            for dim in (0, 1):
                w = g[:, dim]
                disp[:, dim] += numpy.bincount(ei[:, 1], weights=w, minlength=n)
                disp[:, dim] -= numpy.bincount(ei[:, 0], weights=w, minlength=n)
        step_len = numpy.sqrt(numpy.einsum("ij,ij->i", disp, disp)) + 1e-12
        scale = numpy.minimum(step_len, temp) / step_len
        pos += disp * scale[:, None]
        numpy.clip(pos, [0.0, 0.0], [width, height], out=pos)
        temp *= 0.95
    return {u: pos[i] for i, u in enumerate(nodes)}


def _repulsion_exact(pos, kk):
    """精确 O(N^2) 斥力（小图路径）：按行块广播，峰值内存几十 MB。"""
    import numpy

    n = len(pos)
    disp = numpy.zeros((n, 2), dtype=numpy.float32)
    block = 512
    for start in range(0, n, block):
        stop = min(start + block, n)
        dx = pos[start:stop, 0:1] - pos[None, :, 0]
        dy = pos[start:stop, 1:2] - pos[None, :, 1]
        d2 = dx * dx
        d2 += dy * dy
        d2 += numpy.float32(1e-12)
        f = kk / d2
        f[numpy.arange(stop - start), numpy.arange(start, stop)] = 0.0
        disp[start:stop, 0:1] = (f * dx).sum(axis=1, keepdims=True)
        disp[start:stop, 1:2] = (f * dy).sum(axis=1, keepdims=True)
    return disp


def _repulsion_grid(pos, kk, g, width, height):
    """网格远场近似斥力（大图路径）。

    远场按细胞质心聚合（Barnes-Hut 的粗粒度版），同细胞成员两两
    精确。空细胞 count≈0 自然无贡献；相邻细胞的质心误差由迭代
    自我修正，作为首帧/大图的近似足够好。
    """
    import numpy

    n = len(pos)
    cells = g * g
    cx = numpy.minimum((pos[:, 0] / width * g).astype(numpy.int64), g - 1)
    cy = numpy.minimum((pos[:, 1] / height * g).astype(numpy.int64), g - 1)
    cell = cy * g + cx
    count = numpy.bincount(cell, minlength=cells).astype(numpy.float32)
    safe_count = count + 1e-12
    cenx = numpy.bincount(cell, weights=pos[:, 0], minlength=cells) / safe_count
    ceny = numpy.bincount(cell, weights=pos[:, 1], minlength=cells) / safe_count
    # 远场：所有非本细胞按质心聚合，力随细胞成员数放大
    dx = pos[:, 0:1] - cenx[None, :]
    dy = pos[:, 1:2] - ceny[None, :]
    d2 = dx * dx
    d2 += dy * dy
    d2 += numpy.float32(1e-12)
    f = (kk * count[None, :]) / d2
    f[numpy.arange(n), cell] = 0.0
    disp = numpy.empty((n, 2), dtype=numpy.float32)
    disp[:, 0:1] = (f * dx).sum(axis=1, keepdims=True)
    disp[:, 1:2] = (f * dy).sum(axis=1, keepdims=True)
    # 近场：同细胞成员两两精确（平均只有几个成员，开销很小）
    order = numpy.argsort(cell, kind="stable")
    counts = count.astype(numpy.int64)
    starts = numpy.zeros(cells + 1, dtype=numpy.int64)
    numpy.cumsum(counts, out=starts[1:])
    for c in range(cells):
        m = counts[c]
        if m <= 1:
            continue
        members = order[starts[c] : starts[c] + m]
        p = pos[members]
        ddx = p[:, 0:1] - p[None, :, 0]
        ddy = p[:, 1:2] - p[None, :, 1]
        dd2 = ddx * ddx + ddy * ddy + numpy.float32(1e-12)
        ff = kk / dd2
        ff[numpy.arange(m), numpy.arange(m)] = 0.0
        disp[members, 0:1] += (ff * ddx).sum(axis=1, keepdims=True)
        disp[members, 1:2] += (ff * ddy).sum(axis=1, keepdims=True)
    return disp


def build_render_data(
    graph: Graph,
    communities: dict[str, int] | None = None,
    seed: int = DEFAULT_SEED,
    iterations: int = DEFAULT_ITERATIONS,
) -> dict:
    """组装渲染产物结构：节点（含位置/分层/配色）、边、分层图例、元信息。"""
    und = graph.undirected_adj()
    pos = layout_fr(und, seed=seed, iterations=iterations)
    comm = communities if communities is not None else {u: 0 for u in graph.nodes}
    layers = sorted(set(comm.values()))
    layer_of = {c: i for i, c in enumerate(layers)}
    deg = {u: sum(und[u].values()) for u in und}
    max_deg = max(deg.values()) if deg else 1.0
    nodes = []
    for u in sorted(graph.nodes):
        c = comm.get(u, 0)
        li = layer_of[c]
        x, y = pos.get(u, (0.0, 0.0))
        nodes.append(
            {
                "id": u,
                "label": graph.nodes[u],
                "community": c,
                "layer": li,
                "color": PALETTE[li % len(PALETTE)],
                "x": x,
                "y": y,
                "size": round(4.0 + 10.0 * math.sqrt(deg.get(u, 0.0) / max_deg), 2),
            }
        )
    und_edges = [(u, v, und[u][v]) for u in sorted(und) for v in sorted(und[u]) if v > u]
    max_w = max((w for _, _, w in und_edges), default=1.0) or 1.0
    edges = []
    for u, v, w in und_edges:
        edges.append(
            {
                "src": u,
                "dst": v,
                "weight": round(w, 3),
                "width": round(0.5 + 1.5 * math.sqrt(w / max_w), 2),
            }
        )
    return {
        "meta": {
            "seed": seed,
            "iterations": iterations,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "layer_count": len(layers),
        },
        "layers": [
            {"id": i, "community": c, "color": PALETTE[i % len(PALETTE)]}
            for i, c in enumerate(layers)
        ],
        "nodes": nodes,
        "edges": edges,
    }


def render_html(data: dict, title: str = "GroupGraph 群聊图谱") -> str:
    """把渲染产物结构打包成自包含 HTML（内联 SVG，无外部依赖）。"""
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    pos = {n["id"]: (n["x"], n["y"]) for n in data["nodes"]}
    parts = []
    for e in data["edges"]:
        x1, y1 = pos[e["src"]]
        x2, y2 = pos[e["dst"]]
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#3a4a5a"'
            f' stroke-width="{e["width"]}" data-src="{html.escape(e["src"])}"'
            f' data-dst="{html.escape(e["dst"])}"/>'
        )
    for n in data["nodes"]:
        label = html.escape(n["label"])
        nid = html.escape(n["id"])
        parts.append(
            f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["size"]}" fill="{n["color"]}"'
            f' data-id="{nid}" data-community="{n["community"]}" data-layer="{n["layer"]}">'
            f"<title>{label}（{nid}）</title></circle>"
        )
        parts.append(f'<text x="{n["x"]}" y="{n["y"]}" class="lbl">{label}</text>')
    legend = " ".join(
        f'<span class="chip" style="background:{lay["color"]}">社区 {lay["community"]}</span>'
        for lay in data["layers"]
    )
    meta = (
        f"节点 {data['meta']['node_count']} · 边 {data['meta']['edge_count']}"
        f" · 分层 {data['meta']['layer_count']} · 种子 {data['meta']['seed']}"
    )
    return (
        _TEMPLATE.replace("__TITLE__", html.escape(title))
        .replace("__META__", meta)
        .replace("__LEGEND__", legend)
        .replace("__SVG__", "".join(parts))
        .replace("__PAYLOAD__", payload)
    )


def render_to_file(
    graph: Graph,
    path: str,
    communities: dict[str, int] | None = None,
    seed: int = DEFAULT_SEED,
    title: str = "GroupGraph 群聊图谱",
) -> None:
    data = build_render_data(graph, communities, seed=seed)
    text = render_html(data, title=title)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
