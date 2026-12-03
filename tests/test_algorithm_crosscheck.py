"""对拍测试门禁：自研实现 vs 参考实现（networkx，缺失时用内置参考）。

判定标准（规范固定，不许放宽）：
- PageRank 排序指标允许浮点容差：Spearman ≥ 0.999、top-10 重合 ≥ 0.9；
- 社区划分允许标签置换：NMI ≥ 0.99；
- 合成 fixture 的种子不许换（tests/fixtures/graphs/core_small.json）。
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import build, metrics
from groupgraph.community import louvain
from groupgraph.model import Interaction
from groupgraph.pagerank import pagerank, pagerank_incremental
from groupgraph.reference import communities_reference, pagerank_reference

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"

try:
    import networkx as nx

    HAS_NX = True
except ImportError:  # 装不上 networkx 时用内置参考实现兜底
    HAS_NX = False


def load_graph():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return build.parse_export(payload)


def reference_pagerank(graph):
    if HAS_NX:
        g = nx.DiGraph()
        g.add_nodes_from(graph.nodes)
        for s, d, w in graph.edges():
            g.add_edge(s, d, weight=w)
        return nx.pagerank(g, alpha=0.85, tol=1e-9, weight="weight")
    return pagerank_reference(graph.adj, alpha=0.85)


def reference_communities(und):
    if HAS_NX:
        g = nx.Graph()
        g.add_nodes_from(und)
        for u in und:
            for v, w in und[u].items():
                if v > u:
                    g.add_edge(u, v, weight=w)
        sets = nx.community.louvain_communities(g, weight="weight", seed=42)
        comms = sorted((sorted(s) for s in sets), key=lambda s: s[0])
        return {u: i for i, s in enumerate(comms) for u in s}
    return communities_reference(und)


class TestPagerankCrosscheck(unittest.TestCase):
    def test_pagerank_matches_reference(self):
        graph = load_graph()
        ours, _ = pagerank(graph, tol=1e-12)
        ref = reference_pagerank(graph)
        nodes = sorted(graph.nodes)
        xs = [ours[u] for u in nodes]
        ys = [ref[u] for u in nodes]
        self.assertGreaterEqual(metrics.spearman(xs, ys), 0.999)
        self.assertGreaterEqual(metrics.topk_overlap(ours, ref, 10), 0.9)
        for u in nodes:
            self.assertAlmostEqual(ours[u], ref[u], delta=1e-6)

    def test_incremental_matches_full(self):
        graph = load_graph()
        base, _ = pagerank(graph, tol=1e-12)
        # 模拟增量：新增一条回复边
        ts = max(it.timestamp for it in graph.interactions) + 1
        graph.add_interaction(Interaction("u000", "u001", "reply", ts), 3.0)
        full, full_iters = pagerank(graph, tol=1e-12)
        inc, inc_iters = pagerank_incremental(graph, base, tol=1e-12)
        nodes = sorted(graph.nodes)
        xs = [full[u] for u in nodes]
        ys = [inc[u] for u in nodes]
        self.assertGreaterEqual(metrics.spearman(xs, ys), 0.999)
        for u in nodes:
            self.assertAlmostEqual(full[u], inc[u], delta=1e-6)
        # warm start 不应比冷启动需要更多轮次
        self.assertLessEqual(inc_iters, full_iters)


class TestCommunityCrosscheck(unittest.TestCase):
    def test_communities_match_reference(self):
        graph = load_graph()
        und = graph.undirected_adj()
        ours = louvain(und)
        ref = reference_communities(und)
        self.assertGreaterEqual(metrics.nmi(ours, ref), 0.99)
