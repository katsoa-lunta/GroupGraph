"""时序切片测试：上限 24 与超出自动聚合。"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph import build
from groupgraph.evolution import DEFAULT_MAX_SLICES, evolution_report, make_slices, slice_graphs

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"


def load_graph():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return build.parse_export(payload)


class TestSlices(unittest.TestCase):
    def test_few_points_no_aggregate(self):
        ts = [1000, 2000, 3000]
        slices = make_slices(ts, max_slices=DEFAULT_MAX_SLICES)
        self.assertEqual(len(slices), 3)
        for t in ts:
            hits = [i for i, (s, e) in enumerate(slices) if s <= t < e]
            self.assertEqual(len(hits), 1)

    def test_aggregate_to_cap(self):
        ts = [1700000000 + i * 3600 for i in range(48)]
        slices = make_slices(ts, max_slices=24)
        self.assertEqual(len(slices), 24)
        self.assertLessEqual(len(slices), 24)
        # 自动聚合后每个时间点仍恰好落进一个桶，覆盖完整、无重叠
        for t in ts:
            hits = [i for i, (s, e) in enumerate(slices) if s <= t < e]
            self.assertEqual(len(hits), 1, f"时间戳 {t} 未被恰好一个切片覆盖")

    def test_fixture_report_capped(self):
        graph = load_graph()
        report = evolution_report(graph, max_slices=24)
        self.assertLessEqual(len(report["slices"]), 24)
        self.assertTrue(report["aggregated"])
        # 每片互动数之和 = 全部互动数（无丢失、无重复）
        total = sum(s["interactions"] for s in report["slices"])
        self.assertEqual(total, len(graph.interactions))

    def test_slice_graphs_partition(self):
        graph = load_graph()
        ts = [it.timestamp for it in graph.interactions]
        slices = make_slices(ts, max_slices=24)
        graphs = slice_graphs(graph, slices)
        self.assertEqual(len(graphs), len(slices))
        total = sum(len(g.interactions) for g in graphs)
        self.assertEqual(total, len(graph.interactions))
