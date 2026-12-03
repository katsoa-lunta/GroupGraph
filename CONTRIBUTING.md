# 参与开发（GroupGraph · 群聊社交图谱分析）

GroupGraph 是**单机自用**的本地工具：把群聊导出里的互动关系建成图，跑 PageRank、
社区发现、时序演化，用可视化呈现群里的核心人物与小圈子。数据不出本机。
欢迎 issue 与 PR——但请先读下面几条，能省掉来回。

## 红线：真实群数据与社交图谱都不得入库

社交图谱本身就是敏感数据——"谁和谁走得近"比单条消息更能还原一个人的处境。
仓库里只允许出现**合成图 fixture**（`tests/fixtures/graphs/` 下由随机图生成器产出，
生成脚本见 `tools/make_fixture_graph.py`，种子固定、可复现）。以下内容不要出现在
提交、截图、日志粘贴或 issue/PR 正文里：

- 真实群聊导出 JSON、真实群名/群号/昵称/uid；
- 由真实数据生成的图文件（GraphML/GEXF/JSON）与**可视化截图**——
  一张力导向图配上昵称就是一份完整的关系情报；
- 由真实图算出来的数字：成员数、社区数、PageRank 排名、演化时间点；
- `.env`、任何 Key。

`.gitignore` 覆盖了这些**路径**，但它拦不住你手写进文档、注释、提交信息里的**数字**。自查。

## 环境

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

- 最低支持 Python 3.10，CI 跑 3.10 / 3.12 / 3.13。
- 图计算用 networkx；万级节点以上路径可选 graph-tool（`pip install -e ".[fast]"`，
  仅 Linux/macOS，Windows 开发可缺省——缺的测试会自动 skip，不许让它们在 Windows 上红）。
- 前端可视化是本地化的 ECharts + 自研力导向层，无 CDN 依赖。

## 提交前请全跑一遍

```bash
python -m unittest discover -s tests -v     # 与 CI 完全一致的跑法
python -m ruff check .
python -m ruff format --check .
```

- 测试护栏（`tests/_bootstrap.py`）：**默认无条件禁止一切真实网络调用**。
- 新增或修改行为都要带回归用例；**隐私相关改动**（图文件落盘位置、日志脱敏、
  分享导出脱敏）请带护栏用例，并说明"把修复还原后哪条用例会变红"。

## 算法正确性：与参考实现对拍（本项目的特有门禁）

本项目自己实现的算法（增量 PageRank、带权 Louvain、时序切片聚合）必须过对拍测试
`tests/test_algorithm_crosscheck.py`：

- 同一合成图，自研实现与 networkx 参考实现的结果必须一致（排序指标允许浮点容差，
  社区划分允许标签置换，用 NMI ≥ 0.99 判定）；
- 发现不一致时默认信参考实现，并在注释里写清分歧原因——不许为了让测试变绿
  去改参考实现的输入。

合成 fixture 的随机种子**不许换**：换了等于同时换掉所有基线，PR 无法自证正确性。

## 可视化快照

`tests/test_render_snapshot.py` 对固定合成图断言渲染产物的结构（节点数、边数、分层、
配色映射）。改可视化代码导致快照变化时，PR 里必须贴新旧两张**合成图**的渲染对比，
并说明视觉变化是否符合预期。

## 代码风格

- 注释写**为什么**，不写"做了什么"——边权公式、时间窗长度、社区合并阈值的取舍
  留在注释里。
- 面向用户的文案一律中文，且隐私表述必须与实现一致。
- 提交信息用 `type(scope): 中文摘要`（`feat` / `fix` / `docs` / `test` / `perf` / `refactor`），
  scope 建议 `graph` / `pagerank` / `community` / `evolution` / `render`。

## 性能底线

- 基准：5000 节点 / 20 万条边的合成图，全量指标计算 < 30 秒，力导向首帧 < 3 秒；
  基准脚本在 `tools/benchmark.py`。
- 正确性 PR 不允许让基准劣化超过 5%；性能 PR 必须贴基准对比。
- 时序演化默认 24 个时间切片上限，超出自动聚合——别让用户机器被一次回放拖死。

## 发布流程

打 tag `vX.Y.Z`（必须与 `pyproject.toml` 的 version 一致）→ CI 跑全量单测、
构建 wheel 与 sdist、生成 SHA256SUMS 并**直接发布** Release。不手工上传附件。

## 安全

漏洞请走**私密通道**，不要开公开 issue——见 [`SECURITY.md`](SECURITY.md)。
分享导出功能漏脱敏、图文件被意外外发这类发现，都属于安全事件。
