"""导出测试：JSON 往返一致，GraphML/GEXF 结构计数正确。"""

import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph.export import from_json, to_gexf, to_graphml, to_json
from groupgraph.model import Graph, Interaction


def make_graph():
    g = Graph(nodes={"a": "甲", "b": "乙", "c": "丙"})
    g.add_interaction(Interaction("a", "b", "reply", 1), 3.0)
    g.add_interaction(Interaction("b", "c", "mention", 2), 1.0)
    return g


class TestExport(unittest.TestCase):
    def test_json_roundtrip(self):
        g = make_graph()
        back = from_json(to_json(g))
        self.assertEqual(back.adj, g.adj)
        self.assertEqual(back.nodes, g.nodes)
        self.assertEqual(back.interactions, g.interactions)

    def test_graphml_counts(self):
        g = make_graph()
        text = to_graphml(g, communities={"a": 0, "b": 0, "c": 1})
        self.assertEqual(text.count("<node "), 3)
        self.assertEqual(text.count("<edge "), 2)
        self.assertIn('edgedefault="directed"', text)

    def test_gexf_counts(self):
        g = make_graph()
        text = to_gexf(g)
        self.assertEqual(text.count("<node "), 3)
        self.assertEqual(text.count("<edge "), 2)
