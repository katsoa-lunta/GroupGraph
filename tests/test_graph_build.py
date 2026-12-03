"""建图解析测试：边权公式、自互动丢弃、msg_id 去重。"""

import unittest

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import build


class TestGraphBuild(unittest.TestCase):
    def test_weights_and_dedup(self):
        payload = {
            "group_id": "g",
            "group_name": "测试群",
            "members": [
                {"uid": "a", "nickname": "甲"},
                {"uid": "b", "nickname": "乙"},
            ],
            "messages": [
                {"msg_id": "m1", "sender": "a", "timestamp": 1, "reply_to_sender": "b"},
                # 重复 msg_id 只计一次
                {"msg_id": "m1", "sender": "a", "timestamp": 1, "reply_to_sender": "b"},
                {"msg_id": "m2", "sender": "b", "timestamp": 2, "mentions": ["a"]},
                # 自互动丢弃
                {"msg_id": "m3", "sender": "a", "timestamp": 3, "reply_to_sender": "a"},
                {"msg_id": "m4", "sender": "a", "timestamp": 4, "mentions": ["a"]},
            ],
        }
        graph = build.parse_export(payload)
        self.assertEqual(graph.adj["a"]["b"], 3.0)  # 回复权重 3.0，重复不计
        self.assertEqual(graph.adj["b"]["a"], 1.0)  # 提及权重 1.0
        self.assertEqual(graph.edge_count, 2)
        self.assertEqual(len(graph.interactions), 2)

    def test_missing_nickname_falls_back_to_uid(self):
        payload = {
            "members": [{"uid": "a"}],
            "messages": [{"msg_id": "m1", "sender": "a", "timestamp": 1, "mentions": ["b"]}],
        }
        graph = build.parse_export(payload)
        self.assertEqual(graph.nodes["a"], "a")
        self.assertEqual(graph.nodes["b"], "b")  # 未声明成员自动补全为 uid

    def test_empty_export(self):
        graph = build.parse_export({"members": [], "messages": []})
        self.assertEqual(graph.node_count, 0)
        self.assertEqual(graph.edge_count, 0)
