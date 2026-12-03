"""CLI 测试：build / metrics / render / export / share 全流程离线跑通。"""

import json
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

from groupgraph.cli import main

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"


class TestCli(unittest.TestCase):
    def test_full_pipeline(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            graph_json = td / "graph.json"
            main(["build", "--input", str(FIXTURE), "--output", str(graph_json)])
            self.assertTrue(graph_json.exists())

            metrics_json = td / "metrics.json"
            main(["metrics", "--input", str(graph_json), "--output", str(metrics_json)])
            data = json.loads(metrics_json.read_text(encoding="utf-8"))
            self.assertIn("pagerank", data)
            self.assertIn("communities", data)
            self.assertIn("evolution", data)
            self.assertLessEqual(len(data["evolution"]["slices"]), 24)

            html_out = td / "out.html"
            main(["render", "--input", str(graph_json), "--output", str(html_out)])
            text = html_out.read_text(encoding="utf-8")
            self.assertIn('id="gg-data"', text)
            self.assertIn("<svg", text)

            for fmt in ["json", "graphml", "gexf"]:
                out = td / f"out.{fmt}"
                main(["export", "--input", str(graph_json), "--format", fmt, "--output", str(out)])
                self.assertTrue(out.exists())

            share_json = td / "share.json"
            main(["share", "--input", str(FIXTURE), "--output", str(share_json)])
            share_text = share_json.read_text(encoding="utf-8")
            fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
            for member in fixture["members"]:
                self.assertNotIn(member["nickname"], share_text)
                self.assertNotIn(member["uid"], share_text)
