"""Louvain 单元测试：两个小圈子可还原、空图、无边图。"""

import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph.community import louvain


def clique(nodes, w, adj):
    for i, u in enumerate(nodes):
        for v in nodes[i + 1 :]:
            adj[u][v] = adj[u].get(v, 0.0) + w
            adj[v][u] = adj[v].get(u, 0.0) + w


class TestLouvain(unittest.TestCase):
    def test_two_cliques_recovered(self):
        adj = {f"n{i}": {} for i in range(6)}
        clique(["n0", "n1", "n2"], 5.0, adj)
        clique(["n3", "n4", "n5"], 5.0, adj)
        # 一条很轻的跨圈边：不应打散两个圈子
        adj["n0"]["n3"] = 0.1
        adj["n3"]["n0"] = 0.1
        comm = louvain(adj)
        self.assertEqual(len(set(comm.values())), 2)
        self.assertEqual(comm["n0"], comm["n1"])
        self.assertEqual(comm["n1"], comm["n2"])
        self.assertEqual(comm["n3"], comm["n4"])
        self.assertEqual(comm["n4"], comm["n5"])
        self.assertNotEqual(comm["n0"], comm["n3"])

    def test_empty(self):
        self.assertEqual(louvain({}), {})

    def test_no_edges_each_node_own_community(self):
        adj = {"a": {}, "b": {}, "c": {}}
        comm = louvain(adj)
        self.assertEqual(len(set(comm.values())), 3)
