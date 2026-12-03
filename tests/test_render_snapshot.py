"""渲染快照测试：对固定合成图断言渲染产物结构。

断言项（规范固定）：节点数、边数、分层、配色映射；以及 HTML 内嵌
payload 与数据结构一致、两次渲染逐字节相同（种子固定）。
改可视化导致快照变化时，PR 必须贴新旧合成图渲染对比。
"""

import json
import re
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import build
from groupgraph.community import louvain
from groupgraph.render import PALETTE, build_render_data, render_html

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"


def _graph_and_communities():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    graph = build.parse_export(payload)
    communities = louvain(graph.undirected_adj())
    return graph, communities


class TestRenderSnapshot(unittest.TestCase):
    def test_structure(self):
        graph, communities = _graph_and_communities()
        data = build_render_data(graph, communities)
        und = graph.undirected_adj()
        expected_und_edges = sum(1 for u in und for v in und[u] if v > u)
        self.assertEqual(data["meta"]["node_count"], graph.node_count)
        self.assertEqual(data["meta"]["edge_count"], expected_und_edges)
        self.assertEqual(len(data["nodes"]), graph.node_count)
        self.assertEqual(len(data["edges"]), expected_und_edges)
        # 分层与配色映射：每个节点的颜色必须是其社区所在分层的调色盘色
        layers = sorted(set(communities.values()))
        self.assertEqual([lay["community"] for lay in data["layers"]], layers)
        for lay in data["layers"]:
            self.assertEqual(lay["color"], PALETTE[lay["id"] % len(PALETTE)])
        for node in data["nodes"]:
            self.assertEqual(node["community"], communities[node["id"]])
            self.assertEqual(node["color"], PALETTE[node["layer"] % len(PALETTE)])
        self.assertEqual(data["meta"]["layer_count"], len(layers))

    def test_html_embeds_same_payload(self):
        graph, communities = _graph_and_communities()
        data = build_render_data(graph, communities)
        text = render_html(data)
        m = re.search(r'<script id="gg-data" type="application/json">(.*?)</script>', text, re.S)
        self.assertIsNotNone(m, "HTML 中找不到内嵌的 gg-data payload")
        embedded = json.loads(m.group(1))
        self.assertEqual(embedded, data)

    def test_deterministic_bytes(self):
        graph, communities = _graph_and_communities()
        a = render_html(build_render_data(graph, communities))
        b = render_html(build_render_data(graph, communities))
        self.assertEqual(a, b)
