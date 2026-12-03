"""分享导出脱敏测试：昵称打码 / 匿名化映射，护栏用例。

还原修复后哪条用例会变红：把 anonymize_graph 改回保留原昵称，
则 test_no_real_nickname_in_share / test_anonymize_export 立刻变红。
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import build
from groupgraph.anonymize import Anonymizer, anonymize_export, share_payload
from groupgraph.community import louvain

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"


def load_payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class TestAnonymize(unittest.TestCase):
    def test_no_real_nickname_in_share(self):
        payload = load_payload()
        graph = build.parse_export(payload)
        anonymizer = Anonymizer(graph.nodes)
        share = share_payload(graph, louvain(graph.undirected_adj()), anonymizer)
        text = json.dumps(share, ensure_ascii=False)
        for nickname in graph.nodes.values():
            self.assertNotIn(nickname, text)
        for uid in graph.nodes:
            self.assertNotIn(uid, text)
        self.assertIn("匿名用户#", text)

    def test_deterministic_mapping(self):
        graph = build.parse_export(load_payload())
        a = Anonymizer(graph.nodes)
        b = Anonymizer(graph.nodes)
        self.assertEqual(a.mapping, b.mapping)
        self.assertEqual(a.anon_id("u000"), "anon-0000")

    def test_anonymize_export(self):
        payload = load_payload()
        graph = build.parse_export(payload)
        out = anonymize_export(payload, Anonymizer(graph.nodes))
        text = json.dumps(out, ensure_ascii=False)
        for nickname in graph.nodes.values():
            self.assertNotIn(nickname, text)
        for uid in graph.nodes:
            self.assertNotIn(uid, text)
        self.assertEqual(out["group_name"], "已匿名群")
        self.assertEqual(out["group_id"], "anon-group")

    def test_share_drops_interactions(self):
        payload = load_payload()
        graph = build.parse_export(payload)
        share = share_payload(graph, louvain(graph.undirected_adj()), Anonymizer(graph.nodes))
        self.assertNotIn("interactions", json.dumps(share, ensure_ascii=False))
