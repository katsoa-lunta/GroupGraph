"""对拍指标：Spearman 秩相关、top-k 重叠、NMI（纯标准库，无 scipy 依赖）。"""

from __future__ import annotations

import math


def _ranks(values: list[float]) -> list[float]:
    """秩（并列取平均秩），从 1 开始。"""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float:
    """秩相关：PageRank 排序指标的浮点容差判定。"""
    rx, ry = _ranks(xs), _ranks(ys)
    n = len(xs)
    mx = sum(rx) / n
    my = sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx <= 0 or vy <= 0:
        return 1.0
    return cov / math.sqrt(vx * vy)


def topk_overlap(a: dict[str, float], b: dict[str, float], k: int) -> float:
    """两个字量按值排序后前 k 名的重合比例。"""
    ta = {u for u, _ in sorted(a.items(), key=lambda kv: (-kv[1], kv[0]))[:k]}
    tb = {u for u, _ in sorted(b.items(), key=lambda kv: (-kv[1], kv[0]))[:k]}
    return len(ta & tb) / max(k, 1)


def nmi(a: dict[str, object], b: dict[str, object]) -> float:
    """归一化互信息：社区划分允许标签置换的判定指标。"""
    keys = sorted(set(a) | set(b))
    la = [a[k] for k in keys]
    lb = [b[k] for k in keys]
    n = len(keys)
    ca: dict = {}
    cb: dict = {}
    joint: dict = {}
    for x, y in zip(la, lb):
        ca[x] = ca.get(x, 0) + 1
        cb[y] = cb.get(y, 0) + 1
        joint[(x, y)] = joint.get((x, y), 0) + 1
    mi = 0.0
    for (x, y), c in joint.items():
        p = c / n
        mi += p * math.log(p * n * n / (ca[x] * cb[y]))
    ha = -sum(c / n * math.log(c / n) for c in ca.values())
    hb = -sum(c / n * math.log(c / n) for c in cb.values())
    if ha + hb <= 0:
        return 1.0
    return 2.0 * mi / (ha + hb)
