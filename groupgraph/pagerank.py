"""自研 PageRank：幂迭代，语义与 networkx 参考实现对齐（对拍门禁）。

对齐点（不一致时默认信 networkx，分歧原因写在这里）：
- 阻尼系数 alpha=0.85，出边按权重归一，与 networkx 默认一致；
- 悬空节点（无出边）的权重按均匀向量重新分配，networkx 默认
  dangling=personalization（均匀），本实现一致；
- 收敛判据：新旧向量 L1 距离 < N * tol，与 networkx 内部判据一致。

增量取舍：图只增加少量边时，旧向量仍在新不动点附近，用它 warm
start 通常只需冷启动几分之一的迭代次数。增量接口不做任何近似——
近似会引入与全量不一致的误差，对拍就会红；warm start 最坏情况
只是回到冷启动的迭代次数，不会更慢。
"""

from __future__ import annotations

from .model import Graph

DEFAULT_ALPHA = 0.85
DEFAULT_TOL = 1e-9
DEFAULT_MAX_ITER = 200


def _uniform(nodes: list[str]) -> dict[str, float]:
    n = len(nodes)
    return {u: 1.0 / n for u in nodes}


def pagerank(
    graph: Graph,
    alpha: float = DEFAULT_ALPHA,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    initial: dict[str, float] | None = None,
) -> tuple[dict[str, float], int]:
    """幂迭代 PageRank。返回 (排名向量, 实际迭代次数)。"""
    nodes = sorted(graph.nodes)
    n = len(nodes)
    if n == 0:
        return {}, 0
    out_sum = {u: sum(graph.adj.get(u, {}).values()) for u in nodes}
    dangling = [u for u in nodes if out_sum[u] == 0.0]
    x = dict(initial) if initial else _uniform(nodes)
    total = sum(x.get(u, 0.0) for u in nodes)
    if total <= 0.0:
        x = _uniform(nodes)
    else:
        # 兜底：增量场景下旧向量可能缺新节点、含已删节点，归一化
        # 到合法分布再继续迭代（缺失节点按 0 处理，随迭代被填充）。
        x = {u: x.get(u, 0.0) / total for u in nodes}
    base = (1.0 - alpha) / n
    for it in range(1, max_iter + 1):
        dangling_share = sum(x[u] for u in dangling) / n
        nxt = {v: base + alpha * dangling_share for v in nodes}
        for u in nodes:
            xu = x[u]
            if xu == 0.0 or out_sum[u] == 0.0:
                continue
            row = graph.adj.get(u, {})
            for v, w in row.items():
                nxt[v] += alpha * xu * w / out_sum[u]
        err = sum(abs(nxt[u] - x[u]) for u in nodes)
        x = nxt
        if err < n * tol:
            return x, it
    return x, max_iter


def pagerank_incremental(
    graph: Graph,
    prev_rank: dict[str, float],
    alpha: float = DEFAULT_ALPHA,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
) -> tuple[dict[str, float], int]:
    """增量 PageRank：边变化后以旧向量 warm start 重启幂迭代。

    prev_rank 来自改动前的全量计算；新出现的节点按 0 补齐、随迭代
    填充，已消失的旧节点在归一化时被丢弃。收敛结果与冷启动全量
    一致（同一不动点），只是迭代次数更少。
    """
    return pagerank(graph, alpha=alpha, tol=tol, max_iter=max_iter, initial=prev_rank)
