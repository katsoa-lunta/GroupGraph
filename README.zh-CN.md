# GroupGraph · 群聊社交图谱分析

**[English](README.md) | 简体中文**

[![Python 3.10+](https://img.shields.io/badge/python-%3E%3D3.10-3776AB)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-22C55E)](LICENSE)
[![本地优先](https://img.shields.io/badge/local--first-no%20cloud-0F766E)](#隐私)

**群聊社交图谱分析：自包含交互式 HTML，无 CDN、无云服务。**

把群聊导出里的互动关系建成加权图，跑 PageRank、社区发现和时序演化，用本地可视化呈现群里的核心人物与小圈子。GroupGraph 是单机自用的本地优先工具，聊天数据不出本机。

![GroupGraph 示例：60 个节点、3 个 Louvain 社区，节点大小表示 PageRank](docs/demo.png)

*仅使用合成 fixture：60 节点、3 社区、确定性 FR 布局；Louvain 与 NetworkX 对拍 NMI=1.0。*

## Local Privacy Toolbox 系列

| 项目 | 功能 |
| --- | --- |
| [ChatScope](https://github.com/katsoa-lunta/ChatScope) | 群聊导出语义搜索 |
| [VoiceTrail](https://github.com/katsoa-lunta/VoiceTrail) | 本地语音消息转写与分析 |
| [MineDB](https://github.com/katsoa-lunta/MineDB) | 带 Text2SQL 的个人数据仓库 |
| **[GroupGraph](https://github.com/katsoa-lunta/GroupGraph)** | **群聊社交图谱分析（本项目）** |
| [PhotoNest](https://github.com/katsoa-lunta/PhotoNest) | 本地智能相册 |
| [MiniMe](https://github.com/katsoa-lunta/MiniMe) | 微调一个复刻你聊天风格的数字分身 |

## 功能

- **算法对拍门禁** — 自研 PageRank 与带权 Louvain 和 NetworkX 对拍（未安装 NetworkX 时使用内置参考实现）。PageRank 要求 Spearman ≥ 0.999；社区划分允许标签置换，要求 NMI ≥ 0.99。仓库内合成 fixture 实测 **NMI=1.0**。
- **增量 PageRank** — 图更新后从旧向量 warm start，收敛到与冷启动相同的不动点；有 NumPy 时自动向量化，没有时回退到标准库实现。
- **确定性带权 Louvain** — 在无向加权投影上发现紧密联系的小圈子，遍历顺序稳定，结果可复现。
- **时序切片** — 默认最多聚合成 24 个时间窗口，观察群关系演化，避免输出爆炸。
- **自包含可视化** — 确定性 Fruchterman–Reingold 力导向布局 + 内联 SVG，全部打包进一个 HTML；查看时不需要 JS 包、CDN、服务端或云服务。
- **分享导出脱敏** — 昵称打码、成员 ID 匿名化，匿名映射表默认不落盘。
- **CLI + 可选极简 Web 界面** — 基于 `http.server`，仅绑定 `127.0.0.1`。

## 快速开始

需要 Python **3.10 或更高版本**。运行时的图分析只依赖标准库，NumPy 是可选加速路径；开发依赖包含对拍测试和 Demo 绘图所需组件。

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

建图并探索：

```bash
python -m groupgraph build   --input 群聊导出.json --output out/graph.json
python -m groupgraph metrics --input out/graph.json --output out/metrics.json
python -m groupgraph render  --input out/graph.json --output out/graph.html
python -m groupgraph export  --input out/graph.json --format graphml --output out/graph.graphml
python -m groupgraph share   --input 群聊导出.json --output out/share.json
python -m groupgraph web     --dir out --port 8000   # 仅绑 127.0.0.1
```

直接打开 `out/graph.html`，或启动本地 Web 界面后访问 `http://127.0.0.1:8000`。解析格式见 [`groupgraph/build.py`](groupgraph/build.py)：回复权重 **3.0**、提及权重 **1.0**，自互动直接忽略；注释里也记录了权重取舍。

Linux/macOS 可通过 `pip install -e ".[fast]"` 安装可选 graph-tool 加速路径；Windows 不需要它，缺少 graph-tool 时相关测试会按预期 skip。

## 复现 Demo

README 图片完全由仓库内的合成 fixture 生成（60 名成员、3 个 ground-truth 社区、种子 `20240520`）。布局坐标、PageRank 节点大小和 Louvain 社区着色均来自 GroupGraph 自己的实现；标题中的 NMI 是当场与 NetworkX 对拍计算的结果，不是硬编码。

```bash
python tools/make_fixture_graph.py --check
python tools/make_demo_image.py
```

脚本输出 [`docs/demo.png`](docs/demo.png)，Pillow 和 NetworkX 已包含在开发依赖中。Demo 流程不需要、也不会读取真实群聊导出。

## 性能基准

```bash
python tools/benchmark.py           # 完整基准：5000 节点 / 20 万互动
python tools/benchmark.py --small   # 小规模冒烟
```

性能底线：全量指标 **< 30 秒**，力导向首帧 **< 3 秒**。

v0.2.0 本机前后对比（Windows / Python 3.14，5000 节点 / 20 万互动，前后各跑一次）：

| 指标 | v0.1.0 | v0.2.0 |
| --- | ---: | ---: |
| PageRank（8 轮） | 1.27s | 0.61s |
| Louvain（8 社区） | 10.27s | 9.07s |
| 全量指标合计 | 11.53s | 9.68s |
| 力导向首帧（3 轮） | 2.26s | 1.28s |

PageRank 使用 NumPy float64 向量与 `bincount` 稀疏散射（可用时）；Louvain 通过连续整数索引和复用数组减少热点分配，完整基准图划分与旧实现逐项一致。布局代码未改，首帧差异包含运行环境波动。详见[更新日志](CHANGELOG.md)。

## 测试与提交

```bash
python -m unittest discover -s tests -v
python -m ruff check .
python -m ruff format --check .
```

测试默认离线：[`tests/_bootstrap.py`](tests/_bootstrap.py) 无条件禁止真实网络调用。对拍覆盖见 [`tests/test_algorithm_crosscheck.py`](tests/test_algorithm_crosscheck.py)，渲染另有快照测试。所有测试图均为可复现合成 fixture，**真实群数据不得入库**——详见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 隐私

- 分析和渲染均在本机完成；可选 Web 界面只监听回环地址 `127.0.0.1`。
- 日志脱敏：昵称和 uid 替换为 `[已脱敏]`。
- 分享导出默认匿名化，并在分享前移除原始互动记录。
- 真实图文件与截图已由 `.gitignore` 排除。
- 漏洞请按 [`SECURITY.md`](SECURITY.md) 中的私密通道报告。

## License

基于 [MIT License](LICENSE) 发布。Copyright (c) 2026 katsoa-lunta。
