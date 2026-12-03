"""fixture 回归测试：种子固定、生成结果逐字节可复现。

种子换了等于同时换掉所有基线，PR 无法自证正确性——所以这里钉死。
"""

import importlib.util
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401  安装禁网护栏

GEN_PATH = Path(__file__).resolve().parent.parent / "tools" / "make_fixture_graph.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "graphs" / "core_small.json"


def _load_gen():
    spec = importlib.util.spec_from_file_location("make_fixture_graph", GEN_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestFixtureRegression(unittest.TestCase):
    def test_seed_constant(self):
        gen = _load_gen()
        self.assertEqual(gen.SEED, 20240520)

    def test_fixture_reproducible(self):
        gen = _load_gen()
        self.assertEqual(gen.dump_fixture(gen.build_fixture()), FIXTURE.read_text(encoding="utf-8"))
