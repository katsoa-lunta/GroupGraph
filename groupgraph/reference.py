"""内置极简参考实现（纯标准库）。

仅在本机装不上 networkx 时供对拍测试兜底：幂迭代 PageRank +
确定性标签传播（LPA）。优先级：真实 networkx > 本参考实现。
本实现独立编写，作为第二意见——两边都用同一套代码对拍没有意义。
"""

from __future__ import annotations


def pagerank_reference(
    adj: dict[str, dict[str, float]],
    alpha: float = 0.85,
    tol: float = 1e-12,
    max_iter: int = 500,
) -> dict[str, float]:
    """幂迭代 PageRank 参考（与 networkx 语义一致：悬空节点均分）。"""
    nodes = sorted(adj)
    n = len(nodes)
    if n == 0:
        return {}
    out_sum = {u: sum(adj[u].values()) for u in nodes}
    dangling = [u for u in nodes if out_sum[u] == 0.0]
    x = {u: 1.0 / n for u in nodes}
    for _ in range(max_iter):
        share = sum(x[u] for u in dangling) / n
        nxt = {u: (1.0 - alpha) / n + alpha * share for u in nodes}
        for u in nodes:
            if out_sum[u] == 0.0:
                continue
            for v, w in adj[u].items():
                nxt[v] += alpha * x[u] * w / out_sum[u]
        err = sum(abs(nxt[u] - x[u]) for u in nodes)
        x = nxt
        if err < n * tol:
            break
    return x


def communities_reference(
    und: dict[str, dict[str, float]], max_rounds: int = 100
) -> dict[str, int]:
    """确定性标签传播社区发现参考。

    每轮每个节点取邻居中出现次数最多的社区标签（权重并列时取
    较小标签），顺序固定为排序后的节点序——无随机性，可复现。
    """
    nodes = sorted(und)
    label = {u: u for u in nodes}
    for _ in range(max_rounds):
        changed = False
        for u in nodes:
            counts: dict = {}
            for v, w in und[u].items():
                lv = label[v]
                counts[lv] = counts.get(lv, 0.0) + w
            if not counts:
                continue
            best_label = None
            best_w = float("-inf")
            for lv in sorted(counts):
                w = counts[lv]
                if w > best_w:
                    best_w = w
                    best_label = lv
            if best_label != label[u]:
                label[u] = best_label
                changed = True
        if not changed:
            break
    reps = sorted(set(label.values()))
    relabel = {r: i for i, r in enumerate(reps)}
    return {u: relabel[label[u]] for u in nodes}
