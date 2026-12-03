"""隐私护栏测试：禁网补丁生效、日志脱敏生效。"""

import socket
import unittest

import _bootstrap

from groupgraph.logging_utils import PLACEHOLDER, redact


class TestNetworkGuard(unittest.TestCase):
    def test_socket_blocked(self):
        with self.assertRaises(_bootstrap.NetworkForbiddenError):
            socket.socket()
        with self.assertRaises(_bootstrap.NetworkForbiddenError):
            socket.create_connection(("example.invalid", 80))

    def test_guard_module_installed(self):
        self.assertTrue(hasattr(_bootstrap, "install"))


class TestRedact(unittest.TestCase):
    def test_redact_nickname_and_uid(self):
        text = redact("用户 小明 与 uid-123 互动", ["小明", "uid-123"])
        self.assertNotIn("小明", text)
        self.assertNotIn("uid-123", text)
        self.assertIn(PLACEHOLDER, text)

    def test_redact_longest_first(self):
        # 短词是长词子串时必须先替换长词，否则留下残片
        text = redact("小明和小明同学都在", ["小明", "小明同学"])
        self.assertNotIn("小明", text)

    def test_redact_empty_values_ignored(self):
        self.assertEqual(redact("无敏感词", ["", None]), "无敏感词")
