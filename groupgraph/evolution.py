"""时序切片聚合：默认最多 24 个时间切片，超出自动聚合。

取舍：
- 上限 24：一天按小时回放是用户能感知的最细粒度，再多的切片
  只会在回放时拖死浏览器（性能底线），所以超出时宁可聚合相邻
  时间片也不放开上限；
- 聚合方式是等宽分桶而不是"合并最短的相邻片"：等宽桶边界对
  用户可解释（每片时长一致），实现也稳定——贪心合并依赖扫描
  顺序，边界随数据抖动，快照测试没法做；
- 不同时间点数 <= 24 时按点成片（每片一个时间点），不做多余聚合。
"""

from __future__ import annotations

from .build import KIND_WEIGHTS
from .model import Graph

DEFAULT_MAX_SLICES = 24


def make_slices(
    timestamps: list[int], max_slices: int = DEFAULT_MAX_SLICES
) -> list[tuple[int, int]]:
    """返回 [(start, end)]，end 为开区间；最后一片 end 保证包住最大时间戳。"""
    ts = sorted(set(timestamps))
    if not ts:
        return []
    if len(ts) <= max_slices:
        slices = []
        for i, t in enumerate(ts):
            end = ts[i + 1] if i + 1 < len(ts) else t + 1
            slices.append((t, end))
        return slices
    # 自动聚合：等宽分桶到 max_slices 片
    t0 = ts[0]
    t1 = ts[-1] + 1
    width = (t1 - t0) / max_slices
    slices = []
    for i in range(max_slices):
        start = t0 + round(i * width)
        end = t1 if i == max_slices - 1 else t0 + round((i + 1) * width)
        slices.append((start, end))
    return slices


def slice_index(slices: list[tuple[int, int]], t: int) -> int | None:
    """时间戳落在哪个切片（每个时间戳恰好属于一个切片）。"""
    for i, (start, end) in enumerate(slices):
        if start <= t < end:
            return i
    return None


def slice_graphs(graph: Graph, slices: list[tuple[int, int]]) -> list[Graph]:
    """每个切片一张子图（非累计）。

    取舍：非累计快照回答"这一片里谁和谁互动"，累计图回答"截至此刻
    的关系全貌"——前者对演化回放更有辨识度，这里选前者；累计视图
    可由调用方按需合并切片得到。
    """
    buckets: list[list] = [[] for _ in slices]
    for it in graph.interactions:
        idx = slice_index(slices, it.timestamp)
        if idx is not None:
            buckets[idx].append(it)
    result = []
    for bucket in buckets:
        g = Graph(nodes=dict(graph.nodes))
        for it in bucket:
            g.add_interaction(it, KIND_WEIGHTS[it.kind])
        result.append(g)
    return result


def evolution_report(graph: Graph, max_slices: int = DEFAULT_MAX_SLICES) -> dict:
    """汇总时序切片与每片的规模指标。"""
    timestamps = [it.timestamp for it in graph.interactions]
    distinct = len(set(timestamps))
    slices = make_slices(timestamps, max_slices)
    graphs = slice_graphs(graph, slices)
    per = []
    for (start, end), g in zip(slices, graphs):
        per.append(
            {
                "start": start,
                "end": end,
                "interactions": len(g.interactions),
                "nodes": g.node_count,
                "edges": g.edge_count,
            }
        )
    return {
        "max_slices": max_slices,
        "distinct_timestamps": distinct,
        "aggregated": distinct > max_slices,
        "slices": per,
    }
