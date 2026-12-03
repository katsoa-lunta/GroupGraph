"""graph-tool 可选加速路径测试：Windows 上自动 skip（规范：不许红）。"""

import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import fast
from groupgraph.model import Graph, Interaction
from groupgraph.pagerank import pagerank


@unittest.skipUnless(fast.is_available(), "graph-tool 不可用（Windows 预期缺省，自动 skip）")
class TestFastPath(unittest.TestCase):
    def test_pagerank_fast_matches_pure_python(self):
        g = Graph()
        g.add_interaction(Interaction("a", "b", "reply", 0), 3.0)
        g.add_interaction(Interaction("b", "a", "reply", 0), 3.0)
        g.add_interaction(Interaction("a", "c", "mention", 0), 1.0)
        ours, _ = pagerank(g)
        fast_pr = fast.pagerank_fast(g.adj)
        for u in g.nodes:
            self.assertAlmostEqual(ours[u], fast_pr[u], delta=1e-6)


class TestFastUnavailableMessage(unittest.TestCase):
    def test_require_raises_when_unavailable(self):
        if fast.is_available():
            self.skipTest("graph-tool 可用时无需断言报错")
        with self.assertRaises(RuntimeError):
            fast.require()
