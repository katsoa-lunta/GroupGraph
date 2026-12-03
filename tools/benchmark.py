"""基准：5000 节点 / 20 万边合成图，全量指标 < 30 秒，力导向首帧 < 3 秒。

手动运行（不参与 CI / 单测）：
    python tools/benchmark.py           # 完整基准
    python tools/benchmark.py --small   # 小规模冒烟（500 节点 / 2 万边）

首帧定义：布局算法只跑 --first-frame-iters 轮（默认 3 轮）的耗时——
首帧是"首次完整成帧"而非"布局稳定"，稳定布局另行计时。布局走
numpy 向量化路径（render.layout_fr 自动探测），5000 节点单轮约
0.8s；无 numpy 时回退纯 Python，首帧会明显超线，属预期取舍。
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from groupgraph.community import louvain
from groupgraph.model import Graph, Interaction
from groupgraph.pagerank import pagerank
from groupgraph.render import layout_fr


def synth_graph(nodes: int, edges: int, seed: int = 42) -> Graph:
    """幂律倾向合成图：富者愈富，更接近真实群聊的互动分布。"""
    rng = random.Random(seed)
    g = Graph(nodes={f"n{i:05d}": f"合成{i:05d}" for i in range(nodes)})
    hot_targets = []
    ts = 1700000000
    made = 0
    for i in range(edges):
        s = rng.randrange(nodes)
        if hot_targets and rng.random() < 0.7:
            t = rng.choice(hot_targets)
        else:
            t = rng.randrange(nodes)
        if t == s:
            continue
        hot_targets.append(t)
        g.add_interaction(Interaction(f"n{s:05d}", f"n{t:05d}", "reply", ts + i), 3.0)
        made += 1
    print(f"合成互动 {made} 条")
    return g


def main() -> None:
    parser = argparse.ArgumentParser(description="GroupGraph 性能基准（手动运行）")
    parser.add_argument("--small", action="store_true", help="小规模冒烟")
    parser.add_argument("--nodes", type=int, default=0, help="覆盖节点数")
    parser.add_argument("--edges", type=int, default=0, help="覆盖互动数")
    parser.add_argument("--first-frame-iters", type=int, default=3, help="首帧布局迭代轮数")
    args = parser.parse_args()
    nodes = args.nodes or (500 if args.small else 5000)
    edges = args.edges or (20000 if args.small else 200000)
    print(f"基准：{nodes} 节点 / 约 {edges} 互动")

    t0 = time.perf_counter()
    graph = synth_graph(nodes, edges)
    t_build = time.perf_counter() - t0
    print(f"建图 {t_build:.2f}s（{graph.node_count} 节点 / {graph.edge_count} 边）")

    t0 = time.perf_counter()
    _, iters = pagerank(graph)
    t_pr = time.perf_counter() - t0
    print(f"PageRank {t_pr:.2f}s（{iters} 轮）")

    t0 = time.perf_counter()
    communities = louvain(graph.undirected_adj())
    t_lv = time.perf_counter() - t0
    print(f"Louvain {t_lv:.2f}s（{len(set(communities.values()))} 社区）")

    total = t_pr + t_lv
    status = "达标" if total < 30 else "超线"
    print(f"全量指标合计 {total:.2f}s（底线 < 30s，{status}）")

    und = graph.undirected_adj()
    t0 = time.perf_counter()
    layout_fr(und, iterations=args.first_frame_iters)
    t_ff = time.perf_counter() - t0
    status = "达标" if t_ff < 3 else "超线"
    print(f"力导向首帧 {t_ff:.2f}s（{args.first_frame_iters} 轮，底线 < 3s，{status}）")


if __name__ == "__main__":
    main()
