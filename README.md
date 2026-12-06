# GroupGraph · 群聊社交图谱分析

把群聊导出里的互动关系建成图，跑 PageRank、社区发现、时序演化，用本地可视化呈现群里的核心人物与小圈子。**单机自用本地工具，数据不出本机。**

## 安装

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

- 最低支持 Python 3.10。
- 运行时只依赖标准库；`networkx` 仅在对拍测试中作参考实现（装不上时自动改用内置参考实现）。
- 可选加速路径 graph-tool（`pip install -e ".[fast]"`）仅 Linux/macOS，Windows 可缺省，相关测试自动 skip。
- 可视化完全本地化（内联 SVG + 自研力导向层），无 CDN 依赖。

## 快速开始

```bash
python -m groupgraph build   --input 群聊导出.json --output out/graph.json
python -m groupgraph metrics --input out/graph.json --output out/metrics.json
python -m groupgraph render  --input out/graph.json --output out/graph.html
python -m groupgraph export  --input out/graph.json --format graphml --output out/graph.graphml
python -m groupgraph share   --input 群聊导出.json --output out/share.json
python -m groupgraph web     --dir out --port 8000   # 仅绑 127.0.0.1
```

## 功能

- 群聊导出 JSON（编造格式）解析，互动关系建模为有向加权图：回复计 3.0、提及计 1.0（取舍见 `groupgraph/build.py` 注释）。
- 自研算法：增量 PageRank（warm start）、带权 Louvain 社区发现、时序切片聚合（默认上限 24 片，超出自动聚合）。
- 对拍门禁 `tests/test_algorithm_crosscheck.py`：与参考实现比对，PageRank 允许浮点容差（Spearman ≥ 0.999），社区划分允许标签置换（NMI ≥ 0.99）。
- 本地化渲染：自包含 HTML，渲染快照测试 `tests/test_render_snapshot.py`。
- 分享导出脱敏：昵称打码 + 匿名化映射，映射表默认不落盘。
- 命令行入口 + 可选极简本地 Web 界面（http.server，仅绑 127.0.0.1）。

## 测试与提交

```bash
python -m unittest discover -s tests -v
python -m ruff check .
python -m ruff format --check .
```

测试护栏（`tests/_bootstrap.py`）默认无条件禁止一切真实网络调用。所有测试图均为合成 fixture（`tools/make_fixture_graph.py` 产出，种子固定、可复现），**真实群数据不得入库**——详见 `CONTRIBUTING.md`。

## 性能基准

```bash
python tools/benchmark.py           # 5000 节点 / 20 万边完整基准
python tools/benchmark.py --small   # 小规模冒烟
```

底线：全量指标 < 30 秒，力导向首帧 < 3 秒。

v0.2.0 本机前后对比（Windows / Python 3.14，5000 节点 / 20 万互动，前后各跑一次）：

| 指标 | v0.1.0 | v0.2.0 |
| --- | ---: | ---: |
| PageRank（8 轮） | 1.27s | 0.61s |
| Louvain（8 社区） | 10.27s | 9.07s |
| 全量指标合计 | 11.53s | 9.68s |
| 力导向首帧（3 轮） | 2.26s | 1.28s |

PageRank 使用 numpy float64 向量与 `bincount` 稀疏散射，无 numpy 时自动回退；Louvain 以连续整数索引和复用数组减少热点分配，完整基准图划分与旧实现逐项一致。布局代码本轮未改，首帧差异包含运行环境波动。

## 隐私

- 数据不出本机；Web 界面只监听回环地址 127.0.0.1。
- 日志脱敏（`groupgraph/logging_utils.py`）：昵称 / uid 替换为 `[已脱敏]`。
- 分享导出默认脱敏；真实图文件与截图不得入库（`.gitignore` 已覆盖）。
- 漏洞请走私密通道，见 `SECURITY.md`。
