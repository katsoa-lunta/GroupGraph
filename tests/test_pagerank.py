"""PageRank 单元测试：收敛、归一、悬空节点处理。"""

import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph.model import Graph, Interaction
from groupgraph.pagerank import pagerank


def make_graph(edges):
    g = Graph()
    for s, d, w in edges:
        g.add_interaction(Interaction(s, d, "reply", 0), w)
    return g


class TestPagerank(unittest.TestCase):
    def test_empty_graph(self):
        pr, iters = pagerank(Graph())
        self.assertEqual(pr, {})
        self.assertEqual(iters, 0)

    def test_rank_sums_to_one(self):
        g = make_graph([("a", "b", 3.0), ("b", "a", 1.0)])
        pr, _ = pagerank(g)
        self.assertAlmostEqual(sum(pr.values()), 1.0, places=7)

    def test_dangling_nodes_redistributed(self):
        # c 无出边：其权重应均匀回流，而不是消失
        g = make_graph([("a", "b", 1.0), ("b", "c", 1.0)])
        g.nodes["d"] = "d"  # 孤立悬空节点
        pr, _ = pagerank(g)
        self.assertAlmostEqual(sum(pr.values()), 1.0, places=7)
        self.assertGreater(pr["b"], 0.0)
        self.assertGreater(pr["d"], 0.0)

    def test_converges_within_tol(self):
        g = make_graph([("a", "b", 1.0), ("b", "c", 1.0), ("c", "a", 1.0)])
        _, iters = pagerank(g, tol=1e-12)
        self.assertLessEqual(iters, 200)
