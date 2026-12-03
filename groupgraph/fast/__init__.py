"""可选 graph-tool 加速路径（pip extras [fast]，仅 Linux/macOS）。

Windows 上 graph-tool 不可用属于预期缺省：is_available() 返回 False，
相关测试自动 skip（规范：不许让它们在 Windows 上红）。
"""

from __future__ import annotations

import platform


def is_available() -> bool:
    if platform.system() == "Windows":
        return False
    try:
        import graph_tool  # noqa: F401
    except Exception:
        return False
    return True


def require() -> None:
    if not is_available():
        raise RuntimeError(
            "graph-tool 不可用：仅在 Linux/macOS 通过 pip install 'groupgraph[fast]' 安装，"
            "Windows 请使用默认纯 Python 路径"
        )


def pagerank_fast(adj: dict[str, dict[str, float]], alpha: float = 0.85) -> dict[str, float]:
    """graph-tool 加速的 PageRank，接口与 groupgraph.pagerank 对齐。"""
    require()
    from graph_tool import Graph as GTGraph
    from graph_tool.centrality import pagerank as gt_pagerank

    nodes = sorted(adj)
    index = {u: i for i, u in enumerate(nodes)}
    g = GTGraph(directed=True)
    g.add_vertex(len(nodes))
    weight = g.new_edge_property("double")
    for u in nodes:
        for v, w in adj[u].items():
            e = g.add_edge(index[u], index[v])
            weight[e] = w
    pr = gt_pagerank(g, weight=weight, damping=alpha)
    return {u: float(pr[index[u]]) for u in nodes}
