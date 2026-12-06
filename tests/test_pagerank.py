"""PageRank 单元测试：收敛、归一、悬空节点处理与双路径一致性。"""

import builtins
import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph.model import Graph, Interaction
from groupgraph.pagerank import _pagerank_pure, pagerank

try:
    import numpy as _numpy  # noqa: F401

    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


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

    @unittest.skipUnless(HAS_NUMPY, "numpy 不可用，仅覆盖纯 Python 路径")
    def test_numpy_matches_pure_python(self):
        g = make_graph(
            [
                ("a", "b", 3.0),
                ("a", "c", 1.0),
                ("b", "c", 2.0),
                ("c", "a", 1.0),
                ("d", "a", 4.0),
            ]
        )
        g.nodes["isolated"] = "isolated"  # 同时覆盖孤立悬空节点
        initial = {"a": 0.4, "b": 0.3, "c": 0.2, "d": 0.1, "removed": 9.0}
        numpy_rank, _ = pagerank(g, tol=1e-12, initial=initial)
        pure_rank, _ = _pagerank_pure(g, tol=1e-12, initial=initial)
        self.assertEqual(numpy_rank.keys(), pure_rank.keys())
        for u in pure_rank:
            self.assertAlmostEqual(numpy_rank[u], pure_rank[u], delta=1e-9)

    def test_without_numpy_falls_back_to_pure_python(self):
        g = make_graph([("a", "b", 3.0), ("b", "c", 1.0), ("c", "a", 2.0)])
        initial = {"a": 0.6, "b": 0.3, "c": 0.1}
        expected, expected_iters = _pagerank_pure(g, tol=1e-12, initial=initial)
        real_import = builtins.__import__

        def hide_numpy(name, *args, **kwargs):
            if name == "numpy":
                raise ImportError("测试模拟 numpy 缺失")
            return real_import(name, *args, **kwargs)

        # 直接临时替换 import，避免 unittest.mock 迟导入 asyncio/ssl 时撞上禁网护栏。
        builtins.__import__ = hide_numpy
        try:
            actual, actual_iters = pagerank(g, tol=1e-12, initial=initial)
        finally:
            builtins.__import__ = real_import
        self.assertEqual(actual, expected)
        self.assertEqual(actual_iters, expected_iters)
