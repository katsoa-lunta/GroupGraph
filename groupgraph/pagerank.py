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

性能取舍：numpy 可用时，用 float64 稠密向量 + bincount 稀疏散射代替
逐边 Python 字典累加；不引入 scipy 依赖。numpy 缺失时自动回退到原始
纯 Python 实现，两条路径使用相同公式、收敛判据和 warm-start 语义。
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
    if not graph.nodes:
        return {}, 0
    try:
        import numpy  # noqa: F401  仅探测可用性，实际调用在向量化实现内
    except ImportError:
        return _pagerank_pure(graph, alpha, tol, max_iter, initial)
    return _pagerank_numpy(graph, alpha, tol, max_iter, initial)


def _pagerank_pure(
    graph: Graph,
    alpha: float = DEFAULT_ALPHA,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    initial: dict[str, float] | None = None,
) -> tuple[dict[str, float], int]:
    """纯标准库路径；保留原始累加顺序，作为无 numpy 时的正确性基线。"""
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


def _pagerank_numpy(
    graph: Graph,
    alpha: float = DEFAULT_ALPHA,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    initial: dict[str, float] | None = None,
) -> tuple[dict[str, float], int]:
    """numpy 路径：边表只构建一次，每轮在 C 层完成稀疏矩阵向量乘。"""
    import numpy

    nodes = sorted(graph.nodes)
    n = len(nodes)
    if n == 0:
        return {}, 0
    index = {u: i for i, u in enumerate(nodes)}
    out_sum = numpy.zeros(n, dtype=numpy.float64)
    sources = []
    targets = []
    weights = []
    for i, u in enumerate(nodes):
        row = graph.adj.get(u, {})
        total = sum(row.values())
        out_sum[i] = total
        if total == 0.0:
            continue
        for v, w in row.items():
            sources.append(i)
            targets.append(index[v])
            weights.append(w)
    src = numpy.asarray(sources, dtype=numpy.int64)
    dst = numpy.asarray(targets, dtype=numpy.int64)
    edge_weight = numpy.asarray(weights, dtype=numpy.float64)

    if initial:
        x = numpy.asarray([initial.get(u, 0.0) for u in nodes], dtype=numpy.float64)
    else:
        x = numpy.full(n, 1.0 / n, dtype=numpy.float64)
    total = float(x.sum())
    if total <= 0.0:
        x.fill(1.0 / n)
    else:
        x /= total

    dangling = out_sum == 0.0
    inv_out = numpy.zeros(n, dtype=numpy.float64)
    numpy.divide(1.0, out_sum, out=inv_out, where=~dangling)
    base = (1.0 - alpha) / n
    for it in range(1, max_iter + 1):
        dangling_share = float(x[dangling].sum()) / n
        nxt = numpy.full(n, base + alpha * dangling_share, dtype=numpy.float64)
        if len(src):
            # bincount 等价于转置稀疏邻接矩阵乘向量，避免 scipy 依赖。
            source_share = x * inv_out
            nxt += numpy.bincount(
                dst,
                weights=alpha * source_share[src] * edge_weight,
                minlength=n,
            )
        err = float(numpy.abs(nxt - x).sum())
        x = nxt
        if err < n * tol:
            return {u: float(x[i]) for i, u in enumerate(nodes)}, it
    return {u: float(x[i]) for i, u in enumerate(nodes)}, max_iter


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
